# T-005 - Layout-aware chunker and metadata

- **Milestone:** M1
- **Status:** Todo
- **GitHub issue:** [#5](https://github.com/tayo-boboa/boboalego/issues/5)
- **Depends on:** T-003, T-004
- **Spec:** 0002 §5, §6; ADR-0003
- **Estimate:** 1 day

## Goal

Turn normalized records into deterministic, cited chunks.

## Scope

- Per-source chunkers with the parameters in 0002 §5.
- Chunk ID formats and metadata schema.
- No split tables, lists, or build steps.
- Deterministic output across runs.

## Deliverables

- `src/bioglow/ingest/chunk.py`
- `tests/test_chunk.py`
- `data/chunks/{doc_id}.jsonl`

## Acceptance

- [ ] 100% of chunks have a locator and rights status.
- [ ] Chunk IDs follow the documented formats.
- [ ] Re-running unchanged input is byte-identical.
- [ ] Duplicate chunk text is under 1%.

## Notes

Build-step chunking arrives in T-009.
