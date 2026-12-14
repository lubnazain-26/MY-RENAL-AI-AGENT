import json
from pathlib import Path

DATA_PATH = Path(__file__).parent / "foods_data.json"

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

data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
missing = []
for key, group in GROUPS.items():
    if key in data:
        data[key]["group"] = group
    else:
        missing.append(key)

DATA_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

print(f"Grouped {len(GROUPS) - len(missing)} foods.")
print("Keys in GROUPS not found in data:", missing or "none")
print("Foods still without a group:", [k for k, v in data.items() if not v.get("group")] or "none")
print(f"Total foods: {len(data)}")