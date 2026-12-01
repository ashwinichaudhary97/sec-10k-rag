"""Extract structured financial statements using EdgarTools."""

from sec10k_rag.acquisition import get_filing


def extract_financials(ticker: str, accession: str):
    """Return the reporting period and financial statement DataFrames."""
    filing = get_filing(ticker, accession)
    xbrl = filing.xbrl()

    if xbrl is None:
        raise RuntimeError("XBRL unavailable.")

    statements = {
        "income_statement": xbrl.statements.income_statement(),
        "balance_sheet": xbrl.statements.balance_sheet(),
        "cash_flow_statement": xbrl.statements.cash_flow_statement(),
    }

    result = {}

    for name, statement in statements.items():
        if statement is None:
            raise RuntimeError(f"Missing statement: {name}")

        frame = statement.to_dataframe(include_unit=True)

        if frame.empty:
            raise RuntimeError(f"Empty statement: {name}")

        result[name] = frame

    return str(xbrl.period_of_report), result
