# User acceptance testing (UAT) plan

**Goal:** business users confirm that the future-state rules do what the requirements say before go-live.

| Item | Plan |
|---|---|
| Scope | Matching (FR-3, FR-4), approval routing (FR-5, FR-6), payment scheduling (FR-7, FR-8) |
| Testers | AP clerks (matching, coding), buyers (exceptions), AP manager (approvals), Treasury (payment runs) |
| Environment | Test copy of the ERP with 3 months of anonymized invoices, plus scripted edge cases |
| Entry criteria | Build complete; system test passed; test data loaded; testers trained (1 hour) |
| Exit criteria | 100% of "Must" cases pass; no open severity 1 or 2 defects; sign-off from the AP manager and Controller |
| Defect severity | 1 = wrong payment or approval bypass · 2 = wrong routing · 3 = display or report issue · 4 = cosmetic |
| Schedule | 2 weeks: week 1 scripted cases, week 2 parallel run (old and new process side by side on live invoices) |

The 16 scripted cases, with requirement traceability, are in [uat_results.md](uat_results.md). Each case is also automated in `tests/test_uat.py` so it can be re-run after every configuration change (regression testing).

**Parallel run check:** for every invoice processed in week 2, compare the new system's match result, approver and payment date with the manual decision. Investigate any difference before sign-off.
