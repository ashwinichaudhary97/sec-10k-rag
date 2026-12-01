import json
from hashlib import sha256
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from sec10k_rag import acquisition


@pytest.fixture
def filing_client(monkeypatch, filing_record):
    filing = Mock()
    filing.accession_no = filing_record["accession_number"]
    filing.form = "10-K"
    filing.cik = filing_record["cik"]
    filing.filing_date = filing_record["filing_date"]
    filing.homepage_url = filing_record["source_url"]

    filings = Mock()
    filings.latest.return_value = filing

    company = Mock()
    company.name = filing_record["company"]

    identity = Mock()

    monkeypatch.setenv(
        "EDGAR_IDENTITY",
        "Example Test test@example.invalid",
    )

    monkeypatch.setattr(
        acquisition,
        "set_identity",
        identity,
    )

    monkeypatch.setattr(
        acquisition,
        "Company",
        Mock(return_value=company),
    )

    return SimpleNamespace(
        filing=filing,
        filings=filings,
        company=company,
        identity=identity,
    )


def test_recent_filing_selection(filing_client, filing_record):
    client = filing_client

    collection = [client.filing]

    class FilingResults(list):
        def latest(self):
            return self[0]

    client.company.get_filings.return_value = FilingResults(collection)

    result = acquisition.get_filing(
        "test",
        filing_record["accession_number"],
    )

    assert result is client.filing

    client.company.get_filings.assert_called_once_with(
        form="10-K",
        accession_number=filing_record["accession_number"],
        amendments=False,
        trigger_full_load=False,
    )

    client.identity.assert_called_once()


def test_historical_fallback(filing_client, filing_record):
    client = filing_client

    class FilingResults(list):
        def latest(self):
            return self[0]

    client.company.get_filings.side_effect = [
        [],
        FilingResults([client.filing]),
    ]

    result = acquisition.get_filing(
        "TEST",
        filing_record["accession_number"],
    )

    assert result is client.filing

    calls = client.company.get_filings.call_args_list

    assert len(calls) == 2
    assert calls[0].kwargs["trigger_full_load"] is False
    assert calls[1].kwargs["trigger_full_load"] is True


def test_missing_filing_rejected(filing_client, filing_record):
    filing_client.company.get_filings.return_value = []

    with pytest.raises(RuntimeError, match="Expected one filing"):
        acquisition.get_filing(
            "TEST",
            filing_record["accession_number"],
        )


def test_wrong_filing_rejected(filing_client, filing_record):
    client = filing_client

    class FilingResults(list):
        def latest(self):
            return self[0]

    client.filing.form = "10-Q"

    client.company.get_filings.return_value = FilingResults([client.filing])

    with pytest.raises(RuntimeError, match="Unexpected filing"):
        acquisition.get_filing(
            "TEST",
            filing_record["accession_number"],
        )


def test_valid_cache_reused(monkeypatch, raw_filing, filing_record):
    get_filing = Mock(side_effect=AssertionError("Unexpected SEC request"))

    monkeypatch.setattr(
        acquisition,
        "get_filing",
        get_filing,
    )

    result = acquisition.acquire_filing(
        "test",
        filing_record["accession_number"],
        root=raw_filing.parent.parent,
    )

    assert result == raw_filing
    get_filing.assert_not_called()


def test_acquisition_persists_provenance(
    monkeypatch,
    tmp_path,
    filing_client,
    filing_record,
    filing_html,
):
    filing_client.filing.html.return_value = filing_html.decode("utf-8")

    monkeypatch.setattr(
        acquisition,
        "get_filing",
        Mock(return_value=filing_client.filing),
    )

    result = acquisition.acquire_filing(
        "test",
        filing_record["accession_number"],
        root=tmp_path / "new_raw",
    )

    assert (result / "filing.html").read_bytes() == filing_html

    metadata = json.loads((result / "metadata.json").read_text(encoding="utf-8"))

    assert metadata["ticker"] == "TEST"
    assert metadata["sha256"] == sha256(filing_html).hexdigest()
    assert metadata["html_bytes"] == len(filing_html)
    assert metadata["accession_number"] == (filing_record["accession_number"])
    assert metadata["source_url"] == filing_record["source_url"]


def test_invalid_html_rejected(
    monkeypatch,
    tmp_path,
    filing_client,
    filing_record,
):
    filing_client.filing.html.return_value = "Invalid response"

    monkeypatch.setattr(
        acquisition,
        "get_filing",
        Mock(return_value=filing_client.filing),
    )

    with pytest.raises(RuntimeError, match="Invalid filing HTML"):
        acquisition.acquire_filing(
            "TEST",
            filing_record["accession_number"],
            root=tmp_path,
        )


def test_acquire_filing_uses_primary_document_fallback(monkeypatch, tmp_path):
    import json
    from hashlib import sha256
    from types import SimpleNamespace

    from sec10k_rag import acquisition

    accession = "0001510295-23-000012"
    html = "<html><body>Test filing</body></html>"

    expected_url = (
        "https://www.sec.gov/Archives/edgar/data/"
        "1510295/000151029523000012/mpc-20221231.htm"
    )

    calls = []

    def fail_html():
        raise acquisition.SECHTMLResponseError("Simulated SGML failure")

    def download(url):
        calls.append(url)
        return html

    filing = SimpleNamespace(
        html=fail_html,
        primary_document="mpc-20221231.htm",
        accession_no=accession,
        cik=1510295,
        form="10-K",
        filing_date="2023-02-24",
        homepage_url=expected_url,
    )

    monkeypatch.setattr(acquisition, "get_filing", lambda *_: filing)

    monkeypatch.setattr(
        acquisition,
        "Company",
        lambda *_: SimpleNamespace(name="Marathon Petroleum"),
    )

    monkeypatch.setattr(acquisition, "download_file", download)

    output = acquisition.acquire_filing("MPC", accession, root=tmp_path)

    assert calls == [expected_url]
    assert (output / "filing.html").read_text(encoding="utf-8") == html

    metadata = json.loads((output / "metadata.json").read_text(encoding="utf-8"))

    assert metadata["accession_number"] == accession
    assert metadata["sha256"] == sha256(html.encode("utf-8")).hexdigest()

    assert acquisition.acquire_filing("MPC", accession, root=tmp_path) == output

    assert calls == [expected_url]
