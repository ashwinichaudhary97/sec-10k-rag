"""Acquire and preserve SEC 10-K filings using EdgarTools."""

import json
import os
from hashlib import sha256
from pathlib import Path

from edgar import Company, Filing, set_identity
from edgar.httprequests import download_file
from edgar.sgml.sgml_parser import SECHTMLResponseError


def get_filing(ticker: str, accession: str) -> Filing:
    """Retrieve a 10-K filing by ticker and exact accession number."""
    set_identity(os.environ["EDGAR_IDENTITY"])

    company = Company(ticker.upper())
    filings = company.get_filings(
        form="10-K",
        accession_number=accession,
        amendments=False,
        trigger_full_load=False,
    )

    if len(filings) == 0:
        filings = company.get_filings(
            form="10-K",
            accession_number=accession,
            amendments=False,
            trigger_full_load=True,
        )

    if len(filings) != 1:
        raise RuntimeError(f"Expected one filing for {ticker}: {accession}")

    filing = filings.latest()

    if filing.accession_no != accession or filing.form != "10-K":
        raise RuntimeError("Unexpected filing returned.")

    return filing


def acquire_filing(
    ticker: str,
    accession: str,
    root: Path = Path("data/raw"),
) -> Path:
    """Save filing HTML and provenance metadata."""
    ticker = ticker.upper()
    output = root / ticker / accession

    html_path = output / "filing.html"
    metadata_path = output / "metadata.json"

    if html_path.exists() and metadata_path.exists():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

        if (
            metadata["ticker"] == ticker
            and metadata["accession_number"] == accession
            and sha256(html_path.read_bytes()).hexdigest() == metadata["sha256"]
        ):
            return output

    filing = get_filing(ticker, accession)
    try:
        html = filing.html()
    except SECHTMLResponseError:
        document = filing.primary_document
        if not document:
            raise RuntimeError("Primary document unavailable.") from None

        accession_path = filing.accession_no.replace("-", "")
        url = (
            f"https://www.sec.gov/Archives/edgar/data/"
            f"{filing.cik}/{accession_path}/{document}"
        )
        html = download_file(url)

    if not isinstance(html, str) or "<html" not in html.lower():
        raise RuntimeError("Invalid filing HTML.")

    content = html.encode("utf-8")

    metadata = {
        "ticker": ticker,
        "company": Company(ticker).name,
        "cik": str(filing.cik),
        "form": filing.form,
        "filing_date": str(filing.filing_date),
        "accession_number": filing.accession_no,
        "source_url": str(filing.homepage_url),
        "html_bytes": len(content),
        "sha256": sha256(content).hexdigest(),
    }

    output.mkdir(parents=True, exist_ok=True)
    html_path.write_bytes(content)

    metadata_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    return output
