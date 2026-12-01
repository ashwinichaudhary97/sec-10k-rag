# SEC-10K-RAG

An evidence-grounded financial research system for SEC 10-K filings
using hybrid retrieval, reranking, and XBRL-based financial reasoning.

## Status

Under active development.

## Setup

Requires Python 3.11 and uv.

Run `uv sync` to initialize the environment.

## Phase 1 validation

The ingestion foundation has been validated on 20 SEC 10-K
filings from Apple, Microsoft, JPMorgan Chase, Walmart, and
Exxon Mobil, covering fiscal years 2022-2025.

| Metric | Observed result |
| --- | ---: |
| Acquired and integrity-verified filings | 20/20 |
| Successfully parsed filings | 20/20 |
| Parsed pages | 2,855 |
| Extracted sections | 517 |
| Baseline chunks | 5,706 |
| Table-containing chunks | 2,771 |
| Empty embedding texts | 0 |
| XBRL statement extractions | 60/60 |
| Matching XBRL reporting periods | 20/20 |
| Financial statement rows | 5,137 |

SEC2MD provides native document parsing and table-aware
chunking. EdgarTools provides filing acquisition and
structured XBRL financial statement extraction.

Full-document chunking is retained because section extraction
can be incomplete for filings that use continuation pages
or cross-referenced financial sections.

These results establish ingestion and structural validation,
not retrieval accuracy or financial question-answering accuracy.

Next milestone: embedding model evaluation and hybrid retrieval.

## Package structure

```text
src/sec10k_rag/
??? __init__.py
??? acquisition.py
??? parsing.py
??? chunking.py
??? xbrl_extraction.py
??? ingestion.py
```

| Module | Responsibility |
| --- | --- |
| `acquisition.py` | Acquire SEC 10-K filings and source metadata using EdgarTools. |
| `parsing.py` | Load and verify local HTML, parse documents, and extract sections using SEC2MD. |
| `chunking.py` | Generate native SEC2MD chunks with configurable chunk size, overlap, and table token limits. |
| `xbrl_extraction.py` | Extract structured income statements, balance sheets, and cash flow statements using EdgarTools XBRL. |
| `ingestion.py` | Coordinate parsing and chunking and export a reproducible JSONL corpus. |

The narrative ingestion pipeline uses full-document chunking
to retain context across section boundaries. Structured XBRL
extraction is a separate processing path.

Embedding, vector indexing, retrieval, reranking, and answer
generation are not yet implemented.

## Development and quality checks

[![CI](https://github.com/ashwinichaudhary97/sec-10k-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/ashwinichaudhary97/sec-10k-rag/actions/workflows/ci.yml)

Install the locked development environment:

```powershell
uv sync --locked
```

Run the local quality checks:

```powershell
uv run --locked ruff check src tests
uv run --locked ruff format --check src tests
uv run --locked pytest -v
```

The automated test suite covers filing acquisition,
document integrity, native SEC2MD parsing and chunking,
financial table preservation, deterministic corpus export,
and XBRL extraction interfaces.

Tests use synthetic fixtures and mocked SEC responses.
They do not require credentials, downloaded filings,
GPU resources, or live SEC requests.

GitHub Actions runs linting, formatting checks, automated
tests, and Gitleaks secret scanning on pushes and pull requests.
