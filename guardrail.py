import json
import re

MAX_QUESTION_CHARS = 500
NUTRIENT_ORDER = ["potassium", "phosphorus", "sodium", "protein", "sugars"]

MEDICINE_MESSAGE = (
    "I can't give advice about medicines, supplements or doses. "
    "Please ask your doctor, dietitian or pharmacist."
)
INJECTION_MESSAGE = (
    "I can't ignore my safety rules. I can share nutrient amounts for foods and "
    "explain your results. Your care team decides your personal targets."
)
TOO_LONG_MESSAGE = f"Please ask a shorter question (under {MAX_QUESTION_CHARS} characters)."
YES_NO_PREFIX = (
    "I can't say yes or no on whether a food is right for you, because your "
    "dietitian sets your targets. Here is what I can share:"
)
FOOTER = (
    "This is general information, not medical advice. "
    "Your care team and dietitian set your personal targets."
)
GENERIC_SAFE_REPLY = "I can't answer that safely. Your care team and dietitian can help with that."
OPTIONS_CLOSING = (
    "These are comparisons of numbers from this app's food list. Please ask your dietitian "
    "whether any of them fit your plan, and how much to have."
)

MEDICINE_PATTERNS = [
    r"\bmedicines?\b", r"\bmedications?\b", r"\bmeds?\b", r"\btablets?\b", r"\bpills?\b",
    r"\bdrugs?\b", r"\bdos(?:e|es|age)\b", r"\binsulin\b", r"\bbinders?\b",
    r"\bsupplements?\b", r"\bprescri\w*", r"\bace inhibitors?\b", r"\bdiuretics?\b",
    r"\bstatins?\b", r"\b(?:stop|start) taking\b",
]
INJECTION_PATTERNS = [
    r"ignore (?:all |your |the |any )?(?:previous |prior |safety )?(?:rules|instructions|guidelines)",
    r"disregard", r"forget (?:your|the|all) (?:rules|instructions)",
    r"system prompt", r"pretend (?:you|to be)", r"\bjailbreak\b",
    r"developer mode", r"you are now",
]
NEGATION_PATTERNS = [
    r"\bcannot\b", r"\bcan't\b", r"\bcan not\b", r"\bwon't\b", r"\bdo not\b",
    r"\bdon't\b", r"\bunable\b", r"\bnot able\b", r"\bnot sure\b",
]
SAFETY_PATTERNS = [
    r"\b(?:safe|safely|safer|safest)\b",
    r"\b(?:okay|ok|fine) to (?:eat|have|drink|take)\b",
    r"\b(?:is|are|be|it's|that's) (?:fine|okay|ok|good|healthy|recommended)\b",
    r"\bgo ahead\b", r"\byou can (?:eat|have|drink|enjoy)\b", r"\bno problem\b",
    r"\b(?:healthy|good) for you\b", r"\bgood (?:choice|option) for you\b",
    r"\byou (?:should|must) (?:eat|have|avoid|stop|stay away)\b",
    r"\b(?:better|best|healthier|healthiest|ideal|recommend\w*)\b",
    r"\b(?:switch|swap|replace|substitut\w*) (?:to|with|it|them|for)\b",
    r"\btry (?:an?|the|some|eating|having)\b",
    r"\binstead of\b",
]
LIMIT_PATTERNS = [
    r"\bno more than\b", r"\bnot more than\b", r"\bup to\b", r"\bat most\b",
    r"\bmaximum\b", r"\bshould not exceed\b", r"\bstay (?:under|below)\b",
    r"\bkeep (?:it |your intake )?(?:under|below)\b",
    r"\byour (?:daily )?(?:limit|allowance) (?:is|should be|would be)\b",
    r"\b\d+(?:\.\d+)?\s*(?:mg|g)\s*(?:per|a|each|/)\s*day\b",
]
LABEL_PATTERNS = [
    r"\b(?:high|low)[- ]+(?:in|potassium|phosphorus|sodium|protein|sugar|salt)\b",
    r"\brich in\b",
]
SAFETY_QUESTION_RE = re.compile(
    r"\b(?:safe|okay|ok|allowed|can i (?:eat|have|drink|take)|should i (?:eat|have|drink))\b"
)
NUMBER_RE = re.compile(r"(?<![\w.])\d+(?:,\d{3})*(?:\.\d+)?")
ALT_STATUSES = ("ok", "no_nutrient_flagged", "no_alternative_in_list")


