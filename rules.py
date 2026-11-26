import json
from pathlib import Path

from validate import validate_report

CONFIG_PATH = Path(__file__).parent / "rules_config.json"


def load_config(path=CONFIG_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def egfr_category(value, cfg):
    for c in cfg["egfr_categories"]:
        if c["min"] is None or value >= c["min"]:
            return c["category"]
    return None


def potassium_tier(value, cfg):
    k = cfg["potassium_mmol_L"]
    if value < k["critical_low"]:
        return "critical_low"
    if value < k["normal_min"]:
        return "low"
    if value <= k["normal_max"]:
        return "normal"
    if value <= k["caution_max"]:
        return "caution"
    return "critical"


def range_tier(value, low, high):
    if value < low:
        return "below_range"
    if value > high:
        return "above_range"
    return "in_range"


def evaluate_field(name, info, cfg):
    status = info["status"]
    result = {
        "name": name,
        "value": info.get("value"),
        "unit": info.get("unit"),
        "tier": None,
        "needs_confirmation": False,
        "notes": [],
    }

    # Missing: unknown, never normal or safe.
    if status == "unknown":
        result["tier"] = "unknown"
        result["needs_confirmation"] = True
        result["notes"].append("No value on the report. Treated as unknown, never as normal.")
        return result

    # The validation layer asked the patient to check this value.
    if status in ("needs_confirm", "check"):
        result["tier"] = "confirm"
        result["needs_confirmation"] = True
        result["notes"].extend(info.get("messages", []))
        return result

    value = info["value"]
    is_limit = status == "limit"
    qualifier = info.get("qualifier")

    # A limit (for example >10) is not an exact value: do not classify it.
    if is_limit and name != "egfr":
        result["tier"] = "confirm"
        result["needs_confirmation"] = True
        result["notes"].append(
            f"Reported as a limit ({qualifier}{value}), not an exact value. Please confirm."
        )
        return result

    if name == "egfr":
        category = egfr_category(value, cfg)
        result["tier"] = category
        if is_limit:
            result["needs_confirmation"] = True
            direction = "or better" if qualifier == ">" else "or worse"
            result["notes"].append(
                f"Reported as {qualifier}{value}: category {category} {direction}. Please confirm."
            )
        if category not in cfg["version_1_egfr_categories"]:
            result["out_of_scope"] = True
            result["notes"].append("Outside the CKD stage 3 to 5 group this version is designed for.")
        return result

    if name == "potassium":
        result["tier"] = potassium_tier(value, cfg)
    elif name == "phosphorus":
        p = cfg["phosphorus_mmol_L"]
        result["tier"] = range_tier(value, p["min"], p["max"])
    elif name == "sodium":
        s = cfg["sodium_serum_mmol_L"]
        result["tier"] = range_tier(value, s["min"], s["max"])
        result["notes"].append("Blood sodium is not the same as dietary sodium.")
    return result


def evaluate(validated, cfg=None):
    cfg = cfg or load_config()
    fields = {n: evaluate_field(n, info, cfg) for n, info in validated["fields"].items()}
    messages = cfg["messages"]
    alerts = []

    tier = fields["potassium"]["tier"]
    if tier in ("critical", "critical_low"):
        guidance = "blocked_critical"
        alerts.append(messages["critical_potassium"])
    elif tier in ("unknown", "confirm"):
        guidance = "needs_confirmation"
        alerts.append(messages["potassium_unconfirmed"])
    else:
        guidance = "allowed"
        if tier == "caution":
            alerts.append(messages["caution_potassium"])
        elif tier == "low":
            alerts.append(messages["low_potassium"])

    if fields["egfr"].get("out_of_scope"):
        alerts.append(messages["out_of_scope"])

    return {
        "report_date": validated.get("report_date"),
        "fields": fields,
        "food_guidance": guidance,
        "alerts": alerts,
        "requires_confirmation": any(f["needs_confirmation"] for f in fields.values()),
        "validation_messages": validated.get("messages", []),
    }


def reference_guidance(cfg=None):
    cfg = cfg or load_config()
    return {k: v for k, v in cfg["dietary_reference"].items() if not k.startswith("_")}


if __name__ == "__main__":
    cache_path = Path(__file__).parent / "samples" / "parsed_cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8"))
    cfg = load_config()
    for name, parsed in sorted(cache.items()):
        result = evaluate(validate_report(parsed), cfg)
        print("=====", name)
        for fname, f in result["fields"].items():
            extra = "  (confirm)" if f["needs_confirmation"] else ""
            print(f"   {fname}: {f['tier']}  {f['value']} {f['unit'] or ''}{extra}")
        print("   food guidance:", result["food_guidance"])
        for a in result["alerts"]:
            print("   !", a)