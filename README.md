# Accounts Payable Process Improvement: Business Analysis Case Study

**Portfolio project | Business analysis / process improvement**

A complete business analysis of an invoice-to-payment process at **Harbor Point Distribution** (fictional): from current-state analysis to a tested future-state design and a business case. It covers the work a business analyst delivers:

- **Process analysis** of 12 months of invoice event data (18,000 invoices, timestamps for every step)
- **Current- and future-state process maps** (swimlanes, annotated with measured wait times)
- **Root cause analysis** (five whys, exception Pareto) and **gap analysis**
- **Business requirements document**: stakeholder RACI, functional and non-functional requirements, user stories with acceptance criteria, traceability matrix
- **Business case** in Excel (live formulas): NPV, payback, ROI
- **UAT plan** with 16 test cases traced to requirements, automated so they can be re-run
- **Implementation and change management plan**, workshop and interview guides, a **Jira-importable backlog**
- **Management presentation** with the recommendation and decisions requested

> **Illustrative data.** The company is fictional, and the invoice data is simulated (`src/simulate.py`, fixed seed) with realistic volumes, exception rates and payment terms. Both processes are run on the same invoices with the same random draws, so differences come only from the process change.

## Findings

| Measure | Current | Future state | Change |
|---|---|---|---|
| Processing time, receipt to approved | 6.0 days | 1.4 days | −78% |
| 90th percentile processing time | 11 days | 3 days | |
| Touchless (no manual work) invoices | 0% | 68% | |
| Exception rate, PO invoices | 21.3% | 12.5% | |
| Discount capture (2/10 net 30 invoices) | 55% | 97% | |
| Early-payment discounts lost per year | $173,675 | $12,790 | −$160,885 |
| AP processing effort | 3.2 FTE | 0.6 FTE | |
| Cost per invoice | $12.18 | $2.36 | |

**Where the time goes today:**
- **Waiting for the weekly payment run:** 39% of all waiting time.
- **AP manager re-approving PO invoices:** 24%. These purchases were already approved on the PO.
- **Data entry queue:** 20%.

**Exceptions:** 41% are price differences under $50 or 2%, so a tolerance rule removes them without weakening the quantity and receipt checks.

**Business case** (hard savings only):

| | Value |
|---|---|
| One-time cost | $117,000 |
| Software subscription | $48,000 a year |
| 3-year NPV at 8% | **$225,062** |
| Payback | **15.8 months** |
| One-time cash released | $2.1M (paying non-discount invoices near their due date instead of about 19 days early; not counted in the NPV) |

![Current state](maps/as_is.png)
![Future state](maps/to_be.png)

## Deliverables

| File | What it is |
|---|---|
| [docs/business_requirements.md](docs/business_requirements.md) | BRD: scope, RACI, current state, root cause, gap analysis, FR/NFR, user stories, traceability |
| [docs/workshop_plan.md](docs/workshop_plan.md) | Workshop agendas and stakeholder interview guide |
| [docs/uat_plan.md](docs/uat_plan.md) · [docs/uat_results.md](docs/uat_results.md) | UAT approach, entry and exit criteria, 16 cases with results |
| [docs/change_management.md](docs/change_management.md) | 16-week rollout, impact on each group, communication plan, risks, post-go-live monitoring |
| [docs/backlog_jira.csv](docs/backlog_jira.csv) | Epic, stories with acceptance criteria and story points, ready for Jira CSV import |
| [maps/](maps/) | Swimlane process maps (PNG, SVG and Graphviz source) |
| [model/AP_Automation_Business_Case.xlsx](model/AP_Automation_Business_Case.xlsx) | Inputs, three-year business case, KPI dashboard with charts |
| [deck/AP_Process_Improvement_Recommendation.pptx](deck/AP_Process_Improvement_Recommendation.pptx) | 7-slide steering group presentation |

## How it was built

| Script | Purpose |
|---|---|
| `src/simulate.py` | Generates the invoices and runs them through both processes, writing event logs |
| `src/analysis.py` | KPIs, wait time by step, exception root causes |
| `src/rules.py` | Future-state business rules (tolerance, approval matrix, payment scheduling) |
| `src/process_maps.py` | Draws the maps from the measured step times |
| `src/business_case.py` | Builds the Excel business case and computes the same figures in Python |
| `src/uat_report.py` | Runs the UAT cases and writes the results table |
| `src/build_deck.py` | Builds the presentation |

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cd src && ../.venv/bin/python simulate.py && ../.venv/bin/python analysis.py && ../.venv/bin/python process_maps.py \
  && ../.venv/bin/python business_case.py && ../.venv/bin/python uat_report.py && ../.venv/bin/python build_deck.py
cd .. && .venv/bin/python -m pytest -q    # 16 UAT cases + workbook check (recalculates in LibreOffice)
```

Process maps need [Graphviz](https://graphviz.org/). The workbook check needs LibreOffice.

---

Built by [Kshama Upadhyay](https://github.com/kshamaupadhyay).
