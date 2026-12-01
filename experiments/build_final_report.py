"""Render authored academic report and figures from verified artifacts."""

import json
import re
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from macroswing.presentation.services import Repository

ROOT = Path(__file__).resolve().parents[1]
r = Repository(ROOT)
mr = r.summaries()["patterns"]
figs = ROOT / "reports/final/figures"
figs.mkdir(parents=True, exist_ok=True)
row = next(
    x
    for x in r.registry()
    if x["strategy_id"] == "ASELS_bollinger_reversal_5"
    and x["stage"] == "test"
    and x["cost_scenario"] == "baseline"
)
example = r.cached_backtest(row)
curve = example["curve"]
assert all(
    b["curve"].session.tolist() == curve.session.tolist() for b in example["benchmarks"].values()
)
assert mr["registry_combinations"] == 8208 and mr["frozen_selected"] == 0
plt.rcParams.update(
    {"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150}
)
fig, ax = plt.subplots(figsize=(8, 3))
ax.barh(
    list(mr["statuses"]), list(mr["statuses"].values()), color=["#8796ad", "#244b79", "#d29845"]
)
ax.set_xlabel("Ticker / rule / horizon combinations")
ax.set_title("MR03: zero statistically supported patterns")
fig.tight_layout()
fig.savefig(figs / "pattern_status.png")
plt.close(fig)
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.plot(pd.to_datetime(curve.session), curve.equity, label="Bollinger five-session strategy")
for name, b in example["benchmarks"].items():
    ax.plot(pd.to_datetime(b["curve"].session), b["curve"].equity, label=name)
ax.set_ylabel("Simulated equity (TRY)")
ax.legend(fontsize=8)
ax.grid(alpha=0.2)
fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(figs / "equity.png")
plt.close(fig)
fig, ax = plt.subplots(figsize=(8, 2.3))
ax.fill_between(pd.to_datetime(curve.session), curve.drawdown * 100, 0, alpha=0.3)
ax.set_ylabel("Drawdown (%)")
ax.set_title("ASELS Bollinger: limited exposure")
fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(figs / "drawdown.png")
plt.close(fig)
fig, ax = plt.subplots(figsize=(8, 3))
ax.axis("off")
for x, y, title in [
    (0.02, 0.56, "Pinned data\n& provenance"),
    (0.35, 0.56, "Deterministic Python\n17 MCP tools"),
    (0.68, 0.56, "17-state harness\n6 model roles"),
    (0.02, 0.07, "Streamlit / Plotly\nresearch views"),
    (0.35, 0.07, "Committed evidence\n& risk gates"),
    (0.68, 0.07, "SQLite memory\nreview / replay"),
]:
    ax.text(
        x + 0.14,
        y + 0.13,
        title,
        ha="center",
        va="center",
        bbox=dict(boxstyle="round,pad=.7", fc="#edf2f8", ec="#244b79"),
        transform=ax.transAxes,
        fontsize=9,
    )
for start, end in [
    ((0.28, 0.69), (0.35, 0.69)),
    ((0.61, 0.69), (0.68, 0.69)),
    ((0.82, 0.54), (0.82, 0.36)),
    ((0.68, 0.2), (0.61, 0.2)),
    ((0.35, 0.2), (0.28, 0.2)),
]:
    ax.annotate("", xy=end, xytext=start, xycoords="axes fraction", arrowprops={"arrowstyle": "->"})
fig.tight_layout()
fig.savefig(figs / "architecture.png")
plt.close(fig)
report = (ROOT / "Final_Technical_Report.md").read_text(encoding="utf-8")
patterns = r.pattern_rows("ASELS", "All", 60)[:5]
pat = "The following ASELS 60-session rows retain registry order, not a best-return selection. Values are from the test partition.\n\n| Pattern | Test n | Mean | Median | Hit rate | Status |\n|---|---:|---:|---:|---:|---|\n"
for p in patterns:
    s = p["test"]

    def pct(value):
        return "Unavailable" if value is None else f"{100 * value:.2f}%"

    pat += f"| {p['pattern_id']} | {s['eligible_events']} | {pct(s['returns']['mean'])} | {pct(s['returns']['median'])} | {pct(s['hit_rate'])} | {p['validation_status']} |\n"
table = f"Observed common session range: {str(curve.session.iloc[0])[:10]}–{str(curve.session.iloc[-1])[:10]}.\n\n| Metric | Verified value |\n|---|---:|\n"
for label, key in [
    ("Strategy return", "cumulative_return"),
    ("XU100 return", "XU100_return"),
    ("Buy-and-Hold return", "buy_and_hold_return"),
    ("Difference vs XU100 (pp)", "relative_XU100"),
    ("Win rate", "win_rate"),
    ("Maximum drawdown", "maximum_drawdown"),
    ("Mean exposure", "mean_exposure"),
]:
    table += f"| {label} | {100 * row[key]:.4f}{' pp' if key == 'relative_XU100' else '%'} |\n"
table += f"| Sharpe | {row['sharpe']:.4f} |\n| Completed trades | {row['trades']} |\n"
experiments = r.json("reports/agent06/experiment_metrics_corrected.json")["rows"]
exp = "| Profile | Question | Tool calls | Seconds | Unverified claim rate | Accepted |\n|---|---:|---:|---:|---:|---|\n"
questions = list(dict.fromkeys(x["question"] for x in experiments))
for x in experiments:
    exp += f"| {x['version']} | {questions.index(x['question']) + 1} | {x['tool_calls']} | {x['latency_seconds']:.2f} | {x['unverified_claim_rate']} | {x['output_accepted']} |\n"
for marker, value in [("PATTERN_TABLE", pat), ("EXAMPLE_TABLE", table), ("EXPERIMENT_TABLE", exp)]:
    # Retain section markers so identity edits and rerenders use current artifacts.
    pattern = rf"<!-- {marker} -->.*?<!-- END_{marker} -->"
    block = f"<!-- {marker} -->\n{value}\n<!-- END_{marker} -->"
    report = (
        re.sub(pattern, lambda m: block, report, flags=re.S)
        if f"<!-- END_{marker} -->" in report
        else report.replace(f"<!-- {marker} -->", block)
    )
(ROOT / "Final_Technical_Report.md").write_text(report, encoding="utf-8")
for name, file in [("Body", "arial.ttf"), ("BodyBold", "arialbd.ttf")]:
    font_path = Path("C:/Windows/Fonts") / file
    if not font_path.exists():
        from matplotlib.font_manager import FontProperties, findfont

        font_path = Path(
            findfont(
                FontProperties(
                    family="DejaVu Sans", weight="bold" if name == "BodyBold" else "normal"
                )
            )
        )
    pdfmetrics.registerFont(TTFont(name, str(font_path)))
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="Text", fontName="Body", fontSize=10, leading=14, spaceAfter=9))
styles.add(ParagraphStyle(name="Cell", fontName="Body", fontSize=8, leading=10))
styles.add(
    ParagraphStyle(
        name="Cover",
        fontName="BodyBold",
        fontSize=26,
        leading=32,
        spaceAfter=28,
        textColor=colors.HexColor("#183856"),
    )
)
for name in ["Heading1", "Heading2"]:
    styles[name].fontName = "BodyBold"
    styles[name].textColor = colors.HexColor("#183856")
