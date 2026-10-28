# Business Requirements Document: Accounts Payable Invoice Automation

**Company:** Harbor Point Distribution (illustrative) · **Process:** invoice receipt to payment · **Version:** 1.0 · **Status:** Draft for stakeholder review

## 1. Purpose and scope

The Accounts Payable (AP) team processes about 18,000 vendor invoices a year ($71.5M of spend) almost entirely by hand. This document describes the current process, the problems found, the future-state process, and the requirements for an AP automation solution.

**In scope:** invoice capture, three-way match (invoice, purchase order, goods receipt), exception handling, approvals, and payment scheduling.
**Out of scope:** vendor onboarding and master data, expense reports, the ERP general ledger, and bank integration (unchanged).

## 2. Stakeholders (RACI)

| Activity | AP manager | AP clerks (6) | Buyers / receiving | Department heads | Treasury | IT / ERP team | Controller (sponsor) |
|---|---|---|---|---|---|---|---|
| Requirements sign-off | A | C | C | C | C | C | R |
| Matching rules and tolerances | R | C | C | I | I | C | A |
| Approval matrix | R | I | I | C | I | I | A |
| Payment run schedule | C | I | I | I | R | C | A |
| Build and integration | C | I | I | I | I | R | A |
| User acceptance testing | A | R | R | R | C | C | I |
| Training and rollout | R | C | C | I | I | C | A |

R = responsible, A = accountable, C = consulted, I = informed.

**Discovery:** analysis of 12 months of invoice event data (a timestamp for every process step; simulated for this case study). The plan for validating it with stakeholders (workshop agendas and interview questions) is in [workshop_plan.md](workshop_plan.md).

## 3. Current state

The process map is in `maps/as_is.png`. Key measures, from 12 months of data:

| Measure | Current |
|---|---|
| Average processing time, receipt to approved | 6.0 days (90th percentile 11 days) |
| Touchless (straight-through) invoices | 0%: every invoice is keyed and matched by hand |
| PO invoices with a match exception | 21.3% |
| Discount capture on 2/10 net 30 invoices | 55%, so $173,675 of early-payment discounts were lost |
| AP processing effort | 5,770 hours a year (3.2 FTE), $12.18 per invoice |

**Where the waiting time goes:**

| Step | Share of invoices | Average wait | Share of all waiting time |
|---|---|---|---|
| Waiting for the weekly Thursday payment run | 100% | 3.5 days | 39% |
| AP manager email approval of every PO invoice | 85% | 2.5 days | 24% |
| Data entry queue (manual keying) | 100% | 1.8 days | 20% |
| Exception resolution with buyers | 18% | 5.0 days | 10% |
| Department head approval (non-PO) | 15% | 4.0 days | 6% |

## 4. Root cause analysis

**Problem:** eligible discounts are missed on 45% of invoices.

Five whys:
1. Why are discounts missed? The invoice isn't paid within 10 days of the invoice date.
2. Why not? Processing takes 6 days on average, and the invoice then waits up to a week for the Thursday run.
3. Why does processing take 6 days? Every invoice is keyed by hand, and every PO invoice waits for an email approval from the AP manager, even though the purchase order was already approved.
4. Why does every PO invoice need approval? The policy predates the ERP's PO approval workflow and was never revisited.
5. Why are there so many exceptions? Any price difference, even a few dollars of rounding or freight, stops the invoice.

**Exception root causes (Pareto):**

| Root cause | Share of exceptions |
|---|---|
| Price variance within $50 or 2% (rounding, freight) | 41% |
| Quantity mismatch vs. goods receipt | 24% |
| Price variance above tolerance | 22% |
| Goods receipt not posted | 13% |

Four in ten exceptions are differences too small to justify a 5-day manual investigation.

## 5. Gap analysis

| Area | Current state | Future state | Gap / change needed |
|---|---|---|---|
| Capture | Manual keying of paper and PDF invoices | OCR and e-invoicing, with validation | Capture tool; move paper vendors to PDF or e-invoice |
| Matching | Manual; any price difference is an exception | Automatic three-way match with a tolerance of $50 or 2% | Match engine and tolerance policy |
| Exceptions | Email back-and-forth, no owner or deadline | Routed in the workflow to the buyer with a 2-day SLA | Exception workflow and SLA reporting |
| Approvals | AP manager approves every PO invoice | Approval matrix: PO-matched invoices ≤ $10,000 need no further approval | Policy change and workflow routing |
| Payment timing | Weekly run; no discount priority | Tuesday and Thursday runs; discount invoices paid by day 10, others near the due date | Payment scheduling rules |
| Visibility | No reporting | Dashboard: cycle time, exceptions, discounts, aging | KPI dashboard |

