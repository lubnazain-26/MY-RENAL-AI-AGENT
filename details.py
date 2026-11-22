import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["FDC_API_KEY"]

FDC_ID = 173944  # Bananas, raw

data = requests.get(
    f"https://api.nal.usda.gov/fdc/v1/food/{FDC_ID}",
    params={"api_key": API_KEY},
).json()

print(data.get("description"))
print()

print("Potassium per 100 g:")
for n in data["foodNutrients"]:
    if n["nutrient"]["number"] == "306":
        print("   ", n["amount"], n["nutrient"]["unitName"])

print()
print("Portions:")
for p in data.get("foodPortions", []):
    print("   ", p.get("amount"), p.get("modifier"), p.get("portionDescription"), "=", p.get("gramWeight"), "g")