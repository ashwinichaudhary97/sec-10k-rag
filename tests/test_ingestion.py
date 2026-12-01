import json
from hashlib import sha256
from unittest.mock import Mock
from uuid import UUID

import pytest

from sec10k_rag import ingestion


def test_reproducible_export(
    tmp_path,
    raw_filing,
    corpus_manifest,
    filing_record,
):
    raw_root = raw_filing.parent.parent

    first = ingestion.export_corpus(
        manifest_path=corpus_manifest,
        raw_root=raw_root,
        output_dir=tmp_path / "first",
    )

    second = ingestion.export_corpus(
        manifest_path=corpus_manifest,
        raw_root=raw_root,
        output_dir=tmp_path / "second",
    )

    content = first.read_bytes()

    assert content == second.read_bytes()

    rows = [json.loads(line) for line in content.decode("utf-8").splitlines()]

    assert rows

    ids = {row["chunk_id"] for row in rows}
    assert len(ids) == len(rows)

    for row in rows:
        assert UUID(row["chunk_id"]).version == 5
        assert row["ticker"] == filing_record["ticker"]
        assert row["fiscal_year"] == 2025
        assert row["source_url"] == filing_record["source_url"]
        assert row["accession_number"] == (filing_record["accession_number"])
        assert row["content"].strip()
        assert row["embedding_text"].strip()

    assert any(row["has_table"] for row in rows)

    metadata = json.loads((first.parent / "metadata.json").read_text(encoding="utf-8"))

    second_metadata = json.loads(
        (second.parent / "metadata.json").read_text(encoding="utf-8")
    )

    assert metadata == second_metadata
    assert metadata["sha256"] == sha256(content).hexdigest()
    assert metadata["size_bytes"] == len(content)
    assert metadata["counts"]["filings"] == 1
    assert metadata["counts"]["chunks"] == len(rows)

    assert metadata["counts"]["table_chunks"] == sum(row["has_table"] for row in rows)

    assert not (first.parent / "chunks.jsonl.tmp").exists()


@pytest.mark.parametrize(
    ("records", "message"),
    [
        ([], "Empty corpus manifest"),
        (
            [
                {"accession_number": "duplicate"},
                {"accession_number": "duplicate"},
            ],
            "Duplicate filing accessions",
        ),
    ],
)
def test_invalid_manifest_rejected(tmp_path, records, message):
    manifest = tmp_path / "manifest.json"

    manifest.write_text(
        json.dumps(records),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match=message):
        ingestion.export_corpus(
            manifest_path=manifest,
            output_dir=tmp_path / "processed",
        )


def test_failed_export_cleans_temporary_file(
    monkeypatch,
    tmp_path,
    corpus_manifest,
    raw_filing,
):
    output_dir = tmp_path / "processed"
    output_dir.mkdir()

    existing = output_dir / "chunks.jsonl"
    existing.write_bytes(b"previous valid export")

    monkeypatch.setattr(
        ingestion,
        "parse_document",
        Mock(side_effect=RuntimeError("Synthetic parsing failure")),
    )

    with pytest.raises(RuntimeError, match="Synthetic parsing failure"):
        ingestion.export_corpus(
            manifest_path=corpus_manifest,
            raw_root=raw_filing.parent.parent,
            output_dir=output_dir,
        )

    assert not (output_dir / "chunks.jsonl.tmp").exists()
    assert existing.read_bytes() == b"previous valid export"
