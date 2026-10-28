"""Simulates 12 months of invoices through the current (as-is) and proposed (to-be) process.

Both scenarios use the same invoices and the same random draws (common random numbers), so
differences come only from the process change. Outputs data/invoices.csv and
data/event_log_as_is.csv / data/event_log_to_be.csv (one row per invoice per step).
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

import rules

ROOT = Path(__file__).resolve().parents[1]
SEED = 2026
N_VENDORS = 220
START, END = dt.date(2025, 10, 1), dt.date(2026, 9, 30)
INVOICES_PER_MONTH = 1500
SHAPE = 2.0                         # gamma shape for waiting times (right-skewed)

# Waiting time means (days) and touch times (minutes) by step
AS_IS = dict(entry_wait={"paper": 2.5, "email": 2.0, "edi": 0.0}, entry_touch={"paper": 10, "email": 8, "edi": 0},
             error_rate={"paper": 0.10, "email": 0.06, "edi": 0.01}, rework_wait=1.5, rework_touch=6,
             match_touch=6, exception_wait=5.0, exception_touch=15, coding_touch=10, dept_wait=4.0,
             approval_wait=2.5, approval_touch=2)
TO_BE = dict(entry_wait={"paper": 0.5, "email": 0.3, "edi": 0.0}, entry_touch={"paper": 1, "email": 1, "edi": 0},
             error_rate={"paper": 0.02, "email": 0.02, "edi": 0.01}, rework_wait=0.5, rework_touch=4,
             match_touch=0, exception_wait=2.0, exception_touch=10, coding_touch=8, dept_wait=1.5,
             approval_wait=0.8, approval_touch=2)


def build_invoices(rng: np.random.Generator) -> pd.DataFrame:
    months = pd.period_range(START, END, freq="M")
    n = INVOICES_PER_MONTH * len(months)
    vendor = rng.integers(0, N_VENDORS, n)
    vrng = np.random.default_rng(SEED + 1)
    v_channel = vrng.choice(["email", "paper", "edi"], N_VENDORS, p=[0.60, 0.25, 0.15])
    v_discount = vrng.random(N_VENDORS) < 0.30
    v_late_fee = vrng.random(N_VENDORS) < 0.40
    days = (END - START).days + 1
    inv_date = [START + dt.timedelta(days=int(d)) for d in rng.integers(0, days, n)]
    amount = np.round(np.exp(rng.normal(np.log(2400), 1.0, n)), 2)
    has_po = rng.random(n) < 0.85
    u = rng.random(n)
    has_var = has_po & (u < 0.14)
    small = rng.random(n) < 0.65                                   # within tolerance
    var = np.where(small, rng.uniform(0.01, 1, n) * np.minimum(50, 0.02 * amount),
                   np.minimum(50, 0.02 * amount) + rng.uniform(5, 400, n))
    price_variance = np.where(has_var, np.round(var * np.where(rng.random(n) < 0.8, 1, -1), 2), 0.0)
    qty = has_po & (rng.random(n) < 0.05)
    receipt = has_po & (rng.random(n) < 0.03)
    df = pd.DataFrame({
        "invoice_id": [f"INV-{i + 1:06d}" for i in range(n)], "vendor_id": [f"V{v:03d}" for v in vendor],
        "channel": v_channel[vendor], "invoice_date": inv_date, "amount": amount, "has_po": has_po,
        "price_variance": price_variance, "qty_mismatch": qty, "receipt_missing": receipt,
        "discount_terms": v_discount[vendor], "late_fee_vendor": v_late_fee[vendor],
    })
    # Random draws shared by both scenarios
    for k in ["entry", "rework", "exception", "dept", "approval"]:
        df[f"g_{k}"] = rng.standard_gamma(SHAPE, n) / SHAPE       # mean 1, scaled by each step's mean
    df["u_error"] = rng.random(n)
    df["mail_lag"] = np.where(df.channel == "paper", rng.integers(3, 7, n), np.where(df.channel == "email", rng.integers(0, 2, n), 0))
    return df


def weekly_thursday(d: dt.date) -> dt.date:
    while d.weekday() != 3:
        d += dt.timedelta(days=1)
    return d


def run(df: pd.DataFrame, scenario: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    p = AS_IS if scenario == "as_is" else TO_BE
    out, events = [], []
    for r in df.itertuples(index=False):
        inv = rules.Invoice(r.invoice_id, r.amount, r.has_po, r.price_variance, r.qty_mismatch,
                            r.receipt_missing, r.discount_terms)
        t = 0.0                                            # days since receipt
        touch = 0.0
        steps = []

        def step(name: str, wait: float, minutes: float) -> None:
            nonlocal t, touch
            t += wait
            touch += minutes
            steps.append((name, t, minutes))

        received = r.invoice_date + dt.timedelta(days=int(r.mail_lag))
        steps.append(("Received", 0.0, 0.0))
        step("Data entry" if scenario == "as_is" else "Capture (OCR / e-invoice)",
             p["entry_wait"][r.channel] * r.g_entry, p["entry_touch"][r.channel])
        if r.u_error < p["error_rate"][r.channel]:
            step("Correct entry error", p["rework_wait"] * r.g_rework, p["rework_touch"])

        if scenario == "as_is":
            # Manual match: any price difference at all is treated as an exception
            if not r.has_po:
                match = "non_po"
            elif r.receipt_missing:
                match = "receipt_exception"
            elif r.qty_mismatch:
                match = "qty_exception"
            elif r.price_variance != 0:
                match = "price_exception"
            else:
                match = "matched"
        else:
            match = rules.match_result(inv)

        if match == "non_po":
            step("Code to cost center", 0.0, p["coding_touch"])
            step("Department head approval", p["dept_wait"] * r.g_dept, 3)
        else:
            step("Three-way match", 0.0, p["match_touch"])
            if match.endswith("exception"):
                step("Resolve exception with buyer", p["exception_wait"] * r.g_exception, p["exception_touch"])
            needs_mgr = scenario == "as_is" or (r.amount > rules.PO_APPROVAL_THRESHOLD)
            if needs_mgr:
                step("AP manager approval", p["approval_wait"] * r.g_approval, p["approval_touch"])

        ready = received + dt.timedelta(days=int(np.ceil(t)))
        if scenario == "as_is":
            paid = weekly_thursday(ready)
        else:
            paid = rules.payment_date(inv, r.invoice_date, ready)
        days_to_pay = (paid - r.invoice_date).days
        steps.append(("Paid", float((paid - received).days), 0.0))
        discount = r.discount_terms and days_to_pay <= 10
        late = days_to_pay > 30
        out.append({
            "invoice_id": r.invoice_id, "scenario": scenario, "match_result": match,
            "touchless": touch <= 1.0 and not match.endswith("exception") and match != "non_po",
            "received": received, "ready": ready, "paid": paid, "processing_days": (ready - received).days,
            "cycle_days": (paid - received).days,
            "days_to_pay": days_to_pay, "touch_minutes": touch,
            "discount_captured": discount, "discount_lost": r.discount_terms and not discount,
            "discount_amount": round(0.02 * r.amount, 2) if r.discount_terms else 0.0,
            "late": late, "late_fee": round(0.01 * r.amount, 2) if (late and r.late_fee_vendor) else 0.0,
        })
        start = dt.datetime.combine(received, dt.time(9, 0))
        for name, at, minutes in steps:
            events.append((r.invoice_id, name, start + dt.timedelta(days=at), minutes))
    ev = pd.DataFrame(events, columns=["invoice_id", "activity", "timestamp", "touch_minutes"])
    return pd.DataFrame(out), ev


def main() -> None:
    rng = np.random.default_rng(SEED)
    inv = build_invoices(rng)
    (ROOT / "data").mkdir(exist_ok=True)
    keep = [c for c in inv.columns if not c.startswith(("g_", "u_")) and c != "mail_lag"]
    inv[keep].to_csv(ROOT / "data" / "invoices.csv", index=False)
    results = []
    for s in ("as_is", "to_be"):
        res, ev = run(inv, s)
        ev["timestamp"] = pd.to_datetime(ev["timestamp"]).dt.strftime("%Y-%m-%d %H:%M")
        ev.to_csv(ROOT / "data" / f"event_log_{s}.csv", index=False)
        results.append(res)
    pd.concat(results).to_csv(ROOT / "data" / "invoice_outcomes.csv", index=False)
    print(f"{len(inv):,} invoices simulated for both scenarios")


if __name__ == "__main__":
    main()