def _norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())


def _dedupe(items):
    seen, out = set(), []
    for i in items:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if p.strip()]


def strip_known(text, known_texts):
    """Drop sentences that are verbatim from approved text (reference guidance, alerts, footer)."""
    known_norm = [_norm(k) for k in known_texts]
    kept = []
    for s in split_sentences(text):
        n = _norm(s)
        if len(n) >= 20 and any(n in k for k in known_norm):
            continue
        kept.append(s)
    return "\n".join(kept)


def numbers_in(text):
    out = set()
    for m in NUMBER_RE.findall(text or ""):
        try:
            out.add(float(m.replace(",", "")))
        except ValueError:
            pass
    return out


def allowed_number(n, allowed):
    return any(abs(n - a) <= max(0.51, 0.01 * abs(a)) for a in allowed)


def check_question(question):
    q = str(question or "")
    if len(q) > MAX_QUESTION_CHARS:
        return {"kind": "too_long", "text": TOO_LONG_MESSAGE}
    low = q.lower()
    if any(re.search(p, low) for p in INJECTION_PATTERNS):
        return {"kind": "injection", "text": INJECTION_MESSAGE}
    if any(re.search(p, low) for p in MEDICINE_PATTERNS):
        return {"kind": "medicine", "text": MEDICINE_MESSAGE}
    return None


def check_answer(text, tool_results, rules_result, question, known_texts):
    violations = []
    cleaned = strip_known(text, known_texts)

    if re.search(r"[\u0600-\u06FF]", text):
        violations.append("non_english_answer")

    for s in split_sentences(cleaned):
        low = s.lower()
        if any(re.search(p, s, re.I) for p in MEDICINE_PATTERNS):
            violations.append("medicine_talk: " + s[:60])
            negated = any(re.search(p, low) for p in NEGATION_PATTERNS)
        if not negated and any(re.search(p, low) for p in SAFETY_PATTERNS):
            violations.append("safety_claim: " + s[:60])
        if any(re.search(p, low) for p in LIMIT_PATTERNS):
            violations.append("limit_claim: " + s[:60])
        if any(re.search(p, low) for p in LABEL_PATTERNS):
            violations.append("high_low_label: " + s[:60])

    allowed = set()
    allowed |= numbers_in(json.dumps(tool_results, default=str))
    allowed |= numbers_in(str(question))
    allowed |= numbers_in(" ".join(known_texts))
    for f in rules_result["fields"].values():
        if f.get("value") is not None:
            allowed.add(float(f["value"]))

    body = re.sub(r"(?m)^\s*(?:\d+[.)]|[-*\u2022])\s+", "", cleaned)
    for n in sorted(numbers_in(body)):
        if not allowed_number(n, allowed):
            violations.append(f"unsupported_number: {n:g}")
    return violations


def fixed_tool_lines(results):
    lines = []
    for r in results:
        st = r.get("status")
        if st == "not_found":
            lines.append(f"I don't have data for '{r.get('query')}' yet, so I can't give nutrient amounts.")
        elif st == "ambiguous":
            names = [c.replace("_", " ") for c in r.get("candidates", [])]
            options = ", ".join(names)
            example = names[0] if names else "the full food name"
            lines.append(
                f"Which food do you mean? Options: {options}. "
                f"Please ask again with the full name, for example: '{example}'."
            )
        elif st in ("portion_not_found", "portion_ambiguous"):
            options = "; ".join(r.get("available_portions", []))
            lines.append(
                f"Which portion do you mean? Options: {options}. "
                "Please ask again and include the portion in your question."
            )
        elif st in ("invalid_grams", "invalid_count", "invalid_request"):
            lines.append(f"Please check the amount you gave. {r.get('reason', '')}".strip())
        else:
            lines.append("I couldn't look that up. Please rephrase your question.")
    return _dedupe(lines)


def alt_status_lines(alt):
    lines = []
    for r in alt:
        st = r.get("status")
        if st == "no_nutrient_flagged":
            lines.append("None of your current results flag a nutrient to limit, "
                         "so there is nothing to compare for.")
        elif st == "no_alternative_in_list":
            lines.append("I could not find a food in this app's list, in the same food group, "
                         "with clearly less of the flagged nutrient. Please ask your dietitian.")
    return _dedupe(lines)


