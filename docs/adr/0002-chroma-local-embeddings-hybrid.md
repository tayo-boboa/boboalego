# ADR-0002: Chroma with local embeddings and hybrid lexical retrieval

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

The owner requires Chroma as the vector store. The corpus is small (roughly 1,200–1,600 chunks) and the host has no CUDA. Answer quality matters for children, but query latency and cost must stay low. Pure vector search misses exact curriculum terms such as session titles, vocabulary, and parts numbers.

## Decision

- Use Chroma in persistent local mode with a single collection, `bioglow_v1`.
- Generate embeddings locally with `bge-small-en-v1.5` through `fastembed` (ONNX, CPU).
- Maintain a parallel SQLite FTS5 BM25 index over the same chunks.
- Fuse vector and lexical results with reciprocal rank fusion.
- Apply metadata filters for session, age band, visibility, and rights status.
- Allow an optional CPU reranker on the top 20 candidates.

## Consequences

- Ingestion and retrieval run without network access and without embedding cost.
- Exact terms ("Canopy Connections", "biodiversity", "Book 2, Bag 4") remain retrievable through BM25.
- Two indexes must be kept consistent; both are rebuilt from the same normalized chunk records.
- `bge-small` is weaker than larger embedding models; reranking and structured metadata compensate.
- Chroma remains a single-process dependency; replacing it later is isolated behind a retrieval interface.
