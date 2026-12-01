"""Parse and chunk SEC filings using native SEC2MD APIs."""

import json
from hashlib import sha256
from pathlib import Path

from sec2md import chunk_pages, extract_sections, parse_filing
from sec2md.chunker.chunk import Chunk
from sec2md.models import Page, Section


def parse_document(
    raw_dir: Path,
    chunk_size: int = 512,
    chunk_overlap: int = 128,
    max_table_tokens: int = 2048,
) -> tuple[list[Page], list[Section], list[Chunk]]:
    """Return parsed pages, sections and retrieval chunks."""
    metadata = json.loads(
        (raw_dir / "metadata.json").read_text(encoding="utf-8")
    )

    html = (raw_dir / "filing.html").read_bytes()

    if sha256(html).hexdigest() != metadata["sha256"]:
        raise RuntimeError("Source HTML integrity check failed.")

    pages = parse_filing(
        html,
        include_elements=True,
        embed_images=False,
    )

    if not pages:
        raise RuntimeError("No parsed pages.")

    sections = extract_sections(
        pages,
        filing_type="10-K",
    )

    chunks = chunk_pages(
        pages,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        max_table_tokens=max_table_tokens,
    )

    if not sections or not chunks:
        raise RuntimeError("Empty sections or chunks.")

    return pages, sections, chunks
