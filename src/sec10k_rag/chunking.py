"""Table-aware document chunking using SEC2MD."""

from sec2md import chunk_pages
from sec2md.chunker.chunk import Chunk
from sec2md.models import Page


def chunk_document(
    pages: list[Page],
    chunk_size: int = 512,
    chunk_overlap: int = 128,
    max_table_tokens: int = 2048,
) -> list[Chunk]:
    """Generate native SEC2MD chunks from parsed pages."""
    if not pages:
        raise ValueError("No pages available for chunking.")

    chunks = chunk_pages(
        pages,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        max_table_tokens=max_table_tokens,
    )

    if not chunks:
        raise RuntimeError("No generated chunks.")

    return chunks
