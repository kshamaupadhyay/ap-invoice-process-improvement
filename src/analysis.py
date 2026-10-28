"""Process analysis: KPIs, time in each step (from the event logs), and exception root causes."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LOADED_COST_PER_HOUR = 38.0     # AP clerk, salary + benefits
HOURS_PER_FTE = 1800


def kpis(out: pd.DataFrame, inv: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for s, d in out.groupby("scenario"):
        d = d.merge(inv[["invoice_id", "amount", "discount_terms"]], on="invoice_id")
        elig = d[d.discount_terms]
        hours = d.touch_minutes.sum() / 60
        rows[s] = {
            "Invoices per year": len(d),
            "Average processing time, receipt to approved (days)": d.processing_days.mean(),
            "90th percentile processing time (days)": d.processing_days.quantile(0.9),
            "Average days from invoice date to payment, non-discount invoices": d.loc[~d.discount_terms, "days_to_pay"].mean(),
            "Touchless (straight-through) rate": d.touchless.mean(),
            "Exception rate (PO invoices)": d[d.match_result != "non_po"].match_result.str.endswith("exception").mean(),
            "Paid late (after 30 days)": d.late.mean(),
            "Discount capture rate (eligible invoices)": elig.discount_captured.mean(),
            "Early-payment discounts lost ($)": elig.loc[elig.discount_lost, "discount_amount"].sum(),
            "Late fees paid ($)": d.late_fee.sum(),
            "Non-discount spend ($)": d.loc[~d.discount_terms, "amount"].sum(),
            "AP processing hours per year": hours,
            "FTE equivalent": hours / HOURS_PER_FTE,
            "Processing labor cost ($)": hours * LOADED_COST_PER_HOUR,
            "Cost per invoice ($)": hours * LOADED_COST_PER_HOUR / len(d),
        }
    return pd.DataFrame(rows)


def step_times(scenario: str) -> pd.DataFrame:
    """Average waiting time before each activity and share of invoices that pass through it."""
    ev = pd.read_csv(ROOT / "data" / f"event_log_{scenario}.csv", parse_dates=["timestamp"])
    ev = ev.sort_values(["invoice_id", "timestamp"], kind="stable")
    ev["wait_days"] = ev.groupby("invoice_id")["timestamp"].diff().dt.total_seconds() / 86400
    n = ev.invoice_id.nunique()
    g = ev[ev.activity != "Received"].groupby("activity", sort=False)
    t = pd.DataFrame({"share_of_invoices": g.invoice_id.nunique() / n, "avg_wait_days": g.wait_days.mean(),
                      "total_wait_days": g.wait_days.sum(), "touch_hours": g.touch_minutes.sum() / 60})
    t["share_of_total_wait"] = t.total_wait_days / t.total_wait_days.sum()
    return t.sort_values("total_wait_days", ascending=False)


def exceptions(out: pd.DataFrame, inv: pd.DataFrame) -> pd.DataFrame:
    a = out[out.scenario == "as_is"].merge(inv, on="invoice_id")
    ex = a[a.match_result.str.endswith("exception")].copy()
    tol = (ex.price_variance.abs() <= ex.amount.mul(0.02).clip(upper=50))
    ex["root_cause"] = ex.match_result.map({"price_exception": "Price variance above tolerance",
                                             "qty_exception": "Quantity mismatch vs. receipt",
                                             "receipt_exception": "Goods receipt not posted"})
    ex.loc[(ex.match_result == "price_exception") & tol, "root_cause"] = "Price variance within $50 / 2% (rounding, freight)"
    r = ex.groupby("root_cause").agg(invoices=("invoice_id", "count"), avg_cycle_days=("cycle_days", "mean"))
    r["share"] = r.invoices / r.invoices.sum()
    return r.sort_values("invoices", ascending=False)


def main() -> None:
    inv = pd.read_csv(ROOT / "data" / "invoices.csv")
    out = pd.read_csv(ROOT / "data" / "invoice_outcomes.csv")
    k = kpis(out, inv)
    k["change"] = k.to_be - k.as_is
    k.to_csv(ROOT / "data" / "kpis.csv")
    pd.set_option("display.width", 200, "display.float_format", "{:,.3f}".format)
    print(k)
    for s in ("as_is", "to_be"):
        st = step_times(s)
        st.to_csv(ROOT / "data" / f"step_times_{s}.csv")
        print(f"\n{s}\n", st)
    e = exceptions(out, inv)
    e.to_csv(ROOT / "data" / "exception_root_causes.csv")
    print("\n", e)


if __name__ == "__main__":
    main()
