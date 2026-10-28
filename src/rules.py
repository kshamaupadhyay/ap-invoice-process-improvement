"""Future-state (to-be) business rules for invoice processing.

Each rule traces to a functional requirement in docs/business_requirements.md, and the UAT
test cases in tests/test_uat.py exercise them.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

# FR-3: price variance tolerance for automatic three-way match
PRICE_TOLERANCE_PCT = 0.02
PRICE_TOLERANCE_AMT = 50.0
# FR-5: approval matrix
PO_APPROVAL_THRESHOLD = 10_000.0
# FR-7: payment runs on Tuesdays and Thursdays (weekday numbers)
PAYMENT_RUN_DAYS = (1, 3)
# FR-8: pay early-payment-discount invoices by this day after the invoice date
DISCOUNT_TARGET_DAY = 8


@dataclass(frozen=True)
class Invoice:
    invoice_id: str
    amount: float
    has_po: bool
    price_variance: float = 0.0       # invoice price minus PO price, total $
    qty_mismatch: bool = False
    receipt_missing: bool = False
    discount_terms: bool = False      # vendor offers 2/10 net 30


def match_result(inv: Invoice) -> str:
    """FR-3 / FR-4: 'auto_matched', 'price_exception', 'qty_exception', 'receipt_exception',
    or 'non_po' (goes to cost-center coding and department-head approval)."""
    if not inv.has_po:
        return "non_po"
    if inv.receipt_missing:
        return "receipt_exception"
    if inv.qty_mismatch:
        return "qty_exception"
    tolerance = min(PRICE_TOLERANCE_AMT, PRICE_TOLERANCE_PCT * inv.amount)
    if abs(inv.price_variance) > tolerance:
        return "price_exception"
    return "auto_matched"


def approver(inv: Invoice, match: str | None = None) -> str | None:
    """FR-5: who must approve before payment; None = no further approval (PO already approved)."""
    match = match or match_result(inv)
    if match == "non_po":
        return "department_head"
    if match != "auto_matched":
        return "buyer"                 # exception owner resolves, then it re-matches
    if inv.amount > PO_APPROVAL_THRESHOLD:
        return "ap_manager"
    return None


def next_payment_run(ready: dt.date) -> dt.date:
    """FR-7: first Tuesday or Thursday on or after the day the invoice is ready to pay."""
    d = ready
    while d.weekday() not in PAYMENT_RUN_DAYS:
        d += dt.timedelta(days=1)
    return d


def payment_date(inv: Invoice, invoice_date: dt.date, ready: dt.date) -> dt.date:
    """FR-7 / FR-8: discount invoices ready by day 8 are paid on the latest run that still
    captures the discount (day 10); others are paid on the run nearest their due date (day 30)."""
    if inv.discount_terms and (ready - invoice_date).days <= DISCOUNT_TARGET_DAY:
        return next_payment_run(ready)
    due = invoice_date + dt.timedelta(days=30)
    run = next_payment_run(max(ready, due - dt.timedelta(days=6)))
    return run
