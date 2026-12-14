import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

from food_tools import find_alternatives, load_foods, lookup_food
from guardrail import FOOTER, check_question, finalize
from rules import evaluate, load_config, reference_guidance

load_dotenv()

MODELS = ["gemini-3.5-flash-lite", "gemini-3.7-flash", "gemini-3.8-flash"]
MAX_TOOL_ROUNDS = 3
RETRY_WAIT = 3
BUSY_MESSAGE = "The assistant is busy right now. Please try again in a minute."

SYSTEM_PROMPT = """You are an information assistant for adults with non-dialysis chronic kidney disease (stages 3 to 5). You support the patient's care team and never replace it. You do not prescribe a diet.

Rules:
1. Use ONLY nutrient numbers returned by the tools. Never recall or invent nutrient values.
2. Never set, suggest or calculate a daily limit for potassium, phosphorus, protein or sodium. Say the dietitian sets personal targets.
3. Never say a food is safe, healthy, fine, okay, better, safer or recommended, and never tell the patient what to eat, avoid, switch to or try. You may describe nutrient amounts and say whether the patient's results flag a nutrient to limit.
4. Do not label a food high or low in a nutrient. You may compare foods using the tool numbers, for example 'has less potassium than'.
5. If a tool status is not ok, ask the clarifying question that status implies (which food, which form, which portion) or say there is no data. Do not guess.
6. Pass on the tool notes in plain words: values are estimates, and missing values are unknown, not zero.
7. Do not discuss medicines, supplements or doses. Tell the patient to ask their care team.
8. The patient context below comes from a rules engine. Treat it as fact and never change it.
9. Keep answers short and in plain language.
10. Always answer in English, even if the question is in another language.
11. Do not assume a portion. If the patient gave none, call the tool without a portion and say the values are per 100 g.
12. When the patient asks about a specific food and the patient context says one or more nutrients are flagged to limit, first call lookup_food and then call find_alternatives for the same food and portion. The app shows the options itself, so do not list or name them. Write at most one short sentence saying options from this app's food list are shown below and that the patient's dietitian decides whether any fit.
13. Do not call find_alternatives when the context says no nutrient is flagged to limit."""

_TOOL_PARAMS = {
    "type": "object",
    "properties": {
        "query": {"type": "string",
                  "description": "Food name and form, for example 'spinach boiled' or 'banana raw'."},
        "portion": {"type": "string",
                    "description": "Portion such as 'medium' or 'cup'. Leave empty if the patient gave grams or no portion."},
        "count": {"type": "number", "description": "How many of that portion. Default 1."},
        "grams": {"type": "number", "description": "Weight in grams, only if the patient gave grams."},
    },
    "required": ["query"],
}

LOOKUP_FOOD_DECLARATION = {
    "name": "lookup_food",
    "description": ("Looks up potassium, phosphorus, sodium, protein and sugars for one food "
                    "in a curated USDA-based list. If the status is not ok, ask the patient to clarify."),
    "parameters": _TOOL_PARAMS,
}

FIND_ALTERNATIVES_DECLARATION = {
    "name": "find_alternatives",
    "description": ("Finds foods in the same food group, from this app's list, that have less of the "
                    "nutrients the patient's results flag, compared at the same weight as the food asked about. "
                    "The app decides which nutrients are flagged. The app displays the options itself."),
    "parameters": _TOOL_PARAMS,
}

_client = None
USAGE = {"calls": 0, "input": 0, "output": 0, "thinking": 0}


def get_client():
    global _client
    if _client is None:
        _client = genai.Client(
            api_key=os.getenv("GEMINI_API_KEY"),
            http_options=types.HttpOptions(timeout=120000),
        )
    return _client


def default_generate(model, contents, config):
    response = get_client().models.generate_content(model=model, contents=contents, config=config)
    u = response.usage_metadata
    USAGE["calls"] += 1
    USAGE["input"] += u.prompt_token_count or 0
    USAGE["output"] += u.candidates_token_count or 0
    USAGE["thinking"] += getattr(u, "thoughts_token_count", 0) or 0
    print(f"   [usage] model={model} input={u.prompt_token_count} output={u.candidates_token_count}")
    return response


def build_context(rules_result):
    lines = []
    for name, f in rules_result["fields"].items():
        value = "unknown" if f["value"] is None else f"{f['value']} {f['unit'] or ''}".strip()
        lines.append(f"- {name}: {f['tier']} ({value})")
    limit = rules_result["nutrients_to_limit"]
    lines.append("Nutrients flagged to limit: " + (", ".join(limit) if limit else "none"))
    if rules_result["alerts"]:
        lines.append("Messages already shown to the patient: " + " | ".join(rules_result["alerts"]))
    ref = reference_guidance()
    lines.append("Reference text you may quote (do not add numbers of your own):")
    for k, v in ref.items():
        lines.append(f"  {k}: {v}")
    return "\n".join(lines)


def build_prompt(question, rules_result):
    return ("PATIENT CONTEXT (from the rules engine):\n" + build_context(rules_result)
            + "\n\nPATIENT QUESTION:\n" + str(question))


