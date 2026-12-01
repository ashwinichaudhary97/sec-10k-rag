from unittest.mock import Mock

import pytest

from sec10k_rag import xbrl_extraction


@pytest.fixture
def xbrl_client(monkeypatch):
    filing = Mock()
    xbrl = Mock()

    filing.xbrl.return_value = xbrl
    xbrl.period_of_report = "2025-12-31"

    for name in (
        "income_statement",
        "balance_sheet",
        "cash_flow_statement",
    ):
        statement = Mock()
        frame = Mock()
        frame.empty = False

        statement.to_dataframe.return_value = frame

        getattr(
            xbrl.statements,
            name,
        ).return_value = statement

    get_filing = Mock(return_value=filing)

    monkeypatch.setattr(
        xbrl_extraction,
        "get_filing",
        get_filing,
    )

    return filing, xbrl, get_filing


def test_extract_all_statements(xbrl_client):
    _, xbrl, get_filing = xbrl_client

    period, statements = xbrl_extraction.extract_financials(
        "TEST",
        "example-accession",
    )

    assert period == "2025-12-31"

    assert set(statements) == {
        "income_statement",
        "balance_sheet",
        "cash_flow_statement",
    }

    get_filing.assert_called_once_with(
        "TEST",
        "example-accession",
    )

    for name, frame in statements.items():
        statement = getattr(
            xbrl.statements,
            name,
        ).return_value

        statement.to_dataframe.assert_called_once_with(include_unit=True)

        assert frame is statement.to_dataframe.return_value


def test_unavailable_xbrl_rejected(xbrl_client):
    filing, _, _ = xbrl_client

    filing.xbrl.return_value = None

    with pytest.raises(RuntimeError, match="XBRL unavailable"):
        xbrl_extraction.extract_financials(
            "TEST",
            "example-accession",
        )


def test_missing_statement_rejected(xbrl_client):
    _, xbrl, _ = xbrl_client

    xbrl.statements.balance_sheet.return_value = None

    with pytest.raises(RuntimeError, match="Missing statement"):
        xbrl_extraction.extract_financials(
            "TEST",
            "example-accession",
        )


def test_empty_statement_rejected(xbrl_client):
    _, xbrl, _ = xbrl_client

    statement = xbrl.statements.cash_flow_statement.return_value

    statement.to_dataframe.return_value.empty = True

    with pytest.raises(RuntimeError, match="Empty statement"):
        xbrl_extraction.extract_financials(
            "TEST",
            "example-accession",
        )