flow = []
lines = report.splitlines()
i = 0
while i < len(lines):
    line = lines[i].strip()
    i += 1
    if not line or line.startswith("<!--"):
        continue
    if line.startswith("# "):
        flow.extend([Spacer(1, 80), Paragraph(escape(line[2:]), styles["Cover"])])
    elif line.startswith("## "):
        flow.extend([PageBreak(), Paragraph(escape(line[3:]), styles["Heading1"])])
    elif line.startswith("### "):
        flow.append(Paragraph(escape(line[4:]), styles["Heading2"]))
    elif line.startswith("!["):
        path = re.search(r"\]\((.*?)\)", line).group(1)
        with PILImage.open(ROOT / path) as bitmap:
            width, height = bitmap.size
        im = Image(str(ROOT / path), width=475, height=475 * height / width)
        flow.extend([im, Spacer(1, 10)])
    elif line.startswith("|"):
        rows = [line]
        while i < len(lines) and lines[i].startswith("|"):
            rows.append(lines[i])
            i += 1
        rows = [x for x in rows if not re.match(r"^\|[\s:|\-]+$", x)]
        cells = [
            [
                Paragraph(escape(v.strip()).replace("_", "_\u200b"), styles["Cell"])
                for v in x.strip("|").split("|")
            ]
            for x in rows
        ]
        n = len(cells[0])
        widths = [150] + [(475 - 150) / (n - 1)] * (n - 1)
        tab = Table(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
        tab.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e7edf5")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#f7f9fc")],
                    ),
                ]
            )
        )
        flow.extend([tab, Spacer(1, 10)])
    else:
        flow.append(Paragraph(escape(line), styles["Text"]))


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Body", 8)
    canvas.drawString(50, 30, "BIST Intelligence | CSE-481 | Educational retrospective research")
    canvas.drawRightString(A4[0] - 50, 30, str(doc.page))
    canvas.restoreState()


doc = SimpleDocTemplate(
    str(ROOT / "Final_Technical_Report.pdf"),
    pagesize=A4,
    rightMargin=50,
    leftMargin=50,
    topMargin=48,
    bottomMargin=52,
    title="BIST Intelligence: An Agentic Historical Pattern Discovery and Financial Research Harness",
    author="[Student details to be completed]",
)
doc.build(flow, onFirstPage=footer, onLaterPages=footer)
(ROOT / "reports/final/report_values.json").write_text(
    json.dumps(
        {
            "example": row,
            "common_curve_sessions": len(curve),
            "first_session": str(curve.session.iloc[0]),
            "last_session": str(curve.session.iloc[-1]),
            "pattern_statuses": mr["statuses"],
        },
        indent=2,
    ),
    encoding="utf-8",
)
print("Report and actual figures generated")
