import html
import json
from pathlib import Path

# ALL NUMBERS BELOW ARE PROPOSALS: verify with a clinician before relying on them.

# Plausible ranges in STANDARD units. They only catch misreads (like potassium 50).
# They are wide on purpose, so real emergencies still pass through.
PLAUSIBLE = {
    "potassium": (1.5, 10.0),   # mmol/L, lab reportable range (verify)
    "sodium": (80, 180),        # mmol/L, lab reportable range (verify)
    "phosphorus": (0.1, 13.0),  # mmol/L, lab reportable range (verify)
    "egfr": (1, 150),           # calculated value, proposed limit
}

STANDARD_UNIT = {
    "potassium": "mmol/L",
    "sodium": "mmol/L",
    "phosphorus": "mmol/L",
    "egfr": "mL/min/1.73 m2",
}

# Multiplier to convert FROM the printed unit TO the standard unit.
# Factors still need a second source each (see notes).
CONVERSIONS = {
    "potassium": {"mmol/l": 1.0, "meq/l": 1.0, "mg/dl": 1 / 3.91},
    "sodium": {"mmol/l": 1.0, "meq/l": 1.0, "mg/dl": 1 / 2.3},
    "phosphorus": {"mmol/l": 1.0, "mg/dl": 0.3229},
    "egfr": {"ml/min/1.73m2": 1.0},
}


def normalize_unit(unit):
    """Make unit text comparable: 'mL/min/1.73 m²' -> 'ml/min/1.73m2'."""
    u = html.unescape(unit or "")
    u = u.replace("²", "2").replace(" ", "").lower()
    return u


def validate_field(name, measurement):
    m = measurement or {}
    value, unit = m.get("value"), m.get("unit")
    qualifier = m.get("qualifier")

    # 1. No value on the report: UNKNOWN, never normal or safe.
    if value is None:
        return {
            "status": "unknown", "value": None, "unit": None,
            "messages": [f"{name}: no value found on the report. Treated as UNKNOWN."],
        }

    unit_key = normalize_unit(unit)

    # 2. Value but no unit: ask the patient.
    if not unit_key:
        return {
            "status": "needs_confirm", "value": value, "unit": unit,
            "messages": [f"{name}: value {value} has no unit. Please check the report."],
        }

    # 3. Phosphorus in mEq/L has no fixed conversion factor: do not convert.
    if name == "phosphorus" and unit_key == "meq/l":
        return {
            "status": "needs_confirm", "value": value, "unit": unit,
            "messages": ["phosphorus: reported in mEq/L, which is not converted "
                         "automatically. Please confirm the value."],
        }

    # 4. Unit we do not recognise: ask the patient.
    factors = CONVERSIONS[name]
    if unit_key not in factors:
        return {
            "status": "needs_confirm", "value": value, "unit": unit,
            "messages": [f"{name}: unit '{unit}' is not recognised. Please check the report."],
        }

    # 5. Convert to the standard unit.
    std_value = round(value * factors[unit_key], 3)

    # 6. Plausibility check.
    low, high = PLAUSIBLE[name]
    if not (low <= std_value <= high):
        return {
            "status": "check", "value": std_value, "unit": STANDARD_UNIT[name],
            "messages": [f"{name}: {value} {unit} looks unlikely ({std_value} "
                         f"{STANDARD_UNIT[name]}). Please check it against your report."],
        }
    if qualifier:
        return {
            "status": "limit", "value": std_value, "unit": STANDARD_UNIT[name],
            "qualifier": qualifier,
            "messages": [f"{name}: reported as '{qualifier}{value} {unit}', a limit and not an exact value. Please confirm."],
        }

    return {"status": "ok", "value": std_value, "unit": STANDARD_UNIT[name], "messages": []}


def validate_report(parsed):
    fields = {name: validate_field(name, parsed.get(name)) for name in STANDARD_UNIT}
    messages = [msg for f in fields.values() for msg in f["messages"]]

    report_date = parsed.get("report_date")
    if not report_date:
        messages.append("No collection date found. Please enter it (needed for trends).")

    return {
        "report_date": report_date,
        "fields": fields,
        "all_ok": all(f["status"] == "ok" for f in fields.values()) and bool(report_date),
        "messages": messages,
    }


# ---------- tests ----------
def run_tests():
    assert validate_field("potassium", {"value": 5.4, "unit": "mmol/L"})["status"] == "ok"
    assert validate_field("potassium", {"value": 5.4, "unit": "mEq/L"})["value"] == 5.4
    assert validate_field("potassium", {"value": 50, "unit": "mmol/L"})["status"] == "check"
    assert validate_field("potassium", {"value": 5.0, "unit": None})["status"] == "needs_confirm"
    assert validate_field("phosphorus", {"value": 5.1, "unit": "mg/dL"})["value"] == 1.647
    assert validate_field("phosphorus", {"value": None, "unit": None})["status"] == "unknown"
    assert validate_field("phosphorus", {"value": 1.2, "unit": "mEq/L"})["status"] == "needs_confirm"
    assert validate_field("egfr", {"value": 24, "unit": "mL/min/1.73 m²"})["status"] == "ok"
    assert validate_field("sodium", {"value": 136, "unit": "mmol/L"})["status"] == "ok"
    assert validate_field("egfr", {"value": 90, "unit": "mL/min/1.73 m²", "qualifier": ">"})["status"] == "limit"
    print("All 10 tests passed.\n")


if __name__ == "__main__":
    run_tests()

    cache_path = Path(__file__).parent / "samples" / "parsed_cache.json"
    if cache_path.exists():
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
        for name, parsed in sorted(cache.items()):
            print("=====", name)
            result = validate_report(parsed)
            for field, info in result["fields"].items():
                print(f"   {field}: {info['status']}  {info.get('qualifier') or ''}{info['value']} {info['unit'] or ''}")
            print("   date:", result["report_date"])
            print("   all_ok:", result["all_ok"])
            for msg in result["messages"]:
                print("   !", msg)