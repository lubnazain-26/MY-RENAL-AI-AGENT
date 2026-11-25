import html
import json
import os
import time
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=120000),
)

MODELS = ["gemini-3.5-flash-lite", "gemini-3.7-flash", "gemini-3.8-flash"]
REFRESH = False  # set True for one run to ignore saved results


class Measurement(BaseModel):
    value: Optional[float] = None
    unit: Optional[str] = None
    qualifier: Optional[str] = None


class LabReport(BaseModel):
    report_date: Optional[str] = None
    egfr: Optional[Measurement] = None
    potassium: Optional[Measurement] = None
    phosphorus: Optional[Measurement] = None
    sodium: Optional[Measurement] = None


PROMPT = """Extract these fields from this lab report image:
- report_date: the sample COLLECTION date, formatted YYYY-MM-DD.
  Ignore printed, reported or issued dates.
- egfr, potassium, phosphorus, sodium: each with its numeric value
  and its unit copied exactly as printed, using plain text characters
  (write the squared sign as ², never as an HTML code).

Rules:
- If a field is not on the page, or has no numeric result (for example
  "nill", "N/A" or blank), return null for its value and unit.
  Never guess or calculate.
- If the printed result has a comparison sign (for example ">90" or "<1.5"),
  put the number in value and the sign (">" or "<") in qualifier.
  Otherwise qualifier must be null.
- Do not extract any other tests.
- Do not extract patient names or ID numbers."""


def parse_report(path):
    image_bytes = Path(path).read_bytes()
    for model in MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=[
                        types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
                        PROMPT,
                    ],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=LabReport,
                        temperature=0,
                    ),
                )
                return json.loads(response.text)
            except Exception as e:
                print(f"   {model} attempt {attempt + 1} failed: {str(e)[:100]}")
                time.sleep(5)
    return None


def norm_unit(u):
    u = html.unescape(u or "")        # turns &#178; and &sup2; into ²
    u = u.replace("²", "2")
    return u.replace(" ", "").lower()


FIELDS = ["egfr", "potassium", "phosphorus", "sodium"]

def run_scoring():
    base = Path(__file__).parent / "samples"
    answers = json.loads((base / "answer_key.json").read_text(encoding="utf-8"))
    
    cache_path = base / "parsed_cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}

    correct, total = 0, 0
    for name in sorted(answers):
        print("=====", name)
        image_file = base / name
        if not image_file.exists():
            print("   SKIPPED: file not found in samples")
            continue
        
        if name in cache and not REFRESH:
            result = cache[name]
            print("   (using saved result, no API call)")
        else:
            result = parse_report(image_file)
            if result is not None:
                cache[name] = result
                cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")

        if result is None:
            print("   FAILED to parse")
            total += 5
            continue
        print(json.dumps(result, indent=2, ensure_ascii=False))

        truth = answers[name]
        total += 1
        ok = result.get("report_date") == truth["report_date"]
        print("   date:", "OK" if ok else f"WRONG (got {result.get('report_date')}, expected {truth['report_date']})")
        correct += ok
        
        for f in FIELDS:
            total += 1
            got = result.get(f) or {}
            want = truth[f]
            ok = (got.get("value") == want["value"]
                  and norm_unit(got.get("unit")) == norm_unit(want["unit"])
                  and (got.get("qualifier") or None) == want.get("qualifier"))
            print(f"   {f}:", "OK" if ok else f"WRONG (got {got}, expected {want})")
            correct += ok
        
    print(f"\nScore: {correct}/{total} fields correct")

if __name__ == "__main__":
    run_scoring()
        