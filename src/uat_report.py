"""Runs the UAT test cases and writes docs/uat_results.md (case, requirement, scenario, result)."""
from __future__ import annotations

import datetime as dt
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = {  # UAT id: (requirement, scenario, expected result)
    "UAT-01": ("FR-3", "PO invoice matches PO and receipt exactly", "Auto-matched, no manual touch"),
    "UAT-02": ("FR-3", "$4,000 invoice, +$40 price variance (1%)", "Auto-matched"),
    "UAT-03": ("FR-3", "$4,000 invoice, +$60 price variance (1.5%)", "Price exception (over $50 cap)"),
    "UAT-04": ("FR-3", "$1,000 invoice, +$25 variance", "Price exception (over 2% = $20)"),
    "UAT-05": ("FR-3", "$4,000 invoice, -$45 variance (credit)", "Auto-matched"),
    "UAT-06": ("FR-4", "Quantity billed differs from goods receipt", "Quantity exception to buyer"),
    "UAT-07": ("FR-4", "Receipt missing plus quantity and price issues", "Receipt exception (takes priority)"),
    "UAT-08": ("FR-6", "Invoice with no purchase order", "Routed to cost-center coding"),
    "UAT-09": ("FR-5", "Matched PO invoice of exactly $10,000", "No further approval"),
    "UAT-10": ("FR-5", "Matched PO invoice of $10,000.01", "AP manager approval"),
    "UAT-11": ("FR-6", "Non-PO invoice of $150", "Department head approval"),
    "UAT-12": ("FR-4", "$25,000 invoice with quantity mismatch", "Buyer resolves first"),
    "UAT-13": ("FR-7", "Invoices ready Monday, Wednesday, Friday", "Paid Tuesday, Thursday, next Tuesday"),
    "UAT-14": ("FR-8", "2/10 net 30 invoice approved on day 3", "Paid within 10 days"),
    "UAT-15": ("FR-7", "Net 30 invoice approved on day 2, every weekday", "Paid day 24-30, never late"),
    "UAT-16": ("FR-7", "Invoice approved after its due date", "Paid on the next run"),
}


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "uat.xml"
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(ROOT / "tests" / "test_uat.py"),
                        f"--junitxml={xml}"], cwd=ROOT, capture_output=True)
        results: dict[str, str] = {}
        for tc in ET.parse(xml).getroot().iter("testcase"):
            m = re.search(r"UAT-\d+|uat_(\d+)", tc.get("name", ""))
            uid = m.group(0) if m and m.group(0).startswith("UAT") else f"UAT-{int(m.group(1)):02d}" if m else None
            failed = tc.find("failure") is not None or tc.find("error") is not None
            if uid:
                results[uid] = "Fail" if failed else "Pass"
    lines = ["# UAT results", "", f"Run {dt.date.today().isoformat()} · {sum(v == 'Pass' for v in results.values())} of "
             f"{len(CASES)} cases passed. Test cases are in `tests/test_uat.py`; the plan is in `uat_plan.md`.", "",
             "| Case | Requirement | Scenario | Expected result | Result |", "|---|---|---|---|---|"]
    for uid, (req, scen, exp) in CASES.items():
        lines.append(f"| {uid} | {req} | {scen} | {exp} | {results.get(uid, 'Not run')} |")
    (ROOT / "docs" / "uat_results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:3]))
    return 0 if all(results.get(u) == "Pass" for u in CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
