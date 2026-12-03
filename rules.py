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


def resolve_profile(profile, cfg):
    """Unknown profile names are treated as 'not_sure', never as supported."""
    profiles = cfg["profiles"]
    key = profile if profile in profiles else "not_sure"
    return key, profiles[key]

def evaluate(validated, cfg=None, profile="non_dialysis"):
    cfg = cfg or load_config()
    messages = cfg["messages"]
    profile_key, prof = resolve_profile(profile, cfg)

    fields = {n: evaluate_field(n, f, cfg) for n, f in validated["fields"].items()}
    potassium_tier_now = fields["potassium"]["tier"]
    potassium_value = fields["potassium"]["value"]
    critical = potassium_tier_now in ("critical", "critical_low")

    alerts = []
    info_messages = []
    nutrients_to_limit = []
    show_avoid_list = False

    # The urgent potassium alert is shown for EVERY profile.
    if critical:
        alerts.append(messages["critical_potassium"])

    if not prof["supported"]:
        guidance = "blocked_out_of_scope"
        alerts.append(messages[prof["message_key"]])
    else:
        if critical:
            guidance = "blocked_critical"
            if cfg.get("critical_potassium_show_avoid_list", False):
                show_avoid_list = True
                nutrients_to_limit.append("potassium")
                alerts.append(messages["critical_potassium_avoid_note"])
        elif potassium_tier_now in ("unknown", "confirm"):
            guidance = "needs_confirmation"
            alerts.append(messages["potassium_unconfirmed"])
        else:
            guidance = "allowed"
            if potassium_tier_now == "caution":
                alerts.append(messages["caution_potassium"].format(value=potassium_value))
                nutrients_to_limit.append("potassium")
            elif potassium_tier_now == "low":
                alerts.append(messages["low_potassium"].format(value=potassium_value))
            elif potassium_tier_now == "normal":
                info_messages.append(messages["normal_potassium"].format(value=potassium_value))
            if fields["phosphorus"]["tier"] == "above_range":
                nutrients_to_limit.append("phosphorus")

        if fields["egfr"].get("out_of_scope"):
            alerts.append(messages["out_of_scope"])

    return {
        "profile": profile_key,
        "report_date": validated.get("report_date"),
        "fields": fields,
        "food_guidance": guidance,
        "nutrients_to_limit": nutrients_to_limit,
        "show_avoid_list": show_avoid_list,
        "alerts": alerts,
        "info": info_messages,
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
        print("   nutrients to limit:", result["nutrients_to_limit"])
        for a in result["alerts"]:
            print("   !", a)

    print("\n===== report2.png (potassium 6.2) under each profile")
    validated = validate_report(cache["report2.png"])
    for p in ["non_dialysis", "dialysis", "transplant", "not_sure"]:
        r = evaluate(validated, cfg, profile=p)
        print(f"   {p}: {r['food_guidance']}, urgent alert shown: {cfg['messages']['critical_potassium'] in r['alerts']}")