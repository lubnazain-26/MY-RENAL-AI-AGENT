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
    if "boiled" in form:
        result["notes"].append("Standard boiled value, not a leached or double-boiled food.")
    if "dried" in form:
        result["notes"].append("Dried food: amounts per 100 g are higher because the water is removed.")
    if unknown:
        result["notes"].append("Missing values are unknown, not zero: " + ", ".join(unknown) + ".")
    return result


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