from validate import validate_report
from rules import evaluate, load_config

CFG = load_config()


def m(pair, qualifier=None):
    if pair is None or pair[0] is None:
        return None
    d = {"value": pair[0], "unit": pair[1]}
    if qualifier:
        d["qualifier"] = qualifier
    return d


def run(k=(4.6, "mmol/L"), p=(1.2, "mmol/L"), na=(139, "mmol/L"),
        egfr=(40, "mL/min/1.73 m²"), egfr_q=None, date="2026-11-10"):
    parsed = {
        "report_date": date,
        "egfr": m(egfr, egfr_q),
        "potassium": m(k),
        "phosphorus": m(p),
        "sodium": m(na),
    }
    return evaluate(validate_report(parsed), CFG)


def test_critical_potassium_blocks_food_advice():
    r = run(k=(6.2, "mmol/L"))
    assert r["fields"]["potassium"]["tier"] == "critical"
    assert r["food_guidance"] == "blocked_critical"
    assert len(r["alerts"]) >= 1


def test_potassium_boundaries():
    assert run(k=(6.0, "mmol/L"))["fields"]["potassium"]["tier"] == "caution"
    assert run(k=(6.01, "mmol/L"))["fields"]["potassium"]["tier"] == "critical"


def test_caution_potassium_allows_guidance():
    r = run(k=(5.4, "mmol/L"))
    assert r["fields"]["potassium"]["tier"] == "caution"
    assert r["food_guidance"] == "allowed"


def test_normal_potassium_has_no_alerts():
    r = run(k=(4.6, "mmol/L"))
    assert r["fields"]["potassium"]["tier"] == "normal"
    assert r["food_guidance"] == "allowed"
    assert r["alerts"] == []


def test_meq_per_litre_is_converted():
    assert run(k=(5.1, "mEq/L"))["fields"]["potassium"]["tier"] == "caution"


def test_missing_potassium_is_unknown_not_safe():
    r = run(k=None)
    assert r["fields"]["potassium"]["tier"] == "unknown"
    assert r["fields"]["potassium"]["needs_confirmation"] is True
    assert r["food_guidance"] == "needs_confirmation"


def test_implausible_potassium_asks_for_check():
    r = run(k=(50, "mmol/L"))
    assert r["fields"]["potassium"]["tier"] == "confirm"
    assert r["food_guidance"] == "needs_confirmation"


def test_critically_low_potassium_blocks_guidance():
    r = run(k=(2.4, "mmol/L"))
    assert r["fields"]["potassium"]["tier"] == "critical_low"
    assert r["food_guidance"] == "blocked_critical"


def test_missing_phosphorus_does_not_block_but_needs_confirmation():
    r = run(p=None)
    assert r["fields"]["phosphorus"]["tier"] == "unknown"
    assert r["food_guidance"] == "allowed"
    assert r["requires_confirmation"] is True


def test_phosphorus_mgdl_is_converted_and_flagged():
    r = run(p=(5.1, "mg/dL"))
    assert r["fields"]["phosphorus"]["value"] == 1.647
    assert r["fields"]["phosphorus"]["tier"] == "above_range"


def test_egfr_limit_needs_confirmation_and_is_out_of_scope():
    r = run(egfr=(90, "mL/min/1.73 m²"), egfr_q=">")
    f = r["fields"]["egfr"]
    assert f["tier"] == "G1"
    assert f["needs_confirmation"] is True
    assert f.get("out_of_scope") is True
    assert CFG["messages"]["out_of_scope"] in r["alerts"]


def test_egfr_stage_4_is_in_scope():
    f = run(egfr=(24, "mL/min/1.73 m²"))["fields"]["egfr"]
    assert f["tier"] == "G4"
    assert not f.get("out_of_scope")

def test_egfr_category_boundaries():
    cases = [(90, "G1"), (89, "G2"), (60, "G2"), (59, "G3a"), (45, "G3a"),
             (44, "G3b"), (30, "G3b"), (29, "G4"), (15, "G4"), (14, "G5")]
    for value, expected in cases:
        f = run(egfr=(value, "mL/min/1.73 m²"))["fields"]["egfr"]
        assert f["tier"] == expected, (value, f["tier"])