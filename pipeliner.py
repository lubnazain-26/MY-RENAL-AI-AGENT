import json
from pathlib import Path
from parser import parse_report
from validate import validate_report

base= Path(__file__).parent /"samples"
cache_path = base /"parsed_cache.json"
def load_cache():
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))
    return{}

def process(image_name):
    cache=load_cache()
    if image_name in cache:
        parsed = cache[image_name]
        print("  (Saved result, no API call)")
    else:
        parsed= parse_report(base / image_name)
        if parsed is not None:
            cache[image_name]=parsed
            cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
    if parsed is None:
        return None
    return validate_report(parsed)

if __name__=="__main__":
    for path in sorted(base.glob("report*.png")):
        print("====",path.name)
        result= process(path.name)
        if result is None:
            print("  FAILED to parse")
            continue
        for field, info in result["fields"].items():
            print(f"   {field}: {info['status']}  {info.get('qualifier') or ''}{info['value']} {info['unit'] or ''}")
        print("   date:", result["report_date"])
        print("   all_ok:", result["all_ok"])
        for msg in result["messages"]:
            print("   !", msg)