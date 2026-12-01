from unittest.mock import Mock

import pytest

from sec10k_rag import parsing


def test_load_document(raw_filing, filing_html):
    assert parsing.load_document(raw_filing) == filing_html


def test_corrupted_html_rejected(raw_filing):
    (raw_filing / "filing.html").write_bytes(b"Corrupted HTML")

    with pytest.raises(RuntimeError, match="integrity check failed"):
        parsing.load_document(raw_filing)


def test_missing_html_rejected(raw_filing):
    (raw_filing / "filing.html").unlink()

    with pytest.raises(FileNotFoundError):
        parsing.load_document(raw_filing)


def test_native_parsing(raw_filing):
    pages, sections = parsing.parse_document(raw_filing)

    assert pages
    assert sections

    text = " ".join(page.content for page in pages)

    assert "Example Corporation" in text
    assert "Revenue" in text
    assert "1200" in text
    assert "1000" in text


def test_empty_pages_rejected(monkeypatch, raw_filing):
    monkeypatch.setattr(
        parsing,
        "parse_filing",
        Mock(return_value=[]),
    )

    with pytest.raises(RuntimeError, match="No parsed pages"):
        parsing.parse_document(raw_filing)


def test_empty_sections_rejected(monkeypatch, raw_filing):
    monkeypatch.setattr(
        parsing,
        "extract_sections",
        Mock(return_value=[]),
    )

    with pytest.raises(RuntimeError, match="No extracted sections"):
        parsing.parse_document(raw_filing)
