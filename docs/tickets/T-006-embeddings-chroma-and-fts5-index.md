# T-006 - Embeddings, Chroma, and FTS5 index

- **Milestone:** M1
- **Status:** Todo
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

## Acceptance

- [ ] Every chunk is present in both indexes.
- [ ] Metadata filters work for session and visibility.
- [ ] Rebuild produces the same IDs and count.
- [ ] No duplicate vectors.
