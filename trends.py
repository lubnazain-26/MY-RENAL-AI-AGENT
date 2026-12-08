import json
from datetime import date
from pathlib import Path

from rules import potassium_tier
from validate import validate_report

TREND_CONFIG_PATH = Path(__file__).parent / "trends_config.json"
FIELDS = [("potassium", "Potassium"), ("phosphorus", "Phosphorus"), ("egfr", "eGFR")]
UNITS = {"potassium": "mmol/L", "phosphorus": "mmol/L", "egfr": "mL/min/1.73 m2"}


def load_trend_config(path=TREND_CONFIG_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _parse_date(text):
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def build_series(history):
    """Validate every report, sort by date, and keep only exact, confirmed-quality values for trends."""
    by_date, skipped = {}, 0
    for parsed in history:
        d = _parse_date(parsed.get("report_date"))
        if d is None:
            skipped += 1                      # no collection date: cannot be placed in time
            continue
        by_date[d] = validate_report(parsed)  # a later report on the same date replaces the earlier one

    rows = []
    points = {name: [] for name, _ in FIELDS}
    for d in sorted(by_date):
        validated = by_date[d]
        row = {"date": d, "fields": {}}
        for name, _ in FIELDS:
            f = validated["fields"][name]
            if f["status"] == "ok":
                row["fields"][name] = {"display": f"{f['value']:g}", "value": f["value"]}
                points[name].append((d, f["value"]))
            elif f["status"] == "limit":      # a limit such as >90 is not an exact value
                row["fields"][name] = {"display": f"{f.get('qualifier') or ''}{f['value']:g}", "value": None}
            elif f["status"] == "unknown":
                row["fields"][name] = {"display": "not reported", "value": None}
            else:
                row["fields"][name] = {"display": "needs checking", "value": None}
        rows.append(row)
    return {"rows": rows, "points": points, "skipped": skipped}


def analyze_field(points, name, tcfg):
    n = len(points)
    min_points = tcfg["min_points"]
    result = {"name": name, "n_points": n, "direction": "not_enough_data",
              "reports_in_run": 0, "first": None, "last": None}
    if n < min_points:
        return result

    values = [v for _, v in points]
    steps = [(b > a) - (b < a) for a, b in zip(values, values[1:])]   # +1 up, 0 flat, -1 down
    last = steps[-1]
    k = 0
    for s in reversed(steps):
        if s == last:
            k += 1
        else:
            break
    run = k + 1
    start = n - run
    total = round(values[-1] - values[start], 6)
    min_total = tcfg["min_total_change"][name]

    if last != 0 and run >= min_points and abs(total) >= min_total:
        direction = "rising" if last > 0 else "falling"
    else:
        window = values[-min_points:]
        if round(max(window) - min(window), 6) <= min_total:
            direction, run, start = "stable", min_points, n - min_points
        else:
            direction = "mixed"

    result.update(direction=direction, reports_in_run=run,
                  first=points[start] if direction != "mixed" else None,
                  last=points[-1] if direction != "mixed" else None)
    return result


def _describe(a, label, unit, tcfg):
    m = tcfg["messages"]
    d = a["direction"]
    if d == "not_enough_data":
        return m[d].format(label=label, n=a["n_points"], min_points=tcfg["min_points"])
    if d == "mixed":
        return m[d].format(label=label)
    (d1, v1), (d2, v2) = a["first"], a["last"]
    return m[d].format(label=label, n=a["reports_in_run"], first=f"{v1:g}", last=f"{v2:g}",
                       unit=unit, d1=d1.isoformat(), d2=d2.isoformat())


def trend_statements(series, tcfg):
    out = []
    for name, label in FIELDS:
        a = analyze_field(series["points"][name], name, tcfg)
        out.append({"name": name, "direction": a["direction"],
                    "text": _describe(a, label, UNITS[name], tcfg)})
    return out


def doctor_note(series, tcfg, cfg):
    note = tcfg["note"]
    lines = [note["title"], "", note["intro"], ""]

    if series["rows"]:
        lines.append("My results, oldest to newest:")
        header = ["Date"] + [f"{label} ({UNITS[name]})" for name, label in FIELDS]
        rows = [[r["date"].isoformat()] + [r["fields"][n]["display"] for n, _ in FIELDS]
                for r in series["rows"]]
        widths = [max(len(str(x)) for x in col) for col in zip(header, *rows)]

        def fmt(cells):
            return "  ".join(str(c).ljust(w) for c, w in zip(cells, widths)).rstrip()

        lines.append(fmt(header))
        lines += [fmt(r) for r in rows]
    else:
        lines.append("There are no dated results yet.")
    if series["skipped"]:
        lines.append(f"({series['skipped']} report(s) without a collection date were left out.)")

    lines += ["", "What the app noticed:"]
    for s in trend_statements(series, tcfg):
        lines.append("- " + s["text"])
    pts = series["points"]["potassium"]
    if pts:
        d, v = pts[-1]
        tier = potassium_tier(v, cfg)
        lines.append(f"- Latest potassium ({v:g} mmol/L on {d.isoformat()}) is {tcfg['tier_phrases'][tier]}.")

    lines += ["", tcfg["after_trends"], "", "Questions I would like to ask:"]
    for i, q in enumerate(note["questions"], 1):
        lines.append(f"{i}. {q}")
    lines += ["", note["footer"]]
    return "\n".join(lines)