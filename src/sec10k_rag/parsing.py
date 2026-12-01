"""Load and parse SEC filings using SEC2MD."""

import json
from hashlib import sha256
from pathlib import Path

from sec2md import extract_sections, parse_filing
from sec2md.models import Page, Section


def load_document(raw_dir: Path) -> bytes:
    """Load source HTML and verify its integrity."""
    metadata = json.loads(
        (raw_dir / "metadata.json").read_text(
            encoding="utf-8"
        )
    )

    html = (raw_dir / "filing.html").read_bytes()

    if sha256(html).hexdigest() != metadata["sha256"]:
        raise RuntimeError(
            "Source HTML integrity check failed."
        )

    return html


def parse_document(
    raw_dir: Path,
) -> tuple[list[Page], list[Section]]:
    """Parse filing HTML and extract native sections."""
    html = load_document(raw_dir)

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

    if not sections:
        raise RuntimeError("No extracted sections.")

    return pages, sections
