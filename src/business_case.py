"""Business case: builds model/AP_Automation_Business_Case.xlsx (live formulas) and computes the same
figures in Python so tests/test_business_case.py can verify the recalculated workbook."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.series import SeriesLabel
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.workbook.defined_name import DefinedName

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "model" / "AP_Automation_Business_Case.xlsx"

COSTS = {  # one-time (year 0) and recurring
    "Implementation and integration (one-time)": 65_000,
    "Internal project team time (one-time)": 30_000,
    "Training and change management (one-time)": 12_000,
    "Vendor e-invoicing onboarding (one-time)": 10_000,
}
SUBSCRIPTION = 48_000          # AP automation software, per year
RAMP = [0.5, 0.9, 1.0]         # benefit realization, years 1-3
DISCOUNT_RATE = 0.08
FTE_NOT_BACKFILLED = 1.0       # hard saving: one open clerk role not refilled; rest redeployed
HOURS_PER_FTE = 1800
COST_PER_HOUR = 38.0
COST_OF_CAPITAL = 0.08         # value of cash released by paying non-discount invoices closer to terms

BLUE, BOLD = Font(color="0000CC"), Font(bold=True)
HDR = PatternFill("solid", fgColor="1F3864")
M = '#,##0;(#,##0);"–"'
P = "0.0%"


def kpis() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "kpis.csv", index_col=0)


def kpis_rounded() -> pd.DataFrame:
    """KPIs rounded to cents / hundredths, exactly as they are entered on the Inputs sheet."""
    return kpis().astype(float).round(2)


def compute() -> dict:
    k = kpis_rounded()
    discounts = k.loc["Early-payment discounts lost ($)", "as_is"] - k.loc["Early-payment discounts lost ($)", "to_be"]
    late = k.loc["Late fees paid ($)", "as_is"] - k.loc["Late fees paid ($)", "to_be"]
    labor = FTE_NOT_BACKFILLED * HOURS_PER_FTE * COST_PER_HOUR
    annual = discounts + late + labor
    one_time = sum(COSTS.values())
    flows = [-one_time] + [annual * r - SUBSCRIPTION for r in RAMP]
    npv = sum(f / (1 + DISCOUNT_RATE) ** i for i, f in enumerate(flows))
    cum, payback = -one_time, None
    for i, f in enumerate(flows[1:], start=1):
        if cum + f >= 0 and payback is None:
            payback = (i - 1) * 12 + (-cum / f) * 12
        cum += f
    days = (k.loc["Average days from invoice date to payment, non-discount invoices", "to_be"]
            - k.loc["Average days from invoice date to payment, non-discount invoices", "as_is"])
    cash = k.loc["Non-discount spend ($)", "as_is"] * days / 365
    hours_freed = k.loc["AP processing hours per year", "as_is"] - k.loc["AP processing hours per year", "to_be"]
    return dict(discounts=discounts, late=late, labor=labor, annual=annual, one_time=one_time, flows=flows,
                npv=npv, payback_months=payback, roi_3yr=sum(flows) / (one_time + 3 * SUBSCRIPTION),
                cash_released=cash, cash_value=cash * COST_OF_CAPITAL,
                redeployed_fte=hours_freed / HOURS_PER_FTE - FTE_NOT_BACKFILLED)


def build() -> Path:
    k = kpis_rounded()
    wb = Workbook()
    ws = wb.active
    ws.title = "Inputs"
    ws["A1"] = "AP invoice automation: business case inputs"
    ws["A1"].font = Font(bold=True, size=14, color="1F3864")
    ws["A2"] = "Illustrative company (Harbor Point Distribution). KPIs come from the process simulation (src/simulate.py)."
    rows = [
        ("DiscLostAsIs", "Early-payment discounts lost per year, current ($)", k.loc["Early-payment discounts lost ($)", "as_is"], M),
        ("DiscLostToBe", "Early-payment discounts lost per year, proposed ($)", k.loc["Early-payment discounts lost ($)", "to_be"], M),
        ("LateAsIs", "Late fees per year, current ($)", k.loc["Late fees paid ($)", "as_is"], M),
        ("LateToBe", "Late fees per year, proposed ($)", k.loc["Late fees paid ($)", "to_be"], M),
        ("HoursAsIs", "AP processing hours per year, current", k.loc["AP processing hours per year", "as_is"], "#,##0"),
        ("HoursToBe", "AP processing hours per year, proposed", k.loc["AP processing hours per year", "to_be"], "#,##0"),
        ("DaysAsIs", "Days to pay non-discount invoices, current", k.loc["Average days from invoice date to payment, non-discount invoices", "as_is"], "0.0"),
        ("DaysToBe", "Days to pay non-discount invoices, proposed", k.loc["Average days from invoice date to payment, non-discount invoices", "to_be"], "0.0"),
        ("Spend", "Non-discount invoice spend per year ($)", k.loc["Non-discount spend ($)", "as_is"], M),
        ("FTEHard", "FTEs not backfilled (hard saving)", FTE_NOT_BACKFILLED, "0.0"),
        ("HoursFTE", "Hours per FTE per year", HOURS_PER_FTE, "#,##0"),
        ("CostHour", "Loaded AP clerk cost per hour ($)", COST_PER_HOUR, "0.00"),
        ("Subscription", "Software subscription per year ($)", SUBSCRIPTION, M),
        ("Rate", "Discount rate for NPV", DISCOUNT_RATE, P),
        ("CoC", "Cost of capital for cash released", COST_OF_CAPITAL, P),
    ]
    for i, (nm, label, val, fmt) in enumerate(rows, start=4):
        ws.cell(i, 1, label)
        c = ws.cell(i, 2, round(float(val), 2))
        c.font, c.number_format = BLUE, fmt
        wb.defined_names[nm] = DefinedName(nm, attr_text=f"Inputs!$B${i}")
    r0 = 4 + len(rows) + 1
    ws.cell(r0, 1, "One-time costs").font = BOLD
    for j, (label, val) in enumerate(COSTS.items(), start=1):
        ws.cell(r0 + j, 1, label)
        c = ws.cell(r0 + j, 2, val)
        c.font, c.number_format = BLUE, M
    ws.cell(r0 + len(COSTS) + 1, 1, "Total one-time costs").font = BOLD
    c = ws.cell(r0 + len(COSTS) + 1, 2, f"=SUM(B{r0 + 1}:B{r0 + len(COSTS)})")
    c.font, c.number_format = BOLD, M
    wb.defined_names["OneTime"] = DefinedName("OneTime", attr_text=f"Inputs!$B${r0 + len(COSTS) + 1}")
    rr = r0 + len(COSTS) + 3
    ws.cell(rr, 1, "Benefit realization by year").font = BOLD
    for j, v in enumerate(RAMP, start=1):
        ws.cell(rr + j, 1, f"Year {j}")
        c = ws.cell(rr + j, 2, v)
        c.font, c.number_format = BLUE, P
    ramp_cells = [f"Inputs!$B${rr + j}" for j in range(1, 4)]
    ws.column_dimensions["A"].width = 58
    ws.column_dimensions["B"].width = 16

    bc = wb.create_sheet("Business_Case")
    bc["A1"] = "Three-year business case ($)"
    bc["A1"].font = Font(bold=True, size=14, color="1F3864")
    hdr = ["", "Year 0", "Year 1", "Year 2", "Year 3", "Total"]
    for j, h in enumerate(hdr, start=1):
        c = bc.cell(3, j, h)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HDR
    lines = [
        ("Discounts captured", None, lambda y: f"=(DiscLostAsIs-DiscLostToBe)*{ramp_cells[y - 1]}"),
        ("Late fees avoided", None, lambda y: f"=(LateAsIs-LateToBe)*{ramp_cells[y - 1]}"),
        ("Labor: role not backfilled", None, lambda y: f"=FTEHard*HoursFTE*CostHour*{ramp_cells[y - 1]}"),
        ("Total benefits", None, lambda y: f"=SUM({col(y)}4:{col(y)}6)"),
        ("One-time costs", "=-OneTime", None),
        ("Software subscription", None, lambda y: "=-Subscription"),
        ("Net cash flow", "=B8", lambda y: f"={col(y)}7+{col(y)}9"),
        ("Cumulative cash flow", "=B10", lambda y: f"={col(y - 1)}11+{col(y)}10"),
    ]
    for i, (label, y0, fn) in enumerate(lines, start=4):
        bc.cell(i, 1, label).font = BOLD if label in ("Total benefits", "Net cash flow") else Font()
        if y0:
            bc.cell(i, 2, y0).number_format = M
        if fn:
            for y in (1, 2, 3):
                bc.cell(i, 2 + y, fn(y)).number_format = M
        if label != "Cumulative cash flow":
            bc.cell(i, 6, f"=SUM(B{i}:E{i})").number_format = M
    summary = [
        ("NPV at discount rate", "=B10+NPV(Rate,C10:E10)", M),
        ("Payback (months)", '=IF(C11>=0,-B11/C10*12,IF(D11>=0,12-C11/D10*12,IF(E11>=0,24-D11/E10*12,"> 36")))', "0.0"),
        ("Three-year ROI (net cash flow / total cost)", "=F10/(OneTime+3*Subscription)", P),
        ("One-time cash released by paying to terms", "=Spend*(DaysToBe-DaysAsIs)/365", M),
        ("Annual value of cash released (not in NPV)", "=B16*CoC", M),
        ("Capacity redeployed to vendor management and analysis (FTE)", "=(HoursAsIs-HoursToBe)/HoursFTE-FTEHard", "0.0"),
    ]
    for i, (label, f, fmt) in enumerate(summary, start=13):
        bc.cell(i, 1, label).font = BOLD
        c = bc.cell(i, 2, f)
        c.number_format, c.font = fmt, BOLD
    bc.column_dimensions["A"].width = 58
    for j in "BCDEF":
        bc.column_dimensions[j].width = 13

    dash = wb.create_sheet("KPI_Dashboard")
    dash["A1"] = "Current vs. proposed process (12 months, 18,000 invoices)"
    dash["A1"].font = Font(bold=True, size=14, color="1F3864")
    for j, h in enumerate(["KPI", "Current", "Proposed", "Change"], start=1):
        c = dash.cell(3, j, h)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HDR
    show = [("Average processing time, receipt to approved (days)", "0.0"), ("90th percentile processing time (days)", "0"),
            ("Touchless (straight-through) rate", P), ("Exception rate (PO invoices)", P),
            ("Discount capture rate (eligible invoices)", P), ("Early-payment discounts lost ($)", M),
            ("AP processing hours per year", "#,##0"), ("FTE equivalent", "0.0"), ("Cost per invoice ($)", "0.00")]
    for i, (kpi, fmt) in enumerate(show, start=4):
        dash.cell(i, 1, kpi)
        for j, s in ((2, "as_is"), (3, "to_be")):
            c = dash.cell(i, j, round(float(k.loc[kpi, s]), 4))
            c.number_format, c.font = fmt, BLUE
        dash.cell(i, 4, f"=C{i}-B{i}").number_format = fmt
        dash.cell(i, 1).alignment = Alignment(wrap_text=True)
    dash.column_dimensions["A"].width = 52
    for j in "BCD":
        dash.column_dimensions[j].width = 14
    for rows_, title, anchor in [((4, 5), "Processing time (days)", "F3"), ((9, 9), "Discounts lost ($)", "F20")]:
        ch = BarChart()
        ch.type, ch.title, ch.height, ch.width = "col", title, 7, 14
        data = Reference(dash, min_col=2, max_col=3, min_row=rows_[0], max_row=rows_[1])
        ch.add_data(data, titles_from_data=False)
        ch.set_categories(Reference(dash, min_col=1, min_row=rows_[0], max_row=rows_[1]))
        for ser, name in zip(ch.series, ("Current", "Proposed")):
            ser.tx = SeriesLabel(v=name)
        dash.add_chart(ch, anchor)
    wb.calculation.fullCalcOnLoad = True
    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    return OUT


def col(y: int) -> str:
    return "BCDE"[y]


if __name__ == "__main__":
    print(build())
    r = compute()
    print({k: (round(v, 1) if isinstance(v, float) else v) for k, v in r.items() if k != "flows"}, [round(f) for f in r["flows"]])