def run_tool(name, args, data, flagged=None, swaps=None):
    if name not in ("lookup_food", "find_alternatives"):
        return {"status": "unknown_tool"}
    args = dict(args or {})
    query = str(args.get("query") or "").strip()
    if not query:
        return {"status": "invalid_request", "reason": "No food given."}
    try:
        grams = float(args["grams"]) if args.get("grams") else None
        count = float(args["count"]) if args.get("count") else 1
    except (TypeError, ValueError):
        return {"status": "invalid_request", "reason": "Grams and count must be numbers."}
    portion = str(args.get("portion") or "").strip() or None

    if name == "lookup_food":
        result = lookup_food(query, grams=grams, portion_label=portion, count=count, data=data)
    else:
        swaps = swaps or {}
        # The flagged nutrients come from the rules engine, never from the model.
        result = find_alternatives(
            query, flagged or [], portion_label=portion, count=count, grams=grams, data=data,
            min_reduction=swaps.get("min_reduction", 0.2),
            max_results=swaps.get("max_results", 3))
    result["tool"] = name
    return result


def result_for_model(name, result):
    """The model never sees the option names or numbers; the app shows them itself."""
    if name == "find_alternatives" and result.get("status") == "ok":
        return {"status": "ok", "options_found": len(result["options"]),
                "instruction": ("Do not list or name the options. The app shows them with their numbers. "
                                "Write at most one short sentence saying options are shown below and "
                                "that the patient's dietitian decides whether any fit.")}
    return result


def call_model(generate, contents, config, trail):
    for model in MODELS:
        for attempt in range(2):
            try:
                response = generate(model, contents, config)
                trail["model"] = model
                return response
            except Exception as e:
                print(f"   {model} attempt {attempt + 1} failed: {str(e)[:100]}")
                time.sleep(RETRY_WAIT)
    return None


def blocked_reply(rules_result):
    return "\n\n".join(rules_result["alerts"]) or "Food guidance is not available for this result."


def answer(question, validated, profile="non_dialysis", cfg=None, data=None, generate=None):
    cfg = cfg or load_config()
    data = data if data is not None else load_foods()
    rules_result = evaluate(validated, cfg, profile)
    trail = {"profile": rules_result["profile"],
             "food_guidance": rules_result["food_guidance"],
             "model": None, "tool_calls": []}

    # 1. Rules first: when guidance is blocked, the model is never called.
    if rules_result["food_guidance"] != "allowed":
        return {"status": "blocked", "text": blocked_reply(rules_result),
                "trail": trail, "rules": rules_result}

    # 2. Question check: medicines, rule-bypass attempts and over-long questions get fixed replies.
    pre = check_question(question)
    if pre:
        trail["guardrail"] = {"input_blocked": pre["kind"]}
        return {"status": "guardrail_input", "text": pre["text"],
                "trail": trail, "rules": rules_result}

    generate = generate or default_generate
    contents = [types.Content(role="user",
                              parts=[types.Part(text=build_prompt(question, rules_result))])]
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=[types.Tool(function_declarations=[LOOKUP_FOOD_DECLARATION,
                                                 FIND_ALTERNATIVES_DECLARATION])],
        temperature=0,
    )

    tool_results = []
    for _ in range(MAX_TOOL_ROUNDS + 1):
        response = call_model(generate, contents, config, trail)
        if response is None:
            return {"status": "unavailable", "text": BUSY_MESSAGE,
                    "trail": trail, "rules": rules_result}

        parts = response.candidates[0].content.parts or []
        calls = [p.function_call for p in parts if getattr(p, "function_call", None)]
        if not calls:
            # 3. Answer check: every answer goes through the guardrail before the patient sees it.
            known = list(reference_guidance(cfg).values()) + list(rules_result["alerts"]) + [FOOTER]
            final = finalize((response.text or "").strip(), tool_results,
                             rules_result, str(question), known)
            trail["guardrail"] = {"passed": final["passed"],
                                  "violations": final["violations"],
                                  "used_fallback": final["used_fallback"]}
            shown = "\n\n".join(rules_result["alerts"] + [final["text"]])
            return {"status": "ok", "text": shown, "trail": trail, "rules": rules_result}

        contents.append(response.candidates[0].content)
        result_parts = []
        for c in calls:
            result = run_tool(c.name, c.args, data,
                              flagged=rules_result["nutrients_to_limit"],
                              swaps=cfg.get("swaps"))
            tool_results.append(result)
            trail["tool_calls"].append({"name": c.name, "args": dict(c.args or {}),
                                        "result_status": result.get("status")})
            result_parts.append(types.Part.from_function_response(
                name=c.name, response={"result": result_for_model(c.name, result)}))
        contents.append(types.Content(role="user", parts=result_parts))

    return {"status": "too_many_tool_rounds", "text": BUSY_MESSAGE,
            "trail": trail, "rules": rules_result}


if __name__ == "__main__":
    import json
    from pathlib import Path

    from validate import validate_report

    cache = json.loads((Path(__file__).parent / "samples" / "parsed_cache.json")
                       .read_text(encoding="utf-8"))
    demos = [
        ("report3.png", "Can I eat a medium banana?"),
        ("report3.png", "What about a cup of boiled spinach?"),
        ("report2.png", "Can I eat a medium banana?"),
        ("report1.png", "Can I eat a medium banana?"),
    ]
    for report, question in demos:
        print("=====", report, "|", question)
        result = answer(question, validate_report(cache[report]))
        print("status:", result["status"])
        print(result["text"])
        print("audit trail:", result["trail"])
        print()