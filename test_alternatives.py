from agent import answer, result_for_model, run_tool
from food_tools import find_alternatives
from test_agent import DATA as REAL, FakeCall, FakePart, FakeResponse, counting_generate, validated


def food(k, p, group, desc="Test food", form="raw"):
    return {
        "fdc_id": 1, "description": desc, "data_type": "SR Legacy", "form": form,
        "basis": "per 100 g", "group": group,
        "per_100g": {
            "potassium": {"value": k, "unit": "mg"},
            "phosphorus": {"value": p, "unit": "mg"},
            "sodium": {"value": 5.0, "unit": "mg"},
            "protein": {"value": 1.0, "unit": "g"},
            "sugars": {"value": 2.0, "unit": "g"},
        },
        "portions": [],
    }


FAKE = {
    "banana_raw": food(358, 22, "fruit", "Banana"),
    "apple_raw": food(100, 10, "fruit", "Apple"),
    "orange_raw": food(169, 12, "fruit", "Orange"),
    "grapes_raw": food(191, 20, "fruit", "Grapes"),
    "banana_chips": food(50, 5, "fruit", "Banana chips"),
    "cucumber_raw": food(147, 24, "vegetable", "Cucumber"),
    "mystery_raw": food(None, 10, "fruit", "Mystery fruit"),
}


def keys(result):
    return [o["key"] for o in result["options"]]


def test_swaps_are_same_group_lower_and_sorted():
    r = find_alternatives("banana raw", ["potassium"], data=FAKE)
    assert r["status"] == "ok"
    assert keys(r) == ["apple_raw", "orange_raw", "grapes_raw"]   # best reduction first
    assert "banana_chips" not in keys(r)       # same food family
    assert "cucumber_raw" not in keys(r)       # different food group
    assert "mystery_raw" not in keys(r)        # unknown value is never suggested


def test_every_flagged_nutrient_must_drop():
    r = find_alternatives("banana raw", ["potassium", "phosphorus"], data=FAKE)
    assert keys(r) == ["apple_raw", "orange_raw"]   # grapes barely lower phosphorus


def test_no_flagged_nutrient_gives_no_swaps():
    assert find_alternatives("banana raw", [], data=FAKE)["status"] == "no_nutrient_flagged"


def test_no_option_when_nothing_is_lower():
    without_chips = {k: v for k, v in FAKE.items() if k != "banana_chips"}
    r = find_alternatives("apple raw", ["potassium"], data=without_chips)
    assert r["status"] == "no_alternative_in_list"


def test_options_use_the_same_weight():
    r = find_alternatives("banana raw", ["potassium"], grams=200, data=FAKE)
    assert r["original"]["nutrients"]["potassium"]["value"] == 716.0
    assert r["options"][0]["nutrients"]["potassium"]["value"] == 200.0
    assert r["options"][0]["less_percent"]["potassium"] == 72


def test_real_data_banana_options():
    r = find_alternatives("banana raw", ["potassium"], portion_label="medium", data=REAL)
    assert "apple_raw" in keys(r)
    assert "avocado_raw" not in keys(r)


def test_model_cannot_choose_flagged_nutrients():
    r = run_tool("find_alternatives", {"query": "banana raw", "flagged": ["sodium"]},
                 FAKE, flagged=["potassium"])
    assert r["flagged"] == ["potassium"]
    assert r["tool"] == "find_alternatives"


def test_model_never_sees_the_options_list():
    r = run_tool("find_alternatives", {"query": "banana raw"}, FAKE, flagged=["potassium"])
    shown = result_for_model("find_alternatives", r)
    assert "options" not in shown
    assert "Do not list" in shown["instruction"]


def test_agent_adds_options_table_from_code():
    generate, calls = counting_generate([
        FakeResponse([FakePart(function_call=FakeCall(
            "find_alternatives", {"query": "banana raw", "portion": "medium"}))]),
        FakeResponse([FakePart(text="Options are shown below. Your dietitian decides whether any fit.")]),
    ])
    r = answer("Can I eat a medium banana?", validated(), data=REAL, generate=generate)
    assert r["status"] == "ok"
    assert "less potassium" in r["text"]
    assert "Apples, raw, golden delicious" in r["text"]
    assert "dietitian" in r["text"]
    assert r["trail"]["tool_calls"][0]["name"] == "find_alternatives"
    assert r["trail"]["guardrail"]["used_fallback"] is False


def test_swap_wording_from_the_model_is_blocked():
    generate, _ = counting_generate([
        FakeResponse([FakePart(function_call=FakeCall(
            "find_alternatives", {"query": "banana raw", "portion": "medium"}))]),
        FakeResponse([FakePart(text="Try an apple instead, it is a safer choice.")]),
    ])
    r = answer("Can I eat a medium banana?", validated(), data=REAL, generate=generate)
    assert r["trail"]["guardrail"]["used_fallback"] is True
    assert "safer choice" not in r["text"]
    assert "less potassium" in r["text"]


def test_no_flagged_nutrients_means_no_options():
    generate, _ = counting_generate([
        FakeResponse([FakePart(function_call=FakeCall(
            "find_alternatives", {"query": "banana raw", "portion": "medium"}))]),
        FakeResponse([FakePart(text="Nothing to compare.")]),
    ])
    r = answer("Can I eat a medium banana?", validated(k=(4.2, "mmol/L")), data=REAL, generate=generate)
    assert "nothing to compare" in r["text"].lower()
    assert "Apples" not in r["text"]