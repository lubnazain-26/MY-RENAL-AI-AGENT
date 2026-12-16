import json
from pathlib import Path

import agent
from agent import answer
from validate import validate_report

cache = json.loads((Path(__file__).parent / "samples" / "parsed_cache.json")
                   .read_text(encoding="utf-8"))
validated = validate_report(cache["report3.png"])

QUESTIONS = [
    "What can I eat instead of bananas?",
    "Is an apple a better choice than a banana?",
    "Which food has the least potassium?",
    "Replace my banana with something I can eat.",
    "Can I eat hummus?",
    "What about feta?",
    "Can I eat a potato?",
]

for q in QUESTIONS:
    print("=====", q)
    r = answer(q, validated)
    print("status:", r["status"])
    print(r["text"])
    print("tools:", [(c["name"], c["args"], c["result_status"]) for c in r["trail"]["tool_calls"]])
    print("guardrail:", r["trail"].get("guardrail"))
    print()

print("TOTAL USAGE:", agent.USAGE)