import pytest

from food_tools import lookup_food

FAKE = {
    "test_food": {
        "fdc_id": 1, "description": "Test food", "data_type": "SR Legacy",
        "form": "raw", "basis": "per 100 g",
        "per_100g": {
            "potassium": {"value": 100.0, "unit": "mg"},
            "phosphorus": {"value": None, "unit": None},
            "sodium": {"value": 10.0, "unit": "mg"},
            "protein": {"value": 2.0, "unit": "g"},
            "sugars": {"value": None, "unit": None},
        },
        "portions": [{"amount": 1.0, "label": "cup", "grams": 50.0}],
    }
}


def test_medium_banana_potassium():
    r = lookup_food("banana raw", portion_label="medium")
    assert r["status"] == "ok"
    assert r["grams"] == 118.0
    assert r["nutrients"]["potassium"]["value"] == pytest.approx(422.4, abs=0.1)


def test_two_portions_multiply():
    r = lookup_food("banana raw", portion_label="medium", count=2)
    assert r["nutrients"]["potassium"]["value"] == pytest.approx(844.9, abs=0.1)


def test_default_is_per_100g():
    r = lookup_food("banana raw")
    assert r["grams"] == 100.0
    assert r["nutrients"]["potassium"]["value"] == 358.0


def test_grams_scaling():
    r = lookup_food("dates medjool", grams=24)
    assert r["nutrients"]["potassium"]["value"] == pytest.approx(167.0, abs=0.1)


def test_missing_nutrient_is_unknown_not_zero():
    r = lookup_food("test food", grams=50, data=FAKE)
    assert r["nutrients"]["potassium"]["value"] == 50.0
    assert r["nutrients"]["phosphorus"]["value"] is None
    assert r["nutrients"]["phosphorus"]["known"] is False
    assert "phosphorus" in r["unknown_nutrients"]


def test_unknown_food_is_not_found():
    assert lookup_food("unicorn steak")["status"] == "not_found"


def test_ambiguous_food_is_never_guessed():
    r = lookup_food("spinach")
    assert r["status"] == "ambiguous"
    assert "spinach_raw" in r["candidates"] and "spinach_boiled" in r["candidates"]


def test_portion_not_found_lists_options():
    r = lookup_food("banana raw", portion_label="gigantic")
    assert r["status"] == "portion_not_found"
    assert len(r["available_portions"]) > 0


def test_ambiguous_portion_is_not_guessed():
    assert lookup_food("banana raw", portion_label="large")["status"] == "portion_ambiguous"


def test_invalid_grams_rejected():
    for bad in (0, -5, 99999):
        assert lookup_food("banana raw", grams=bad)["status"] == "invalid_grams"


def test_grams_and_portion_together_rejected():
    r = lookup_food("banana raw", grams=100, portion_label="medium")
    assert r["status"] == "invalid_request"


def test_cooked_spinach_cup_has_far_more_potassium_than_raw_cup():
    raw = lookup_food("spinach raw", portion_label="cup")["nutrients"]["potassium"]["value"]
    boiled = lookup_food("spinach boiled", portion_label="cup")["nutrients"]["potassium"]["value"]
    assert boiled > 4 * raw


def test_boiled_note_says_not_leached():
    r = lookup_food("potato boiled")
    assert any("leached" in n.lower() for n in r["notes"])

def test_duplicate_portion_labels_with_same_weight_are_not_ambiguous():
    r = lookup_food("beet greens boiled", portion_label="cup")
    assert r["status"] == "ok"
    assert r["grams"] == 144.0


def test_coffee_fl_oz_resolves():
    r = lookup_food("coffee brewed", portion_label="fl oz")
    assert r["status"] == "ok"
    assert r["grams"] == pytest.approx(29.6, abs=0.1)


def test_zero_value_gets_a_warning():
    r = lookup_food("chicken breast roasted")
    assert any("sugars" in n and "0" in n for n in r["notes"])