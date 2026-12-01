import json
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from sec10k_rag.chunking import chunk_document
from sec10k_rag.parsing import parse_document


def export_corpus(
    manifest_path: Path = Path("data/corpus_manifest.json"),
    raw_root: Path = Path("data/raw"),
    output_dir: Path = Path("data/processed"),
    chunk_size: int = 512,
    chunk_overlap: int = 128,
    max_table_tokens: int = 2048,
) -> Path:
    """Export native SEC2MD chunks with filing provenance."""
    inventory = json.loads(manifest_path.read_text(encoding="utf-8"))

    if not inventory:
        raise ValueError("Empty corpus manifest.")

    accessions = [record["accession_number"] for record in inventory]

    if len(accessions) != len(set(accessions)):
        raise ValueError("Duplicate filing accessions.")

    has_sector = any("sector" in record for record in inventory)

    if has_sector and not all(
        isinstance(record.get("sector"), str) and record["sector"].strip()
        for record in inventory
    ):
        raise ValueError("Incomplete sector metadata.")

    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "chunks.jsonl"
    temporary_path = output_dir / "chunks.jsonl.tmp"

    counts = Counter()
    digest = sha256()

    try:
        with temporary_path.open("wb") as output:
            for record in inventory:
                ticker = record["ticker"]
                accession = record["accession_number"]

                raw_dir = raw_root / ticker / accession

                pages, sections = parse_document(raw_dir)
                chunks = chunk_document(
                    pages,
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                    max_table_tokens=max_table_tokens,
                )

                for index, chunk in enumerate(chunks):
                    if not chunk.content.strip():
                        raise ValueError("Empty chunk content.")

                    if not chunk.embedding_text.strip():
                        raise ValueError("Empty embedding text.")

                    content_hash = sha256(
                        chunk.embedding_text.encode("utf-8")
                    ).hexdigest()

                    identity = f"sec10k:{accession}:{index}:{content_hash}"

                    item = {
                        "chunk_id": str(uuid5(NAMESPACE_URL, identity)),
                        "ticker": ticker,
                        "company": record["company"],
                        "cik": str(record["cik"]),
                        "fiscal_year": record["fiscal_year"],
                        "report_date": record["report_date"],
                        "filing_date": record["filing_date"],
                        "accession_number": accession,
                        "source_url": record["source_url"],
                        "chunk_index": index,
                        "content": chunk.content,
                        "embedding_text": chunk.embedding_text,
                        "num_tokens": chunk.num_tokens,
                        "has_table": chunk.has_table,
                        "page_range": chunk.page_range,
                        "display_page_range": (chunk.display_page_range),
                        "element_ids": chunk.element_ids,
                    }

                    if has_sector:
                        item["sector"] = record["sector"]

                    line = (
                        json.dumps(
                            item,
                            ensure_ascii=False,
                            allow_nan=False,
                        )
                        + "\n"
                    ).encode("utf-8")

                    output.write(line)
                    digest.update(line)

                    counts["chunks"] += 1
                    counts["table_chunks"] += int(chunk.has_table)

                counts["filings"] += 1
                counts["pages"] += len(pages)
                counts["sections"] += len(sections)

                print(
                    f"{ticker} FY{record['fiscal_year']}: {len(chunks)} chunks",
                    flush=True,
                )

                del pages, sections, chunks

        temporary_path.replace(output_path)

    finally:
        temporary_path.unlink(missing_ok=True)

    metadata = {
        "schema_version": 2 if has_sector else 1,
        "format": "jsonl",
        "source_manifest_sha256": sha256(manifest_path.read_bytes()).hexdigest(),
        "parser": {
            "name": "sec2md",
            "version": version("sec2md"),
        },
        "chunking": {
            "strategy": "full_document",
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
            "max_table_tokens": max_table_tokens,
        },
        "counts": dict(counts),
        "sha256": digest.hexdigest(),
        "size_bytes": output_path.stat().st_size,
    }

    (output_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    return output_path