## 6. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-1 | Capture header and line data from PDF and e-invoices, with confidence scores; low-confidence fields go to an AP clerk for review | Must |
| FR-2 | Reject duplicates (same vendor, invoice number and amount) | Must |
| FR-3 | Auto-match PO invoices when quantity and receipt agree and the price variance is no more than the lower of $50 or 2% of the invoice amount | Must |
| FR-4 | Route exceptions (receipt missing, quantity mismatch, price over tolerance) to the PO's buyer with a 2-business-day SLA and a reminder at 1 day; a missing receipt takes priority | Must |
| FR-5 | Approval matrix: matched PO invoices ≤ $10,000 need no further approval; over $10,000 go to the AP manager | Must |
| FR-6 | Non-PO invoices are coded to a cost center by AP and approved by the department head | Must |
| FR-7 | Payment runs every Tuesday and Thursday; non-discount invoices are paid on the run in the week before their due date; anything already past due is paid on the next run | Must |
| FR-8 | Invoices with 2/10 net 30 terms that are approved by day 8 are paid on the next run | Must |
| FR-9 | Dashboard: processing time, touchless rate, exceptions by cause and owner, discount capture, invoices past SLA | Should |

## 7. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | Every approval and rule decision is logged with user, time and reason (audit trail for SOX and external audit) |
| NFR-2 | Role-based access; segregation of duties: no user can both create a vendor and approve its invoices |
| NFR-3 | Invoice data flows into the ERP within 15 minutes of approval |
| NFR-4 | Capture accuracy of at least 98% at field level after 60 days |
| NFR-5 | Tolerance and approval thresholds are configurable by the AP manager without IT changes |

## 8. User stories and acceptance criteria

**US-1 (FR-3).** As an AP clerk, I want invoices that match the PO and receipt within tolerance to be approved automatically, so that I only work on real problems.
- *Given* a PO invoice with matching quantity and receipt, *when* its price variance is at most min($50, 2% of the amount), *then* it is auto-matched with no manual touch.
- *Given* a $4,000 invoice with a $60 variance, *then* it is routed as a price exception.

**US-2 (FR-4).** As a buyer, I want exceptions assigned to me in the workflow with a deadline, so that I can resolve them without email chains.
- *Given* a quantity mismatch, *then* it is assigned to the PO's buyer with a 2-day SLA, and a reminder is sent after 1 day.

**US-3 (FR-5).** As the AP manager, I want to approve only large PO invoices, so that I'm not re-approving purchases that were already approved on the PO.
- *Given* a matched PO invoice of $10,000.00 or less, *then* no approval is required; *given* $10,000.01 or more, *then* it routes to me.

**US-4 (FR-7, FR-8).** As the Treasury analyst, I want discount invoices paid within 10 days and other invoices paid close to their due date, so that we capture discounts and hold cash longer.
- *Given* a 2/10 net 30 invoice approved on day 3, *then* it is paid by day 10.
- *Given* a net 30 invoice approved on day 2, *then* it is paid between day 24 and day 30, never late.

**US-5 (FR-9).** As the Controller, I want a weekly dashboard of AP performance, so that I can see whether the change is working.

## 9. Traceability matrix

| Requirement | User story | UAT cases | KPI it moves |
|---|---|---|---|
| FR-3 | US-1 | UAT-01 to UAT-05 | Touchless rate, exception rate |
| FR-4 | US-2 | UAT-06, UAT-07, UAT-12 | Exception resolution time |
| FR-5 | US-3 | UAT-09, UAT-10 | Processing time |
| FR-6 | n/a | UAT-08, UAT-11 | Processing time (non-PO) |
| FR-7 | US-4 | UAT-13, UAT-15, UAT-16 | Days to pay, late payments |
| FR-8 | US-4 | UAT-14 | Discount capture |
| FR-9 | US-5 | Dashboard review | n/a |

## 10. Expected impact

Re-running the same 12 months of invoices through the future-state rules:

| Measure | Current | Future |
|---|---|---|
| Processing time, receipt to approved | 6.0 days | 1.4 days |
| Touchless invoices | 0% | 68% |
| Exception rate (PO invoices) | 21.3% | 12.5% |
| Discount capture | 55% | 97% |
| Discounts lost per year | $173,675 | $12,790 |
| AP processing effort | 3.2 FTE | 0.6 FTE |
| Days to pay non-discount invoices | 10.6 | 25.6 (closer to terms; $2.1M one-time cash release) |

The business case (`model/AP_Automation_Business_Case.xlsx`) shows a three-year NPV of $225,062 and a payback of 15.8 months. It counts hard savings only: discounts, late fees, and one open role not backfilled. The other 1.6 FTE of capacity is redeployed to vendor management and analysis.

## 11. Assumptions and constraints

- Vendors that send paper (28% of invoices) agree to send PDFs or e-invoices within 6 months.
- Purchase order approval in the ERP stays in place; it is the control that allows removing duplicate invoice approval.
- Tolerances and thresholds are reviewed by the Controller and the external auditor before go-live.
