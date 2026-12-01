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
