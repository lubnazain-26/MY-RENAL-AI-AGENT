import os

import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["FDC_API_KEY"]
URL = "https://api.nal.usda.gov/fdc/v1/foods/search"
TYPES = ["SR Legacy", "Survey (FNDDS)"]

FOODS = [
    "hummus commercial",
    "falafel home-prepared",
    "chapati roti plain",
    "bread naan plain",
    "rice basmati cooked",
    "rice brown long-grain cooked",
    "bulgur cooked",
    "couscous cooked",
    "broadbeans fava beans cooked boiled without salt",
    "cheese feta",
    "seeds sesame butter tahini",
    "eggplant cooked boiled drained without salt",
    "squash summer zucchini cooked boiled drained without salt",
]


def search(name, data_type):
    r = requests.get(URL, params={"query": name, "pageSize": 5,
                                  "dataType": data_type, "api_key": API_KEY}, timeout=60)
    if r.status_code != 200:
        return None, f"HTTP {r.status_code}: {r.text[:150]}"
    try:
        return r.json().get("foods", []), None
    except ValueError:
        return None, f"not JSON: {r.text[:150]}"


for name in FOODS:
    print("=====", name)
    for t in TYPES:
        foods, err = search(name, t)
        if err:
            print(f"   [{t}] ERROR {err}")
            continue
        for f in foods:
            print(f"   {f['fdcId']}  {f['description']}  [{t}]")