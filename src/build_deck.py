"""Builds deck/AP_Process_Improvement_Recommendation.pptx for the management steering group."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

import business_case as bc

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deck" / "AP_Process_Improvement_Recommendation.pptx"
NAVY, GREY, RED, TEAL, LIGHT = (RGBColor(0x1F, 0x38, 0x64), RGBColor(0x59, 0x59, 0x59), RGBColor(0xC0, 0, 0),
                                RGBColor(0x2E, 0x75, 0xB6), RGBColor(0xD9, 0xE1, 0xF2))
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
page = [1]


def text(s, x, y, w, h, lines, size=16, color=GREY, bold=False):
    tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap = True
    for i, line in enumerate([lines] if isinstance(lines, str) else lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.size, p.font.color.rgb, p.font.bold, p.font.name = Pt(size), color, bold, "Calibri"
        p.space_after = Pt(7)


def slide(title, subtitle=None):
    page[0] += 1
    s = prs.slides.add_slide(BLANK)
    bar = s.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.12))
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    text(s, 0.5, 0.3, 12.3, 0.8, title, 28, NAVY, True)
    if subtitle:
        text(s, 0.5, 0.95, 12.3, 0.5, subtitle, 15)
    text(s, 0.5, 7.0, 10, 0.3, "Harbor Point Distribution (illustrative) | AP process improvement", 10)
    text(s, 12.2, 7.0, 0.7, 0.3, str(page[0]), 10)
    return s


def table(s, x, y, w, rows, widths, size=14):
    t = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(0.4 * len(rows))).table
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.text = str(v)
            p = c.text_frame.paragraphs[0]
            p.font.size, p.font.name, p.font.bold = Pt(size), "Calibri", i == 0
            p.font.color.rgb = WHITE if i == 0 else GREY
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
            c.fill.solid(); c.fill.fore_color.rgb = NAVY if i == 0 else (LIGHT if i % 2 == 0 else WHITE)
    for j, cw in enumerate(widths):
        t.columns[j].width = Inches(cw)


k = pd.read_csv(ROOT / "data" / "kpis.csv", index_col=0)
steps = pd.read_csv(ROOT / "data" / "step_times_as_is.csv", index_col=0)
exc = pd.read_csv(ROOT / "data" / "exception_root_causes.csv", index_col=0)
r = bc.compute()
v = lambda name, s: float(k.loc[name, s])
pt = "Average processing time, receipt to approved (days)"

# 1. Title
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
text(s, 0.8, 2.4, 11.5, 1.2, "Accounts Payable: invoice-to-payment process improvement", 36, WHITE, True)
text(s, 0.8, 4.0, 11.5, 0.6, "Findings and recommendation for the steering group", 22, WHITE)
text(s, 0.8, 5.9, 11.5, 0.8, ["Illustrative company; process data simulated for a portfolio case study.", "Prepared by Kshama Upadhyay"], 13, LIGHT)

# 2. Summary
s = slide("Summary: $%sK of lost discounts and %.1f FTE of manual work a year" % (f"{v('Early-payment discounts lost ($)', 'as_is') / 1000:,.0f}", v("FTE equivalent", "as_is")))
text(s, 0.6, 1.5, 12.2, 5.3, [
    f"Every one of 18,000 invoices a year is keyed and matched by hand; processing takes {v(pt, 'as_is'):.1f} days on average.",
    f"Only {v('Discount capture rate (eligible invoices)', 'as_is'):.0%} of early-payment discounts are captured, losing "
    f"${v('Early-payment discounts lost ($)', 'as_is'):,.0f} a year.",
    f"Most waiting time comes from three policies, not people: a weekly payment run, manager approval of every PO invoice, "
    f"and treating any price difference as an exception.",
    f"Recommendation: automate capture and matching, add a $50 / 2% tolerance, an approval matrix and twice-weekly payment runs.",
    f"Result on the same 12 months of invoices: processing {v(pt, 'to_be'):.1f} days, {v('Touchless (straight-through) rate', 'to_be'):.0%} touchless, "
    f"{v('Discount capture rate (eligible invoices)', 'to_be'):.0%} discount capture.",
    f"Business case: 3-year NPV ${r['npv']:,.0f}, payback {r['payback_months']:.0f} months, plus ${r['cash_released'] / 1e6:.1f}M of cash released.",
    "Decision requested: approve the project and the policy changes on slide 5.",
], 17)

# 3. Where the time goes
s = slide("Current state: invoices wait, mostly for policy reasons", "Share of all waiting time from receipt to payment, 12 months")
s.shapes.add_picture(str(ROOT / "maps" / "as_is.png"), Inches(0.4), Inches(1.45), width=Inches(12.5))
cd = CategoryChartData()
names = {"Paid": "Waiting for weekly payment run", "AP manager approval": "AP manager approval",
         "Data entry": "Data entry queue", "Resolve exception with buyer": "Exception resolution",
         "Department head approval": "Department head approval"}
top = steps.loc[list(names)]
cd.categories = [names[i] for i in top.index]
cd.add_series("Share of waiting time", [round(x, 3) for x in top.share_of_total_wait])
ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.5), Inches(4.0), Inches(7.5), Inches(2.9), cd).chart
ch.has_legend = False
ch.has_title = False
ch.font.size = Pt(12)
ch.plots[0].has_data_labels = True
ch.plots[0].data_labels.number_format, ch.plots[0].data_labels.number_format_is_linked = "0%", False
ch.series[0].format.fill.solid(); ch.series[0].format.fill.fore_color.rgb = NAVY
ch.category_axis.reverse_order = True
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
text(s, 8.3, 4.1, 4.6, 2.8, ["Waiting for the Thursday payment run is the biggest single delay (39%).",
                             "85% of invoices wait 2.5 days for a manager to re-approve a purchase that was already approved on the PO."], 15)

# 4. Root causes
s = slide("Root cause: 4 in 10 exceptions are differences under $50", "Exceptions on PO invoices by root cause, current process")
cd = CategoryChartData()
cd.categories = list(exc.index)
cd.add_series("Invoices", [int(x) for x in exc.invoices])
ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.5), Inches(1.5), Inches(7.6), Inches(4.6), cd).chart
ch.has_legend = False
ch.has_title = False
ch.font.size = Pt(13)
ch.plots[0].has_data_labels = True
ch.series[0].format.fill.solid(); ch.series[0].format.fill.fore_color.rgb = TEAL
ch.category_axis.reverse_order = True
ch.value_axis.has_major_gridlines = False
text(s, 8.4, 1.6, 4.5, 5.0, [f"{exc.invoices.sum():,} PO invoices ({v('Exception rate (PO invoices)', 'as_is'):.0%}) stopped for a manual check, "
                             f"each waiting about 5 days for a buyer.",
                             f"{exc.loc['Price variance within $50 / 2% (rounding, freight)', 'share']:.0%} were price differences of "
                             "under $50 or 2%, usually rounding or freight.",
                             "A tolerance removes these without weakening control: quantity and receipt checks stay in place."], 16)

# 5. Future state
s = slide("Recommendation: automate the routine, change three policies")
s.shapes.add_picture(str(ROOT / "maps" / "to_be.png"), Inches(0.4), Inches(1.2), width=Inches(12.5))
rows = [["Change", "Owner", "Requirement"],
        ["OCR / e-invoice capture replaces keying", "IT, AP", "FR-1, FR-2"],
        ["Auto-match within the lower of $50 or 2%", "Controller", "FR-3"],
        ["Exceptions to buyers in the workflow, 2-day SLA", "Purchasing", "FR-4"],
        ["Approval matrix: PO invoices over $10,000 only", "Controller", "FR-5, FR-6"],
        ["Tuesday / Thursday runs; discounts by day 10", "Treasury", "FR-7, FR-8"]]
table(s, 0.5, 3.8, 12.3, rows, [7.3, 2.5, 2.5], 14)

# 6. Impact and business case
s = slide("Impact: faster processing, discounts captured, payback in %d months" % round(r["payback_months"]))
rows = [["Measure", "Current", "Proposed"],
        ["Processing time, receipt to approved", f"{v(pt, 'as_is'):.1f} days", f"{v(pt, 'to_be'):.1f} days"],
        ["Touchless invoices", f"{v('Touchless (straight-through) rate', 'as_is'):.0%}", f"{v('Touchless (straight-through) rate', 'to_be'):.0%}"],
        ["Discount capture", f"{v('Discount capture rate (eligible invoices)', 'as_is'):.0%}", f"{v('Discount capture rate (eligible invoices)', 'to_be'):.0%}"],
        ["Discounts lost per year", f"${v('Early-payment discounts lost ($)', 'as_is'):,.0f}", f"${v('Early-payment discounts lost ($)', 'to_be'):,.0f}"],
        ["AP processing effort", f"{v('FTE equivalent', 'as_is'):.1f} FTE", f"{v('FTE equivalent', 'to_be'):.1f} FTE"],
        ["Cost per invoice", f"${v('Cost per invoice ($)', 'as_is'):.2f}", f"${v('Cost per invoice ($)', 'to_be'):.2f}"]]
table(s, 0.5, 1.5, 7.4, rows, [3.8, 1.8, 1.8], 15)
rows = [["Business case ($)", "Value"], ["One-time cost", f"{r['one_time']:,.0f}"], ["Software, per year", f"{bc.SUBSCRIPTION:,.0f}"],
        ["Annual benefit at full run rate", f"{r['annual']:,.0f}"], ["3-year NPV at 8%", f"{r['npv']:,.0f}"],
        ["Payback", f"{r['payback_months']:.1f} months"], ["One-time cash released", f"{r['cash_released']:,.0f}"]]
table(s, 8.3, 1.5, 4.6, rows, [2.9, 1.7], 15)
text(s, 0.5, 4.9, 12.3, 1.8, ["Benefits count only hard savings: discounts, late fees and one open role not refilled. "
                              f"The other {r['redeployed_fte']:.1f} FTE of capacity moves to vendor management and analysis.",
                              "Cash release comes from paying non-discount invoices near their due date instead of about 19 days early; it is not in the NPV."], 15)

# 7. Plan and decisions
s = slide("Plan: 16 weeks to full rollout, tested before go-live")
text(s, 0.6, 1.5, 6.0, 5.2, ["Rollout", "Weeks 1-6: configure capture, rules, approvals, ERP integration",
                             "Weeks 7-10: system test and UAT (16 scripted cases, 2-week parallel run)",
                             "Weeks 11-12: pilot with the 100 highest-volume vendors",
                             "Weeks 13-16: all vendors; move paper vendors to PDF or e-invoice",
                             "After go-live: weekly KPI dashboard against targets"], 16)
text(s, 7.0, 1.5, 5.9, 5.2, ["Decisions requested", f"Approve the project: ${r['one_time']:,.0f} one-time, ${bc.SUBSCRIPTION:,.0f} a year",
                             "Approve the $50 / 2% match tolerance (after external auditor review)",
                             "Approve the approval matrix: PO invoices over $10,000 only",
                             "Move to Tuesday and Thursday payment runs"], 16)
for box in s.shapes:
    if box.has_text_frame and box.text_frame.paragraphs[0].text in ("Rollout", "Decisions requested"):
        p = box.text_frame.paragraphs[0]
        p.font.bold, p.font.color.rgb, p.font.size = True, NAVY, Pt(19)

OUT.parent.mkdir(exist_ok=True)
prs.save(OUT)
print(OUT)
