# T-006 - Embeddings, Chroma, and FTS5 index

- **Milestone:** M1
- **Status:** Done
- **GitHub issue:** [#6](https://github.com/tayo-boboa/boboalego/issues/6)
- **Depends on:** T-005
- **Spec:** 0002 §3, §6; 0006 §3; ADR-0002
- **Estimate:** 0.75 day

## Goal

Index chunks in Chroma and SQLite FTS5 with local embeddings.

## Scope

- fastembed bge-small-en-v1.5.
- Chroma collection bioglow_v1 with full metadata.
- SQLite FTS5 mirror with the same IDs.
- Idempotent upsert and rebuild command.

## Deliverables

- `src/bioglow/ingest/embed.py`
- `src/bioglow/retrieval.py (index side)`
- `tests/test_index.py`
- `scripts/index.py`

## Acceptance

- [x] Every chunk is present in both indexes.
- [x] Metadata filters work for session and visibility.
- [x] Rebuild produces the same IDs and count.
- [x] No duplicate vectors.

## Notes

### Seams (owner-approved)

Tested through `Index.build`, `Index.rebuild`, `Index.vector_search`,
`Index.fts_search`, and `Index.chunk_ids`. `IndexFilters` carries `session` and
`visibility` so callers never see Chroma `where` syntax. A deterministic
token-bucket fake embedder keeps index tests offline; the real
`FastEmbedEmbedder` has one env-gated integration test.

### Embedding adapter

- fastembed 0.9.1 addresses the model as `BAAI/bge-small-en-v1.5`; the adapter
  maps the spec name while `model_name` stays `bge-small-en-v1.5` in metadata.
- Verified with `BIOGLOW_REAL_EMBEDDINGS=1`: batches and single queries return
  384-dimensional vectors.
- Chunk cap is 512 tokens (owner decision) so the vector sees the whole chunk.
  Atomic tables/lists can still exceed it; they are never split.

### Index contract

- Chroma collection `bioglow_v1`, cosine space, IDs are `chunk_id`, documents
  are the chunk text. Metadata keeps every scalar spec field; `bbox` is stored
  as JSON text and `None` fields are omitted because Chroma rejects nulls. The
  JSONL export remains the full record.
- FTS5 table `chunk_fts` mirrors the same IDs plus `doc_id`, `session`,
  `visibility`, `approved`, and `age_band` as `UNINDEXED` filter columns.
- Free text is reduced to quoted alphanumeric terms joined with `OR`, so
  quotes, parentheses, and stray operators in a child's query cannot become
  FTS5 syntax.
- `rebuild` drops the collection and FTS table first, so stale chunks disappear;
  `rebuild([])` clears both indexes. `build` is an idempotent upsert.
- `chunk_ids()` fails if the two indexes drift; `duplicate_vectors` counts
  repeated embedding byte sequences.

### Verification

- `tests/test_index.py`: 7 tests pass, 1 real-model test skipped by default.
- Full suite and `ruff` pass; `mypy --strict` is clean for the new modules.
- Real corpus: 262 chunks, 262 vectors, 262 FTS rows, 0 duplicate vectors,
  262 shared IDs. Rebuild is repeatable.
- Sample retrieval: "canopy connections" and "biodiversity" return relevant
  session-guide and slide chunks from both paths; session/visibility filters
  exclude coach rows.
