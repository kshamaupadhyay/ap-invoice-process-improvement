"""Draws swimlane process maps (current and future state) with Graphviz, labeled with the average
wait before each step from the simulated event logs. Writes maps/*.svg and maps/*.png."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LANE_COLORS = {"Vendor": "#EDEDED", "AP clerk": "#D9E1F2", "AP system": "#E2EFDA", "Buyer / receiving": "#FFF2CC",
               "AP manager": "#FCE4D6", "Department head": "#EADCF4", "Treasury": "#DDEBF7"}

AS_IS = {
    "lanes": {
        "Vendor": [("send", "Send invoice\n(paper / PDF email / EDI)")],
        "AP clerk": [("entry", "Key invoice\ninto ERP"), ("fix", "Correct entry\nerror"), ("match", "Manual three-way\nmatch (PO, receipt)"),
                     ("code", "Code non-PO invoice\nto cost center")],
        "Buyer / receiving": [("exc", "Resolve any price,\nqty or receipt gap\n(email back-and-forth)")],
        "AP manager": [("mgr", "Approve every\nPO invoice by email")],
        "Department head": [("dept", "Approve non-PO\ninvoice by email")],
        "Treasury": [("pay", "Weekly payment run\n(Thursday)")],
    },
    "edges": [("send", "entry", "Data entry"), ("entry", "fix", "Correct entry error"), ("fix", "match", None),
              ("entry", "match", None), ("match", "exc", "Resolve exception with buyer"), ("exc", "mgr", None),
              ("match", "mgr", "AP manager approval"), ("entry", "code", None), ("code", "dept", "Department head approval"),
              ("mgr", "pay", "Paid"), ("dept", "pay", None)],
}
TO_BE = {
    "lanes": {
        "Vendor": [("send", "Send invoice\n(PDF / e-invoice / EDI)")],
        "AP system": [("ocr", "Capture with OCR /\ne-invoice, validate"), ("auto", "Auto three-way match\n(tolerance $50 / 2%)"),
                      ("route", "Route by approval\nmatrix, send reminders")],
        "AP clerk": [("fix", "Fix flagged\ncapture errors"), ("code", "Code non-PO invoice\nto cost center")],
        "Buyer / receiving": [("exc", "Resolve exception\nin workflow (2-day SLA)")],
        "AP manager": [("mgr", "Approve PO invoices\nover $10,000 only")],
        "Department head": [("dept", "Approve non-PO\ninvoice in workflow")],
        "Treasury": [("pay", "Tue / Thu payment runs;\ndiscounts paid by day 10,\nothers near due date")],
    },
    "edges": [("send", "ocr", "Capture (OCR / e-invoice)"), ("ocr", "fix", "Correct entry error"), ("fix", "auto", None),
              ("ocr", "auto", None), ("auto", "exc", "Resolve exception with buyer"), ("exc", "auto", None),
              ("auto", "route", None), ("route", "mgr", "AP manager approval"), ("ocr", "code", None),
              ("code", "dept", "Department head approval"), ("route", "pay", "Paid"), ("mgr", "pay", None),
              ("dept", "pay", None)],
}


def dot_source(spec: dict, steps: pd.DataFrame, title: str, highlight: bool = True) -> str:
    lines = ["digraph G {", 'rankdir=LR; newrank=true; nodesep=0.35; ranksep=0.45; fontname="Helvetica";',
             f'label="{title}"; labelloc=t; fontsize=20;',
             'node [shape=box, style="rounded,filled", fillcolor=white, fontname="Helvetica", fontsize=11];',
             'edge [fontname="Helvetica", fontsize=10, color="#404040"];']
    for i, (lane, nodes) in enumerate(spec["lanes"].items()):
        lines.append(f'subgraph cluster_{i} {{ label="{lane}"; labeljust=l; style=filled; '
                     f'fillcolor="{LANE_COLORS[lane]}"; color="#BFBFBF"; fontsize=13;')
        for nid, text in nodes:
            lines.append(f'{nid} [label="{text}"];')
        lines.append("}")
    for a, b, activity in spec["edges"]:
        if activity and activity in steps.index:
            s = steps.loc[activity]
            label = f"{s.avg_wait_days:.1f} d avg wait\\n{s.share_of_invoices:.0%} of invoices"
            if activity == "Paid" and not highlight:
                label = f"held {s.avg_wait_days:.1f} d avg by design:\\npay near due date, discounts by day 10"
            color = ', color="#C00000", fontcolor="#C00000", penwidth=2' if highlight and s.share_of_total_wait >= 0.15 else ""
            lines.append(f'{a} -> {b} [label="{label}"{color}];')
        else:
            lines.append(f"{a} -> {b};")
    lines.append("}")
    return "\n".join(lines)


def main() -> None:
    (ROOT / "maps").mkdir(exist_ok=True)
    for name, spec, title in [("as_is", AS_IS, "Current state: invoice to payment"),
                              ("to_be", TO_BE, "Future state: invoice to payment")]:
        steps = pd.read_csv(ROOT / "data" / f"step_times_{name}.csv", index_col=0)
        as_is = name == "as_is"
        src = dot_source(spec, steps, title + "  (red = 15%+ of all waiting time)" if as_is else title, highlight=as_is)
        path = ROOT / "maps" / f"{name}.dot"
        path.write_text(src)
        for fmt in ("svg", "png"):
            subprocess.run(["dot", f"-T{fmt}", "-Gdpi=110", str(path), "-o", str(path.with_suffix("." + fmt))], check=True)
        print(path.with_suffix(".png"))


if __name__ == "__main__":
    main()
