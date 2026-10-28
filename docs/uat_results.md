# UAT results

Run 2026-10-28 · 16 of 16 cases passed. Test cases are in `tests/test_uat.py`; the plan is in `uat_plan.md`.

| Case | Requirement | Scenario | Expected result | Result |
|---|---|---|---|---|
| UAT-01 | FR-3 | PO invoice matches PO and receipt exactly | Auto-matched, no manual touch | Pass |
| UAT-02 | FR-3 | $4,000 invoice, +$40 price variance (1%) | Auto-matched | Pass |
| UAT-03 | FR-3 | $4,000 invoice, +$60 price variance (1.5%) | Price exception (over $50 cap) | Pass |
| UAT-04 | FR-3 | $1,000 invoice, +$25 variance | Price exception (over 2% = $20) | Pass |
| UAT-05 | FR-3 | $4,000 invoice, -$45 variance (credit) | Auto-matched | Pass |
| UAT-06 | FR-4 | Quantity billed differs from goods receipt | Quantity exception to buyer | Pass |
| UAT-07 | FR-4 | Receipt missing plus quantity and price issues | Receipt exception (takes priority) | Pass |
| UAT-08 | FR-6 | Invoice with no purchase order | Routed to cost-center coding | Pass |
| UAT-09 | FR-5 | Matched PO invoice of exactly $10,000 | No further approval | Pass |
| UAT-10 | FR-5 | Matched PO invoice of $10,000.01 | AP manager approval | Pass |
| UAT-11 | FR-6 | Non-PO invoice of $150 | Department head approval | Pass |
| UAT-12 | FR-4 | $25,000 invoice with quantity mismatch | Buyer resolves first | Pass |
| UAT-13 | FR-7 | Invoices ready Monday, Wednesday, Friday | Paid Tuesday, Thursday, next Tuesday | Pass |
| UAT-14 | FR-8 | 2/10 net 30 invoice approved on day 3 | Paid within 10 days | Pass |
| UAT-15 | FR-7 | Net 30 invoice approved on day 2, every weekday | Paid day 24-30, never late | Pass |
| UAT-16 | FR-7 | Invoice approved after its due date | Paid on the next run | Pass |
