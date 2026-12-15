import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["FDC_API_KEY"]
BASE = "https://api.nal.usda.gov/fdc/v1/food/"
DATA_PATH = Path(__file__).parent / "foods_data.json"
NUTRIENTS = {"203": "protein", "269": "sugars", "305": "phosphorus",
             "306": "potassium", "307": "sodium"}

GROUPS = {
    "banana_raw": "fruit", "apple_raw": "fruit", "orange_raw": "fruit", "avocado_raw": "fruit",
    "dates_medjool": "fruit", "dates_deglet_noor": "fruit",
    "potato_raw": "starchy_veg", "potato_boiled": "starchy_veg", "sweet_potato_baked": "starchy_veg",
    "spinach_raw": "vegetable", "spinach_boiled": "vegetable", "beets_raw": "vegetable",
    "beets_boiled": "vegetable", "beet_greens_raw": "vegetable", "beet_greens_boiled": "vegetable",
    "asparagus_raw": "vegetable", "asparagus_boiled": "vegetable", "chard_raw": "vegetable",
    "chard_boiled": "vegetable", "kale_raw": "vegetable", "kale_boiled": "vegetable",
    "tomato_raw": "vegetable", "cabbage_raw": "vegetable", "cucumber_raw": "vegetable",
    "cauliflower_raw": "vegetable",
    "rice_white_cooked": "grain_bread", "pita_white": "grain_bread",
    "lentils_boiled": "legume", "chickpeas_boiled": "legume",
    "chicken_breast_roasted": "meat_fish_egg", "egg_hard_boiled": "meat_fish_egg",
    "tuna_light_canned_water": "meat_fish_egg",
    "milk_whole": "dairy", "yogurt_plain_whole": "dairy", "cheddar_sharp_sliced": "dairy",
    "almonds": "nuts_seeds", "coffee_brewed": "drink",
}

# key: (fdcId, form, group, note). Leave the ID as None until you have found and checked it.
NEW_FOODS = {
    "hummus": (174289, "commercial", "legume", "Generic USDA entry; real hummus varies."),
    "falafel": (172455, "home-prepared, fried", "legume", "Generic USDA entry; real falafel varies."),
    "chapati": (171844, "plain, commercially prepared", "grain_bread",
                "Generic USDA entry; real chapati varies."),
    "rice_brown_cooked": (169704, "brown, long-grain, cooked", "grain_bread", ""),
    "pita_whole_wheat": (174916, "whole-wheat", "grain_bread", ""),
    "bulgur_cooked": (170287, "cooked", "grain_bread", ""),
    "couscous_cooked": (169700, "cooked", "grain_bread", ""),
    "fava_beans_boiled": (173753, "mature seeds, boiled, no salt", "legume", ""),
    "feta": (173420, "feta", "dairy", ""),
    "labneh_proxy": (171304, "plain Greek, whole milk", "dairy",
                     "Proxy: strained Greek yogurt is used for labneh. Real labneh varies."),
    "tahini": (170189, "sesame butter, roasted kernels", "nuts_seeds", ""),
    "eggplant_boiled": (169229, "boiled, drained, no salt", "vegetable", ""),
    "zucchini_boiled": (169292, "boiled, drained, no salt", "vegetable", ""),
}


def fetch(fdc_id):
    r = requests.get(f"{BASE}{fdc_id}", params={"api_key": API_KEY}, timeout=60)
    r.raise_for_status()
    return r.json()


def build_entry(d, fdc_id, form, group, note):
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
    entry = {"fdc_id": fdc_id, "description": d.get("description"), "data_type": d.get("dataType"),
             "form": form, "basis": "per 100 g", "per_100g": per100, "portions": portions,
             "group": group}
    if note:
        entry["note"] = note
    return entry


data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
for key, group in GROUPS.items():
    if key in data:
        data[key]["group"] = group

waiting = []
for key, (fdc_id, form, group, note) in NEW_FOODS.items():
    if fdc_id is None:
        waiting.append(key)
        continue
    if key in data and data[key].get("fdc_id") == fdc_id:
        data[key]["group"] = group
        continue
    try:
        data[key] = build_entry(fetch(fdc_id), fdc_id, form, group, note)
    except Exception as e:
        print("FAILED:", key, fdc_id, str(e)[:100])
        continue
    unknown = [n for n, v in data[key]["per_100g"].items() if v["value"] is None]
    print("added:", key, "| unknown:", unknown or "none")
    time.sleep(0.3)

DATA_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\nSaved {len(data)} foods.")
print("Foods without a group:", [k for k, v in data.items() if not v.get("group")] or "none")
print("Waiting for an ID:", waiting or "none")