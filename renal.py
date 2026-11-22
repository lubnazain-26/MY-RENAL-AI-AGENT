import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["FDC_API_KEY"]
URL = "https://api.nal.usda.gov/fdc/v1/foods/search"

WANTED = {
    203: "Protein",
    269: "Sugars",
    305: "Phosphorus",
    306: "Potassium",
    307: "Sodium",
}
FOODS = [
    "beets raw",
    "beets cooked boiled drained",
    "asparagus chard raw",
    "asparagus chard cooked boiled drained",
]

for name in FOODS:
    data = requests.get(URL, params={
        "query": name,
        "pageSize": 5,
        "dataType": "SR Legacy",
        "api_key": API_KEY,
    }).json()

    print("=====", name, "| total matches:", data["totalHits"])
    for food in data["foods"]:
        print(food["description"], "| id:", food["fdcId"], "|", food.get("foodCategory", ""))
        found = {}
        for n in food["foodNutrients"]:
            num = int(n["nutrientNumber"])
            if num in WANTED:
                found[WANTED[num]] = f'{n["value"]} {n["unitName"]}'
        for label in WANTED.values():
            print("   ", label, found.get(label, "missing"))
    print()