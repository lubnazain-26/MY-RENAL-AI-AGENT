import json
from pathlib import Path

from rules import load_config
from trends import analyze_field, build_series, doctor_note, load_trend_config

TCFG = load_trend_config()
CFG = load_config()
DEMO = json.loads((Path(__file__).parent / "samples" / "trend_demo.json")
                  .read_text(encoding="utf-8"))["scenarios"]
SCENARIOS = list(DEMO.values())


def rep(d, k=None, p=None, egfr=None, k_unit="mmol/L", p_unit="mmol/L"):
    def m(v, u):
        return None if v is None else {"value": v, "unit": u}
    return {"report_date": d, "potassium": m(k, k_unit), "phosphorus": m(p, p_unit),
            "egfr": m(egfr, "mL/min/1.73 m2"), "sodium": {"value": 139, "unit": "mmol/L"}}


def analyze(reports, name):
    series = build_series(reports)
    return analyze_field(series["points"][name], name, TCFG)


def directions(reports):
    series = build_series(reports)
    return {n: analyze_field(series["points"][n], n, TCFG)["direction"]
            for n in ("potassium", "phosphorus", "egfr")}


def note_for(reports):
    return doctor_note(build_series(reports), TCFG, CFG)


def test_rising_potassium_is_detected():
    a = analyze([rep("2026-08-01", k=4.5), rep("2026-09-01", k=4.8), rep("2026-10-01", k=5.1)], "potassium")
    assert a["direction"] == "rising"
    assert a["reports_in_run"] == 3


def test_falling_egfr_is_detected():
    reports = [rep("2026-08-01", egfr=40), rep("2026-09-01", egfr=37), rep("2026-10-01", egfr=34)]
    assert analyze(reports, "egfr")["direction"] == "falling"


def test_two_reports_are_not_enough_for_a_trend():
    reports = [rep("2026-08-01", k=4.5), rep("2026-09-01", k=5.5)]
    assert analyze(reports, "potassium")["direction"] == "not_enough_data"


def test_one_off_blip_is_not_called_a_trend():
    reports = [rep("2026-08-01", k=4.5), rep("2026-09-01", k=5.1), rep("2026-10-01", k=4.6)]
    assert analyze(reports, "potassium")["direction"] == "mixed"


def test_small_wobble_is_stable():
    reports = [rep("2026-08-01", k=4.5), rep("2026-09-01", k=4.6), rep("2026-10-01", k=4.5)]
    assert analyze(reports, "potassium")["direction"] == "stable"


def test_limit_values_are_not_used_in_trends():
    reports = [rep("2026-08-01", k=4.5), rep("2026-09-01", k=4.8), rep("2026-10-01", k=5.1)]
    reports[1]["potassium"]["qualifier"] = ">"
    assert len(build_series(reports)["points"]["potassium"]) == 2


def test_units_are_converted_before_trending():
    series = build_series([rep("2026-08-01", p=4.0, p_unit="mg/dL")])
    assert abs(series["points"]["phosphorus"][0][1] - 1.292) < 0.01


def test_reports_without_a_date_are_skipped_and_counted():
    series = build_series([rep("2026-08-01", k=4.5), rep(None, k=5.5)])
    assert series["skipped"] == 1
    assert len(series["points"]["potassium"]) == 1


def test_input_order_does_not_matter():
    reports = [rep("2026-10-01", k=5.1), rep("2026-08-01", k=4.5), rep("2026-09-01", k=4.8)]
    points = build_series(reports)["points"]["potassium"]
    assert [v for _, v in points] == [4.5, 4.8, 5.1]


def test_same_date_keeps_one_report():
    reports = [rep("2026-08-01", k=4.5), rep("2026-08-01", k=4.6)]
    assert len(build_series(reports)["points"]["potassium"]) == 1


def test_demo_rising_scenario():
    assert directions(SCENARIOS[0]) == {"potassium": "rising", "phosphorus": "rising", "egfr": "falling"}


def test_demo_stable_scenario():
    assert set(directions(SCENARIOS[1]).values()) == {"stable"}


def test_demo_messy_scenario():
    series = build_series(SCENARIOS[2])
    assert series["skipped"] == 1
    d = directions(SCENARIOS[2])
    assert d["potassium"] == "rising"
    assert d["phosphorus"] == "rising"


def test_note_contains_values_dates_and_disclaimer():
    note = note_for(SCENARIOS[0])
    assert "SUMMARY FOR MY CARE TEAM" in note
    assert "2026-11-12" in note
    assert "has risen across your last 6 reports" in note
    assert "not medical advice" in note.lower()


def test_note_has_no_safety_claims():
    note = note_for(SCENARIOS[0]).lower()
    for phrase in ("safe", "okay to eat", "you should eat"):
        assert phrase not in note


def test_note_says_not_reported_for_missing_value():
    assert "not reported" in note_for(SCENARIOS[2])


def test_note_describes_latest_potassium_tier():
    assert "above the typical range used by this app" in note_for(SCENARIOS[0])