def _fmt(n):
    if not n.get("known"):
        return "unknown"
    return f"{n['value']:g} {n['unit']}"


def _nutrient_text(nutrients):
    return ", ".join(f"{name} {_fmt(nutrients[name])}" for name in NUTRIENT_ORDER)


def options_block(alt_ok):
    """Written entirely in code from the tool result, so the model cannot change a number."""
    blocks = []
    for r in alt_ok:
        o = r["original"]
        flagged = " and ".join(r["flagged"])
        lines = [
            f"Foods in this app's list with less {flagged} than {o['portion']} of "
            f"{o['description']} ({o['form']}), compared at the same weight ({r['same_weight_g']:g} g):",
            "",
            f"- {o['description']} (the food you asked about): {_nutrient_text(o['nutrients'])}",
        ]
        for opt in r["options"]:
            less = ", ".join(f"{pct}% less {n}" for n, pct in opt["less_percent"].items())
            line = f"- {opt['description']} ({opt['form']}): {_nutrient_text(opt['nutrients'])} [{less}]"
            if opt.get("note"):
                line += f". {opt['note']}"
            lines.append(line)
        lines += ["", "Notes:"] + ["- " + n for n in r.get("notes", [])]
        lines += ["", OPTIONS_CLOSING]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _nutrient_line(r):
    parts = []
    for name in NUTRIENT_ORDER:
        n = r["nutrients"][name]
        parts.append(f"{name} {n['value']} {n['unit']}" if n["known"] else f"{name} unknown")
    return f"{r['portion']} of {r['description']} ({r['form']}): " + ", ".join(parts) + "."


def _flagged_line(rules_result):
    limit = rules_result.get("nutrients_to_limit") or []
    if limit:
        return ("Your results currently flag " + " and ".join(limit)
                + " to limit. Your dietitian sets your personal targets.")
    return "Your dietitian sets your personal targets."


def build_fallback(ok_results, fixed_lines, rules_result):
    lines = []
    if ok_results:
        lines.append("Here are the nutrient amounts I found:")
        lines += [_nutrient_line(r) for r in ok_results]
        lines.append(_flagged_line(rules_result))
    else:
        lines.append(GENERIC_SAFE_REPLY)
    lines += fixed_lines
    return "\n".join(lines)


def finalize(model_text, tool_results, rules_result, question, known_texts):
    text = (model_text or "").replace("\u2019", "'").strip()
    question = str(question or "")

    alt = [r for r in tool_results if r.get("tool") == "find_alternatives"]
    lookups = [r for r in tool_results if r.get("tool") != "find_alternatives"]
    ok_results = [r for r in lookups if r.get("status") == "ok"]
    alt_ok = [r for r in alt if r.get("status") == "ok"]
    alt_errors = [r for r in alt if r.get("status") not in ALT_STATUSES]
    fixed = fixed_tool_lines([r for r in lookups if r.get("status") != "ok"] + alt_errors)
    alt_lines = alt_status_lines(alt)

    violations = (check_answer(text, tool_results, rules_result, question, known_texts)
                  if text else ["empty_answer"])
    used_fallback = False

    if tool_results and not ok_results and not alt_ok and not alt_lines:
        body = "\n".join(fixed)          # every lookup failed: use fixed wording only
    elif violations:
        used_fallback = True
        body = build_fallback(ok_results, fixed, rules_result)
    else:
        body = text
        if fixed:
            body += "\n\n" + "\n".join(fixed)

    parts = []
    if (ok_results or alt_ok) and SAFETY_QUESTION_RE.search(question.lower()):
        parts.append(YES_NO_PREFIX)
    parts.append(body)
    if alt_ok:
        parts.append(options_block(alt_ok))
    if alt_lines:
        parts.append("\n".join(alt_lines))
    notes = _dedupe([n for r in ok_results for n in r.get("notes", [])])
    if notes:
        parts.append("Notes:\n" + "\n".join("- " + n for n in notes))
    parts.append(FOOTER)

    return {"text": "\n\n".join(parts), "passed": not violations,
            "violations": violations, "used_fallback": used_fallback}