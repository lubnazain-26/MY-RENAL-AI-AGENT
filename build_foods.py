import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["FDC_API_KEY"]
BASE = "https://api.nal.usda.gov/fdc/v1/food/"

# USDA nutrient number -> our name
NUTRIENTS = {"203": "protein", "269": "sugars", "305": "phosphorus",
             "306": "potassium", "307": "sodium"}

# key: (fdcId, form)
FOODS = {
    "banana_raw": (173944, "raw"),
    "potato_raw": (170026, "raw, flesh and skin"),
    "potato_boiled": (170438, "boiled in skin, flesh, no salt"),
    "spinach_raw": (168462, "raw"),
    "spinach_boiled": (168463, "boiled, drained, no salt"),
    "beets_raw": (169145, "raw"),
    "beets_boiled": (169146, "boiled, drained"),
    "beet_greens_raw": (170375, "raw"),
    "beet_greens_boiled": (170376, "boiled, drained, no salt"),
    "asparagus_raw": (168389, "raw"),
    "asparagus_boiled": (168390, "boiled, drained"),
    "chard_raw": (169991, "raw"),
    "chard_boiled": (170401, "boiled, drained, no salt"),
    "dates_medjool": (168191, "dried"),
    "dates_deglet_noor": (171726, "dried"),
    "kale_raw": (168421, "raw"),
    "kale_boiled": (169238, "boiled, drained, no salt"),
    "rice_white_cooked": (168878, "cooked, regular, enriched"),
    "chicken_breast_roasted": (171477, "meat only, roasted"),
    "lentils_boiled": (172421, "boiled, no salt"),
    "egg_hard_boiled": (173424, "hard-boiled"),
    "apple_raw": (168202, "raw, golden delicious, with skin"),
    "tomato_raw": (170457, "raw"),
    "yogurt_plain_whole": (171284, "plain, whole milk"),
    "avocado_raw": (171705, "raw"),
    "orange_raw": (169918, "raw, Florida"),
    "sweet_potato_baked": (168483, "baked in skin, flesh, no salt"),
    "almonds": (170567, "raw"),
    "cabbage_raw": (169975, "raw"),
    "cucumber_raw": (168409, "raw, with peel"),
    "cauliflower_raw": (169986, "raw"),
    "pita_white": (174915, "white, enriched"),
    "tuna_light_canned_water": (171986, "canned in water, no salt, drained"),
    "coffee_brewed": (171890, "brewed with tap water"),
    "milk_whole": (171265, "whole, 3.25% milkfat, fluid"),
    "chickpeas_boiled": (173757, "boiled, no salt"),
    "cheddar_sharp_sliced": (170899, "sharp, sliced"),
}


def fetch(fdc_id):
    r = requests.get(f"{BASE}{fdc_id}", params={"api_key": API_KEY}, timeout=60)
    r.raise_for_status()
    return r.json()


out = {}
missing_report = []

for key, (fdc_id, form) in FOODS.items():
    try:
        d = fetch(fdc_id)
    except Exception as e:
        print("FAILED:", key, fdc_id, str(e)[:100])
        continue

    per100 = {name: {"value": None, "unit": None} for name in NUTRIENTS.values()}
    for n in d.get("foodNutrients", []):
        nutrient = n.get("nutrient") or {}
        num = str(nutrient.get("number"))
        if num in NUTRIENTS and n.get("amount") is not None:
            per100[NUTRIENTS[num]] = {"value": n["amount"], "unit": nutrient.get("unitName")}

    portions = []
    for p in d.get("foodPortions", []):
        grams = p.get("gramWeight")
        label = p.get("modifier") or p.get("portionDescription")
        if grams and label:
            portions.append({"amount": p.get("amount"), "label": label, "grams": grams})

    out[key] = {
        "fdc_id": fdc_id,
        "description": d.get("description"),
        "data_type": d.get("dataType"),
        "form": form,
        "basis": "per 100 g",
        "per_100g": per100,
        "portions": portions,
    }

    missing = [name for name, v in per100.items() if v["value"] is None]
    if missing:
        missing_report.append((key, missing))
    k = per100["potassium"]["value"]
    p_ = per100["phosphorus"]["value"]
    na = per100["sodium"]["value"]
    print(f"{key}: K={k} P={p_} Na={na} portions={len(portions)}")
    time.sleep(0.3)

path = Path(__file__).parent / "foods_data.json"
path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\nSaved {len(out)} foods to {path.name}")
print("\nFoods with a missing nutrient (these will be treated as UNKNOWN):")
for key, names in missing_report:
    print("  ", key, "->", ", ".join(names))