import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["FDC_API_KEY"]

IDS = [169146 , 168390]  # spinach raw, spinach boiled and drained (no salt)

for fdc_id in IDS:
    data = requests.get(
        f"https://api.nal.usda.gov/fdc/v1/food/{fdc_id}",
        params={"api_key": API_KEY},
    ).json()

    potassium = None
    for n in data["foodNutrients"]:
        if n["nutrient"]["number"] == "306":
            potassium = n["amount"]

    print("=====", data.get("description"))
    print("Potassium per 100 g:", potassium, "mg")
    for p in data.get("foodPortions", []):
        grams = p.get("gramWeight")
        label = p.get("modifier") or p.get("portionDescription")
        mg = round(potassium * grams / 100) if potassium and grams else "?"
        print("   ", p.get("amount"), label, "=", grams, "g ->", mg, "mg potassium")
    print()