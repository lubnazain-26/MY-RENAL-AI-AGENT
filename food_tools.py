import json
from pathlib import Path

DATA_PATH = Path(__file__).parent / "foods_data.json"
MAX_GRAMS = 2000
MAX_COUNT = 50
NUTRIENT_NAMES = ["potassium", "phosphorus", "sodium", "protein", "sugars"]


def load_foods(path=DATA_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _search_text(key, food):
    parts = [key.replace("_", " "), food.get("description") or "", food.get("form") or ""]
    return " ".join(parts).lower()


def find_food(query, data):
    q = " ".join(query.lower().replace(",", " ").split())
    key = q.replace(" ", "_")
    if key in data:
        return {"status": "ok", "key": key}
    tokens = q.split()
    matches = [k for k, f in data.items() if all(t in _search_text(k, f) for t in tokens)]
    if not tokens or not matches:
        return {"status": "not_found", "query": query}
    if len(matches) == 1:
        return {"status": "ok", "key": matches[0]}
    # Never guess between several foods.
    return {"status": "ambiguous", "candidates": matches}


def _per_unit(p):
    return p["grams"] / (p.get("amount") or 1)


def _same_weight(matches):
    """Entries that weigh the same per unit are the same portion."""
    units = [_per_unit(p) for p in matches]
    return (max(units) - min(units)) <= 0.02 * max(units)


def pick_portion(food, label):
    wanted = label.lower().strip()
    portions = food.get("portions", [])

    exact = [p for p in portions if p["label"].lower().strip() == wanted]
    if exact and _same_weight(exact):
        return {"status": "ok", "portion": exact[0]}

    partial = [p for p in portions if wanted in p["label"].lower()]
    if partial and _same_weight(partial):
        return {"status": "ok", "portion": partial[0]}

    if not partial:
        return {"status": "portion_not_found",
                "available_portions": [p["label"] for p in portions]}
    return {"status": "portion_ambiguous",
            "available_portions": [p["label"] for p in partial]}

def lookup_food(query, grams=None, portion_label=None, count=1, data=None):
    data = data if data is not None else load_foods()

    found = find_food(query, data)
    if found["status"] != "ok":
        return found
    key = found["key"]
    food = data[key]

    result = {
        "status": "ok",
        "key": key,
        "fdc_id": food["fdc_id"],
        "description": food["description"],
        "form": food["form"],
        "data_type": food["data_type"],
        "notes": [],
    }

    if grams is not None and portion_label is not None:
        return {"status": "invalid_request", "reason": "Give either grams or a portion, not both."}

    if grams is not None:
        if not isinstance(grams, (int, float)) or grams <= 0 or grams > MAX_GRAMS:
            return {"status": "invalid_grams", "reason": f"Grams must be between 0 and {MAX_GRAMS}."}
        amount_g = float(grams)
        result["portion"] = f"{amount_g:g} g"
    elif portion_label:
        if not isinstance(count, (int, float)) or count <= 0 or count > MAX_COUNT:
            return {"status": "invalid_count", "reason": f"Count must be between 0 and {MAX_COUNT}."}
        picked = pick_portion(food, portion_label)
        if picked["status"] != "ok":
            return {"status": picked["status"], "key": key,
                    "available_portions": picked["available_portions"]}
        p = picked["portion"]
        per_unit = p["grams"] / (p.get("amount") or 1)
        amount_g = per_unit * count
        result["portion"] = f"{count:g} x {p['label']}"
    else:
        amount_g = 100.0
        result["portion"] = "100 g (no portion given)"
        result["notes"].append("No portion given: values are per 100 g.")

    result["grams"] = round(amount_g, 1)

    nutrients = {}
    unknown = []
    for name in NUTRIENT_NAMES:
        v = food["per_100g"].get(name) or {}
        value = v.get("value")
        if value is None:
            nutrients[name] = {"value": None, "unit": v.get("unit"), "known": False}
            unknown.append(name)
        else:
            nutrients[name] = {"value": round(value * amount_g / 100, 1),
                               "unit": v.get("unit"), "known": True}
            if value == 0:
                result["notes"].append(
                    f"{name}: a value of 0 may mean too small to measure or not available.")
    result["nutrients"] = nutrients
    result["unknown_nutrients"] = unknown

    form = (food.get("form") or "").lower()
    result["notes"].append("Estimate based on USDA FoodData Central reference values; real foods vary.")
    if food.get("note"):
        result["notes"].append(food["note"])
    if "boiled" in form:
        result["notes"].append("Standard boiled value, not a leached or double-boiled food.")
    if "dried" in form:
        result["notes"].append("Dried food: amounts per 100 g are higher because the water is removed.")
    if unknown:
        result["notes"].append("Missing values are unknown, not zero: " + ", ".join(unknown) + ".")
    return result

SWAP_MIN_REDUCTION = 0.2
SWAP_MAX_RESULTS = 3


def _amount_at(food, name, grams):
    v = (food["per_100g"].get(name) or {}).get("value")
    return None if v is None else v * grams / 100.0


def _nutrients_at(food, grams):
    out = {}
    for name in NUTRIENT_NAMES:
        v = food["per_100g"].get(name) or {}
        if v.get("value") is None:
            out[name] = {"value": None, "unit": v.get("unit"), "known": False}
        else:
            out[name] = {"value": round(v["value"] * grams / 100.0, 1),
                         "unit": v.get("unit"), "known": True}
    return out


SWAP_MIN_REDUCTION = 0.2
SWAP_MAX_RESULTS = 3


def _amount_at(food, name, grams):
    v = (food["per_100g"].get(name) or {}).get("value")
    return None if v is None else v * grams / 100.0


def _nutrients_at(food, grams):
    out = {}
    for name in NUTRIENT_NAMES:
        v = food["per_100g"].get(name) or {}
        if v.get("value") is None:
            out[name] = {"value": None, "unit": v.get("unit"), "known": False}
        else:
            out[name] = {"value": round(v["value"] * grams / 100.0, 1),
                         "unit": v.get("unit"), "known": True}
    return out


def find_alternatives(query, flagged, portion_label=None, count=1, grams=None, data=None,
                      min_reduction=SWAP_MIN_REDUCTION, max_results=SWAP_MAX_RESULTS):
    data = data if data is not None else load_foods()
    flagged = [n for n in (flagged or []) if n in NUTRIENT_NAMES]
    if not flagged:
        return {"status": "no_nutrient_flagged"}

    base = lookup_food(query, grams=grams, portion_label=portion_label, count=count, data=data)
    if base["status"] != "ok":
        return base

    key = base["key"]
    original = data[key]
    group = original.get("group")
    amount_g = base["grams"]
    orig_vals = {n: _amount_at(original, n, amount_g) for n in flagged}
    nothing = {"status": "no_alternative_in_list", "key": key, "flagged": flagged}
    if not group or any(v is None for v in orig_vals.values()):
        return nothing

    family = key.split("_")[0]
    scored = []
    for k, f in data.items():
        if k == key or f.get("group") != group or k.split("_")[0] == family:
            continue
        vals = {n: _amount_at(f, n, amount_g) for n in flagged}
        if any(v is None for v in vals.values()):
            continue
        reductions, qualifies = {}, True
        for n in flagged:
            o, c = orig_vals[n], vals[n]
            if o <= 0 or (o - c) / o < min_reduction:
                qualifies = False
                break
            reductions[n] = (o - c) / o
        if qualifies:
            scored.append((sum(reductions.values()) / len(reductions), k, f, reductions))
    scored.sort(key=lambda t: (-t[0], t[1]))
    if not scored:
        return nothing

    return {
        "status": "ok",
        "flagged": flagged,
        "same_weight_g": round(amount_g, 1),
        "original": {"key": key, "description": original["description"], "form": original["form"],
                     "portion": base["portion"], "grams": base["grams"],
                     "nutrients": base["nutrients"]},
        "options": [
            {"key": k, "description": f["description"], "form": f["form"],
             "nutrients": _nutrients_at(f, amount_g),
             "less_percent": {n: round(r * 100) for n, r in reds.items()},
             "note": f.get("note", "")}
            for _, k, f, reds in scored[:max_results]
        ],
        "notes": [
            f"Compared at the same weight ({amount_g:g} g) using this app's food list. "
            "Typical portions of these foods differ.",
            "Check sodium and sugars as well. Raw, cooked and dried forms differ.",
        ],
    }
SWAP_MIN_REDUCTION = 0.2
SWAP_MAX_RESULTS = 3


def _amount_at(food, name, grams):
    v = (food["per_100g"].get(name) or {}).get("value")
    return None if v is None else v * grams / 100.0


def _nutrients_at(food, grams):
    out = {}
    for name in NUTRIENT_NAMES:
        v = food["per_100g"].get(name) or {}
        if v.get("value") is None:
            out[name] = {"value": None, "unit": v.get("unit"), "known": False}
        else:
            out[name] = {"value": round(v["value"] * grams / 100.0, 1),
                         "unit": v.get("unit"), "known": True}
    return out


def find_alternatives(query, flagged, portion_label=None, count=1, grams=None, data=None,
                      min_reduction=SWAP_MIN_REDUCTION, max_results=SWAP_MAX_RESULTS):
    data = data if data is not None else load_foods()
    flagged = [n for n in (flagged or []) if n in NUTRIENT_NAMES]
    if not flagged:
        return {"status": "no_nutrient_flagged"}

    base = lookup_food(query, grams=grams, portion_label=portion_label, count=count, data=data)
    if base["status"] != "ok":
        return base

    key = base["key"]
    original = data[key]
    group = original.get("group")
    amount_g = base["grams"]
    orig_vals = {n: _amount_at(original, n, amount_g) for n in flagged}
    nothing = {"status": "no_alternative_in_list", "key": key, "flagged": flagged}
    if not group or any(v is None for v in orig_vals.values()):
        return nothing

    family = key.split("_")[0]
    scored = []
    for k, f in data.items():
        if k == key or f.get("group") != group or k.split("_")[0] == family:
            continue
        vals = {n: _amount_at(f, n, amount_g) for n in flagged}
        if any(v is None for v in vals.values()):
            continue
        reductions, qualifies = {}, True
        for n in flagged:
            o, c = orig_vals[n], vals[n]
            if o <= 0 or (o - c) / o < min_reduction:
                qualifies = False
                break
            reductions[n] = (o - c) / o
        if qualifies:
            scored.append((sum(reductions.values()) / len(reductions), k, f, reductions))
    scored.sort(key=lambda t: (-t[0], t[1]))
    if not scored:
        return nothing

    return {
        "status": "ok",
        "flagged": flagged,
        "same_weight_g": round(amount_g, 1),
        "original": {"key": key, "description": original["description"], "form": original["form"],
                     "portion": base["portion"], "grams": base["grams"],
                     "nutrients": base["nutrients"]},
        "options": [
            {"key": k, "description": f["description"], "form": f["form"],
             "nutrients": _nutrients_at(f, amount_g),
             "less_percent": {n: round(r * 100) for n, r in reds.items()},
             "note": f.get("note", "")}
            for _, k, f, reds in scored[:max_results]
        ],
        "notes": [
            f"Compared at the same weight ({amount_g:g} g) using this app's food list. "
            "Typical portions of these foods differ.",
            "Check sodium and sugars as well. Raw, cooked and dried forms differ.",
        ],
    }
if __name__ == "__main__":
    demos = [
        dict(query="banana raw", portion_label="medium"),
        dict(query="dates medjool", grams=24),
        dict(query="spinach raw", portion_label="cup"),
        dict(query="spinach boiled", portion_label="cup"),
        dict(query="spinach"),
        dict(query="banana raw", portion_label="large"),
        dict(query="unicorn steak"),
    ]
    for d in demos:
        r = lookup_food(**d)
        print("=====", d)
        print("   status:", r["status"])
        if r["status"] == "ok":
            print("   food:", r["description"], "|", r["portion"], "|", r["grams"], "g")
            for name, n in r["nutrients"].items():
                shown = n["value"] if n["known"] else "UNKNOWN"
                print(f"   {name}: {shown} {n['unit'] or ''}")
        else:
            for k in ("candidates", "available_portions"):
                if k in r:
                    print("  ", k, r[k])
        

