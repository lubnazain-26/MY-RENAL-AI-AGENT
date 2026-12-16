from food_tools import find_alternatives, load_foods

data = load_foods()


def coverage(flagged):
    with_option, without = [], []
    for key in data:
        r = find_alternatives(key.replace("_", " "), flagged, data=data)
        (with_option if r["status"] == "ok" else without).append(key)
    return with_option, without


for flagged in (["potassium"], ["phosphorus"], ["potassium", "phosphorus"]):
    w, wo = coverage(flagged)
    print(f"Flagged {' + '.join(flagged)}: {len(w)} of {len(data)} foods have at least one option")
    print("   No option:", wo)
    print()
    