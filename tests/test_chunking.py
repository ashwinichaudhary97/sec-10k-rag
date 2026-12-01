from unittest.mock import Mock

import pytest
from sec2md import parse_filing

from sec10k_rag import chunking
from sec10k_rag.parsing import load_document


def test_native_chunks_preserve_table(raw_filing):
    pages = parse_filing(
        load_document(raw_filing),
        include_elements=True,
        embed_images=False,
    )

    chunks = chunking.chunk_document(pages)

    assert chunks
    assert all(chunk.content.strip() for chunk in chunks)
    assert all(chunk.embedding_text.strip() for chunk in chunks)
    assert all(chunk.num_tokens > 0 for chunk in chunks)

    tables = [chunk.content for chunk in chunks if chunk.has_table]

    assert tables

    text = " ".join(tables)

    assert "Revenue" in text
    assert "1200" in text
    assert "1000" in text


def test_empty_input_rejected():
    with pytest.raises(ValueError, match="No pages"):
        chunking.chunk_document([])


def test_chunk_configuration_forwarded(monkeypatch, raw_filing):
    pages = parse_filing(
        load_document(raw_filing),
        include_elements=True,
        embed_images=False,
    )

    native = Mock(return_value=[object()])

    monkeypatch.setattr(chunking, "chunk_pages", native)

    result = chunking.chunk_document(
        pages,
        chunk_size=256,
        chunk_overlap=64,
        max_table_tokens=1024,
    )

    assert result == native.return_value

    native.assert_called_once_with(
        pages,
        chunk_size=256,
        chunk_overlap=64,
        max_table_tokens=1024,
    )


def test_empty_native_output_rejected(monkeypatch, raw_filing):
    pages = parse_filing(
        load_document(raw_filing),
        include_elements=True,
        embed_images=False,
    )

    monkeypatch.setattr(
        chunking,
        "chunk_pages",
        Mock(return_value=[]),
    )

    with pytest.raises(RuntimeError, match="No generated chunks"):
        chunking.chunk_document(pages)
