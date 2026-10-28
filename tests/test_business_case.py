"""Recalculates the business case workbook in LibreOffice and checks it against the Python figures."""
import shutil
import subprocess
from pathlib import Path

import pytest
from openpyxl import load_workbook

import business_case as bc

SOFFICE = shutil.which("soffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"
XCU = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse">
<value>0</value></prop></item></oor:items>"""


@pytest.mark.skipif(not Path(SOFFICE).exists(), reason="LibreOffice not installed")
def test_workbook_matches_python(tmp_path):
    src = bc.build()
    (tmp_path / "profile" / "user").mkdir(parents=True)
    (tmp_path / "profile" / "user" / "registrymodifications.xcu").write_text(XCU)
    subprocess.run([SOFFICE, f"-env:UserInstallation=file://{tmp_path}/profile", "--headless", "--norestore",
                    "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", str(tmp_path / "out"), str(src)],
                   check=True, capture_output=True)
    ws = load_workbook(tmp_path / "out" / src.name, data_only=True)["Business_Case"]
    r = bc.compute()
    for i, want in enumerate(r["flows"]):
        assert ws.cell(10, 2 + i).value == pytest.approx(want, abs=1.0)
    assert ws["B13"].value == pytest.approx(r["npv"], abs=1.0)
    assert ws["B14"].value == pytest.approx(r["payback_months"], abs=0.01)
    assert ws["B15"].value == pytest.approx(r["roi_3yr"], abs=1e-4)
    assert ws["B16"].value == pytest.approx(r["cash_released"], abs=50.0)
    assert ws["B18"].value == pytest.approx(r["redeployed_fte"], abs=0.01)
