import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import streamlit as st

from rules import load_config, potassium_tier
from trends import FIELDS, UNITS, build_series, doctor_note, load_trend_config, trend_statements

st.set_page_config(page_title="Trend over time (prototype)")

BASE = Path(__file__).resolve().parent.parent
cfg = load_config()
tcfg = load_trend_config()
demo = json.loads((BASE / "samples" / "trend_demo.json").read_text(encoding="utf-8"))


def make_chart(series):
    fig, axes = plt.subplots(3, 1, figsize=(7, 8), sharex=True)
    k = cfg["potassium_mmol_L"]
    p = cfg["phosphorus_mmol_L"]
    bands = {"potassium": (k["normal_min"], k["normal_max"]),
             "phosphorus": (p["min"], p["max"]),
             "egfr": None}
    for ax, (name, label) in zip(axes, FIELDS):
        pts = series["points"][name]
        if pts:
            ax.plot([d for d, _ in pts], [v for _, v in pts], marker="o")
        else:
            ax.text(0.5, 0.5, "no usable results", ha="center", transform=ax.transAxes)
        band = bands[name]
        if band:
            ax.axhspan(band[0], band[1], alpha=0.15, label="typical range used by this app")
            ax.legend(loc="best", fontsize=8)
        if name == "potassium":
            ax.axhline(k["caution_max"], linestyle="--", color="red", linewidth=1)
        ax.set_ylabel(f"{label}\n({UNITS[name]})")
        ax.grid(alpha=0.3)
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig


st.title("Trend over time")
st.caption("Synthetic demo history. In a full version, every report would be confirmed by the "
           "patient first. This page describes the numbers only and does not say what they mean.")

scenario = st.selectbox("Demo history", list(demo["scenarios"]))
series = build_series(demo["scenarios"][scenario])

if not series["rows"]:
    st.warning("There are no dated results in this history.")
    st.stop()

pts = series["points"]["potassium"]
if pts and potassium_tier(pts[-1][1], cfg) in ("critical", "critical_low"):
    st.error(cfg["messages"]["critical_potassium"])
if series["skipped"]:
    st.info(f"{series['skipped']} report(s) were left out because they have no collection date.")

fig = make_chart(series)
st.pyplot(fig)
plt.close(fig)
st.caption("The shaded band is the typical range this app uses (proposed). "
           "The dashed red line on potassium is the app's proposed urgent threshold.")

st.subheader("What the numbers show")
for s in trend_statements(series, tcfg):
    st.markdown("- " + s["text"])
st.caption(tcfg["after_trends"])

st.subheader("Note for my care team")
note = doctor_note(series, tcfg, cfg)
st.code(note, language=None)
st.download_button("Download the note as a text file", note,
                   file_name="note_for_my_care_team.txt")