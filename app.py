import json
import os
from pathlib import Path

import streamlit as st

# A deployed app keeps secrets in Streamlit's settings; locally they come from .env
try:
    if "GEMINI_API_KEY" in st.secrets:
        os.environ.setdefault("GEMINI_API_KEY", str(st.secrets["GEMINI_API_KEY"]))
except Exception:
    pass

from agent import answer
from rules import evaluate, load_config, reference_guidance
from validate import validate_report

st.set_page_config(page_title="Renal Nutrition Co-Pilot (prototype)")

MAX_QUESTIONS = 15

SAMPLE_NOTES = {
    "report1.png": "clean report, no collection date",
    "report2.png": "potassium 6.2 (critical)",
    "report3.png": "potassium 5.4 (caution)",
    "report4.png": "phosphorus missing",
    "report5.png": "two dates, mEq/L units",
    "report6.png": "eGFR printed as >90",
}

PROFILES = {
    "Please choose": None,
    "CKD, not on dialysis, no transplant": "non_dialysis",
    "I am on dialysis": "dialysis",
    "I have had a kidney transplant": "transplant",
    "I am not sure": "not_sure",
}

TIER_LABELS = {
    "normal": "Normal",
    "in_range": "In range",
    "caution": "Above usual range (caution)",
    "critical": "Critical",
    "critical_low": "Critically low",
    "low": "Below usual range",
    "above_range": "Above range",
    "below_range": "Below range",
    "unknown": "Unknown (not on report)",
    "confirm": "Please confirm",
}

BASE = Path(__file__).parent
cache = json.loads((BASE / "samples" / "sample_results.json").read_text(encoding="utf-8"))
cfg = load_config()

st.title("Renal Nutrition Co-Pilot")
st.caption(
    "Prototype for a personal project. Synthetic data only. "
    "It supports, and never replaces, your care team."
)

with st.sidebar:
    st.header("1. Choose a report")
    sample = st.selectbox(
        "Sample report (synthetic)",
        options=sorted(cache),
        format_func=lambda n: f"{n}: {SAMPLE_NOTES.get(n, '')}",
    )
    try:
        st.caption("Debug: secret names = " + ", ".join(st.secrets.keys()))
    except Exception as e:
        st.caption("Debug: secrets unreadable: " + type(e).__name__)

    st.caption("Debug: key in environment = " + str(bool(os.environ.get("GEMINI_API_KEY"))))
    st.caption("Debug step: " + str(st.session_state.get("dbg", "none yet")))
    st.header("2. Your situation")
    profile_label = st.selectbox("Which describes you?", list(PROFILES))
    profile = PROFILES[profile_label]
    st.caption(
        "Version 1 gives food guidance only for CKD stages 3 to 5 without dialysis or a transplant. "
        "Urgent potassium alerts are shown for everyone."
    )

if profile is None:
    st.info("Please choose which description fits you in the left panel.")
    st.stop()

validated = validate_report(cache[sample])
result = evaluate(validated, cfg, profile)

# ---------- alerts ----------
critical_text = cfg["messages"]["critical_potassium"]
if critical_text in result["alerts"]:
    show = st.error
elif result["alerts"]:
    show = st.warning
else:
    show = None

if show is None:
    st.success(result["info"][0] if result["info"] else
        "No alerts from these results. Your dietitian still sets your personal targets.")
else:
    for a in result["alerts"]:
        show(a)

if result["requires_confirmation"]:
    st.info("Some values are missing or need checking. Please check them against your report.")

# ---------- values ----------
st.subheader("Your results")
st.markdown("**Collection date:** " + (result["report_date"] or "not found (needs to be entered)"))

rows = []
for name, label in [("potassium", "Potassium"), ("phosphorus", "Phosphorus"),
                    ("sodium", "Sodium (blood)"), ("egfr", "eGFR")]:
    f = result["fields"][name]
    v = validated["fields"][name]
    if f["value"] is None:
        value = "not on report"
    else:
        value = f"{v.get('qualifier') or ''}{f['value']} {f['unit'] or ''}".strip()
    rows.append({
        "Test": label,
        "Value": value,
        "Result": TIER_LABELS.get(f["tier"], f"Category {f['tier']}"),
        "Check": "Please confirm" if f["needs_confirmation"] else "",
    })
st.table(rows)

if result["nutrients_to_limit"]:
    st.markdown("**Your results flag these nutrients to limit:** " + ", ".join(result["nutrients_to_limit"]))

with st.expander("What the guidelines say"):
    for k, v in reference_guidance(cfg).items():
        st.markdown(f"**{k.capitalize()}:** {v}")

# ---------- confirmation ----------
confirmed = st.checkbox(
    "I have checked these values against my lab report",
    key=f"confirm|{sample}|{profile}",
)
if not confirmed:
    st.info("Tick the box above to open the chat.")
    st.stop()

# ---------- chat ----------
st.subheader("Ask about a food")
st.caption(
    "Answers use a Gemini language model. Rules, food data and safety checks are code. "
    "If your results block food guidance, the chat says so and the AI is not called."
)

chat_key = f"{sample}|{profile}"
if st.session_state.get("chat_key") != chat_key:
    st.session_state.chat_key = chat_key
    st.session_state.messages = []
st.session_state.setdefault("question_count", 0)

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m["role"] == "assistant":
            with st.expander("How this answer was decided"):
                st.json(m["trail"])

st.caption(f"Questions used in this session: {st.session_state.question_count} of {MAX_QUESTIONS}")
prompt = st.chat_input("For example: What is in a medium banana?")
if prompt:
    if st.session_state.question_count >= MAX_QUESTIONS:
        st.warning("This demo is limited to 15 questions per session. Please refresh the page to start again.")
    else:
        st.session_state.question_count += 1
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.session_state.dbg = "1 before answer"
        with st.spinner("Checking..."):
            try:
                r = answer(prompt, validated, profile=profile)
            except Exception as e:
                st.session_state.dbg = "2 error: " + type(e).__name__ + ": " + str(e)[:200]
                st.session_state.question_count -= 1
                st.session_state.messages.pop()
                st.error("The AI service is busy right now. Please wait a minute and try again.")
                st.stop()
        st.session_state.dbg = "3 answer received"
        st.session_state.messages.append({
            "role": "assistant", "content": r["text"], "trail": r["trail"],
        })
        st.session_state.dbg = "4 about to rerun"
        st.rerun()