import json
from hashlib import sha256

import pytest


@pytest.fixture
def filing_record():
    return {
        "ticker": "TEST",
        "company": "Example Corporation",
        "cik": "123456",
        "form": "10-K",
        "fiscal_year": 2025,
        "report_date": "2025-12-31",
        "filing_date": "2026-02-15",
        "accession_number": "0000123456-26-000001",
        "source_url": (
            "https://www.sec.gov/Archives/edgar/data/"
            "123456/000012345626000001/"
            "0000123456-26-000001-index.html"
        ),
    }


@pytest.fixture
def filing_html():
    return b"""<!DOCTYPE html><html><head><title>Example Form 10-K</title></head><body><p>FORM 10-K</p>
<p>Example Corporation</p>
<p>For the fiscal year ended December 31, 2025</p>
<div style="page-break-after:always"></div>
<p><b>PART I</b></p>
<p><b>ITEM 1. BUSINESS</b></p>
<p>Example Corporation sells software products and services in domestic and international markets.</p>
<div style="page-break-after:always"></div>
<p><b>ITEM 1A. RISK FACTORS</b></p>
<p>Competition and market conditions may affect revenue.</p>
<div style="page-break-after:always"></div>
<p><b>PART II</b></p>
<p><b>ITEM 7. MANAGEMENT'S DISCUSSION AND ANALYSIS</b></p>
<p>Revenue increased during the fiscal year.</p>
<div style="page-break-after:always"></div>
<p><b>ITEM 8. FINANCIAL STATEMENTS AND SUPPLEMENTARY DATA</b></p>

<p>Consolidated Statements of Income</p>
<p>Amounts in millions of US dollars.</p>
<table>
<tr><th>Metric</th><th>2025</th><th>2024</th></tr>
<tr><td>Revenue</td><td>1200</td><td>1000</td></tr>
<tr><td>Operating income</td><td>250</td><td>200</td></tr>
<tr><td>Net income</td><td>180</td><td>150</td></tr>
</table>
</body></html>"""


@pytest.fixture
def raw_filing(tmp_path, filing_record, filing_html):
    raw_dir = (
        tmp_path / "raw" / filing_record["ticker"] / filing_record["accession_number"]
    )

    raw_dir.mkdir(parents=True)

    metadata = {
        **filing_record,
        "html_bytes": len(filing_html),
        "sha256": sha256(filing_html).hexdigest(),
    }

    (raw_dir / "filing.html").write_bytes(filing_html)

    (raw_dir / "metadata.json").write_text(
        json.dumps(metadata),
        encoding="utf-8",
    )

    return raw_dir


@pytest.fixture
def corpus_manifest(tmp_path, filing_record):
    path = tmp_path / "manifest.json"

    path.write_text(
        json.dumps([filing_record]),
        encoding="utf-8",
    )

    return path
