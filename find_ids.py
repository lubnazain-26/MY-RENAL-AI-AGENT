import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY=os.environ["FDC_API_KEY"]
URL="https://api.nal.usda.gov/fdc/v1/foods/search"

FOODS = [
    "milk, whole, 3.25% milkfat",
    "chickpeas garbanzo beans mature seeds cooked boiled without salt",
    "orange juice raw",
    "cheese cheddar",
]
for name in FOODS:
    data= requests.get(URL,params={
        "query": name,
        "pageSize":5,
        "dataType":"SR Legacy",
        "api_key": API_KEY,
    }).json()
    print("====",name)
    for food in data.get("foods",[]):
        print(f" {food['fdcId']} {food["description"]}")