"""User acceptance test cases for the future-state invoice rules.

Each test is one UAT case from docs/uat_plan.md (UAT-xx), traced to a functional requirement (FR-x).
Written as Given / When / Then so business users can read and sign off on them.
"""
import datetime as dt

import pytest

from rules import Invoice, approver, match_result, next_payment_run, payment_date

MON = dt.date(2026, 11, 2)          # a Monday


def inv(**kw):
    base = dict(invoice_id="T1", amount=4_000.0, has_po=True)
    return Invoice(**{**base, **kw})


@pytest.mark.parametrize("case,invoice,expected", [
    # UAT-01 (FR-3): exact match is approved for payment without a person touching it
    ("UAT-01", inv(), "auto_matched"),
    # UAT-02 (FR-3): $40 variance on a $4,000 invoice (1%, under $50) auto-matches
    ("UAT-02", inv(price_variance=40.0), "auto_matched"),
    # UAT-03 (FR-3): $60 variance is above the $50 cap even though it is only 1.5%
    ("UAT-03", inv(price_variance=60.0), "price_exception"),
    # UAT-04 (FR-3): on a $1,000 invoice the 2% limit ($20) applies before the $50 cap
    ("UAT-04", inv(amount=1_000.0, price_variance=25.0), "price_exception"),
    # UAT-05 (FR-3): credits (negative variance) use the same tolerance
    ("UAT-05", inv(price_variance=-45.0), "auto_matched"),
    # UAT-06 (FR-4): quantity mismatch routes to the buyer even with no price variance
    ("UAT-06", inv(qty_mismatch=True), "qty_exception"),
    # UAT-07 (FR-4): missing goods receipt takes priority over other exceptions
    ("UAT-07", inv(receipt_missing=True, qty_mismatch=True, price_variance=500.0), "receipt_exception"),
    # UAT-08 (FR-6): invoice without a PO goes to cost-center coding
    ("UAT-08", inv(has_po=False), "non_po"),
])
def test_three_way_match_rules(case, invoice, expected):
    assert match_result(invoice) == expected, case


@pytest.mark.parametrize("case,invoice,expected", [
    # UAT-09 (FR-5): matched PO invoice up to $10,000 needs no further approval
    ("UAT-09", inv(amount=10_000.0), None),
    # UAT-10 (FR-5): matched PO invoice above $10,000 goes to the AP manager
    ("UAT-10", inv(amount=10_000.01), "ap_manager"),
    # UAT-11 (FR-6): non-PO invoice of any amount goes to the department head
    ("UAT-11", inv(has_po=False, amount=150.0), "department_head"),
    # UAT-12 (FR-4): exceptions go to the buyer first, whatever the amount
    ("UAT-12", inv(amount=25_000.0, qty_mismatch=True), "buyer"),
])
def test_approval_routing(case, invoice, expected):
    assert approver(invoice) == expected, case


def test_uat_13_payment_runs_tuesday_and_thursday():
    """FR-7: invoices ready on Monday are paid Tuesday; ready Friday are paid the next Tuesday."""
    assert next_payment_run(MON) == MON + dt.timedelta(days=1)
    assert next_payment_run(MON + dt.timedelta(days=2)) == MON + dt.timedelta(days=3)
    assert next_payment_run(MON + dt.timedelta(days=4)) == MON + dt.timedelta(days=8)


def test_uat_14_discount_invoice_paid_within_10_days():
    """FR-8: a 2/10 net 30 invoice approved on day 3 is paid within the 10-day discount window."""
    invoice_date = MON
    paid = payment_date(inv(discount_terms=True), invoice_date, invoice_date + dt.timedelta(days=3))
    assert (paid - invoice_date).days <= 10


def test_uat_15_non_discount_invoice_paid_close_to_terms_not_late():
    """FR-7: a net 30 invoice approved early is held and paid in the week before it is due."""
    for start in range(7):
        invoice_date = MON + dt.timedelta(days=start)
        paid = payment_date(inv(), invoice_date, invoice_date + dt.timedelta(days=2))
        assert 24 <= (paid - invoice_date).days <= 30


def test_uat_16_late_approval_is_paid_on_next_run():
    """FR-7: an invoice approved after its due date is paid on the next run, not held further."""
    invoice_date = MON
    ready = invoice_date + dt.timedelta(days=33)
    assert payment_date(inv(), invoice_date, ready) == next_payment_run(ready)
