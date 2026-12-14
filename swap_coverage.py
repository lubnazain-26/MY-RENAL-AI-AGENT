from food_tools import find_alternatives, load_foods

data = load_foods()
with_option, without = [], []
for key in data:
    r = find_alternatives(key.replace("_", " "), ["potassium"], data=data)
    (with_option if r["status"] == "ok" else without).append(key)

print(f"{len(with_option)} of {len(data)} foods have at least one lower-potassium option in their group")
print("No option:", without)