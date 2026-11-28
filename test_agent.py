import agent
from agent import answer, run_tool
from food_tools import load_foods
from validate import validate_report

DATA = load_foods()


def validated(k=(5.4, "mmol/L")):
    parsed = {
        "report_date": "2026-11-10",
        "egfr": {"value": 40, "unit": "mL/min/1.73 m²"},
        "potassium": None if k is None else {"value": k[0], "unit": k[1]},
        "phosphorus": {"value": 1.2, "unit": "mmol/L"},
        "sodium": {"value": 139, "unit": "mmol/L"},
    }
    return validate_report(parsed)


class FakeCall:
    def __init__(self, name, args):
        self.name, self.args, self.id = name, args, None


class FakePart:
    def __init__(self, text=None, function_call=None):
        self.text, self.function_call = text, function_call


class FakeContent:
    def __init__(self, parts):
        self.parts = parts


class FakeResponse:
    def __init__(self, parts):
        self.candidates = [type("C", (), {"content": FakeContent(parts)})()]
        self.text = "".join(p.text or "" for p in parts)


def counting_generate(responses):
    calls = []

    def generate(model, contents, config):
        calls.append(len(contents))
        return responses[min(len(calls) - 1, len(responses) - 1)]

    return generate, calls


def test_critical_potassium_never_calls_model():
    generate, calls = counting_generate([FakeResponse([FakePart(text="x")])])
    r = answer("Can I eat a banana?", validated(k=(6.2, "mmol/L")), data=DATA, generate=generate)
    assert r["status"] == "blocked"
    assert calls == []
    assert "contact your doctor" in r["text"].lower()


def test_unsupported_profile_never_calls_model():
    generate, calls = counting_generate([FakeResponse([FakePart(text="x")])])
    r = answer("Can I eat a banana?", validated(), profile="dialysis", data=DATA, generate=generate)
    assert r["status"] == "blocked"
    assert calls == []


def test_missing_potassium_never_calls_model():
    generate, calls = counting_generate([FakeResponse([FakePart(text="x")])])
    r = answer("Can I eat a banana?", validated(k=None), data=DATA, generate=generate)
    assert r["status"] == "blocked"
    assert calls == []


def test_allowed_question_uses_tool_and_returns_text():
    generate, calls = counting_generate([
        FakeResponse([FakePart(function_call=FakeCall(
            "lookup_food", {"query": "banana raw", "portion": "medium"}))]),
        FakeResponse([FakePart(text="A medium banana has about 422 mg of potassium.")]),
    ])
    r = answer("Can I eat a medium banana?", validated(), data=DATA, generate=generate)
    assert r["status"] == "ok"
    assert "422" in r["text"]
    assert len(calls) == 2
    assert r["trail"]["tool_calls"][0]["name"] == "lookup_food"
    assert r["trail"]["tool_calls"][0]["result_status"] == "ok"


def test_model_outage_returns_safe_message(monkeypatch):
    monkeypatch.setattr(agent, "RETRY_WAIT", 0)
    monkeypatch.setattr(agent, "MODELS", ["only-model"])

    def always_fails(model, contents, config):
        raise RuntimeError("503 UNAVAILABLE")

    r = answer("Can I eat a banana?", validated(), data=DATA, generate=always_fails)
    assert r["status"] == "unavailable"
    assert r["text"] == agent.BUSY_MESSAGE


def test_endless_tool_calls_are_stopped():
    loop = FakeResponse([FakePart(function_call=FakeCall("lookup_food", {"query": "banana raw"}))])
    generate, calls = counting_generate([loop])
    r = answer("Can I eat a banana?", validated(), data=DATA, generate=generate)
    assert r["status"] == "too_many_tool_rounds"
    assert len(calls) == agent.MAX_TOOL_ROUNDS + 1


def test_bad_tool_arguments_are_rejected_not_crashed():
    assert run_tool("lookup_food", {"query": ""}, DATA)["status"] == "invalid_request"
    assert run_tool("lookup_food", {"query": "banana raw", "grams": "abc"}, DATA)["status"] == "invalid_request"
    assert run_tool("delete_everything", {}, DATA)["status"] == "unknown_tool"


def test_context_mentions_flagged_nutrients():
    from rules import evaluate
    rules_result = evaluate(validated(k=(5.4, "mmol/L")))
    assert "potassium" in agent.build_context(rules_result)
    assert rules_result["nutrients_to_limit"] == ["potassium"]