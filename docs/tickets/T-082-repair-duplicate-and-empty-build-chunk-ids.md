# T-082 — Repair duplicate and empty build chunk IDs

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#91](https://github.com/tayo-boboa/boboalego/issues/91)
- **Parent:** T-081 / #90 (closed)
- **Depends on:** T-009, T-013
- **Spec:** 0002 §5–§6; T-081 follow-up
- **Related:** T-041 and T-013 ranking unchanged

## Goal

Make `scripts/index.py --rebuild` succeed by ensuring build-step chunk IDs are
unique and every indexed chunk has non-empty text, without changing retrieval
ranking, source files, or ontology content.

## Scope

- Disambiguate duplicate IDs from `build_step_chunks` (visual OCR regions that
  share a page/step) and `build_record_chunks` (text step records that share a
  record ID).
- Keep the first ID stable and suffix later collisions deterministically:
  `<base>#c02`, `<base>#c03`, and so on.
- Fall back to the record title when a build record has no OCR/caption text, so
  the index never receives an empty chunk.
- Default legacy link chunks missing `visibility`/`age_band` to `coach`/`all`
  so old snapshot records remain safely indexed.
- Add a deterministic repair helper for existing JSONL chunk files.
- Repair the existing `data/chunks` files and verify a full index rebuild.

## Acceptance criteria

- [x] Duplicate visual step regions receive unique chunk IDs with the first ID
      unchanged.
- [x] Duplicate text record IDs receive unique chunk IDs with the first ID
      unchanged.
- [x] Empty build-record text falls back to the record title.
- [x] Legacy chunks missing `visibility`/`age_band` index as `coach`/`all`.
- [x] The repair helper rewrites duplicate IDs deterministically across files.
- [x] The existing chunk corpus has zero duplicate IDs and zero empty texts.
- [x] `scripts/index.py --rebuild` completes successfully.
- [x] Tests, Ruff, and strict mypy pass.
- [x] No source document, manifest, ontology artifact, T-041 mechanic, or T-013
      ranking changes.

## Closeout evidence

- `src/bioglow/ingest/build_steps.py` adds `unique_chunk_ids`, `repair_chunk_ids`, duplicate disambiguation in `build_step_chunks`/`build_record_chunks`, and a title fallback for empty build text.
- `src/bioglow/retrieval.py` defaults legacy chunks missing `visibility`/`age_band` to `coach`/`all` in both Chroma metadata and FTS rows.
- `tests/test_build_steps.py` adds tests for visual duplicate steps, text duplicate record IDs, cross-file repair, and empty-text fallback.
- `tests/test_index.py` covers the legacy missing-field defaults.
- Existing `data/chunks` repair: 10 duplicate IDs disambiguated and 1 empty chunk filled with its title; 1,713 chunks, 1,713 unique IDs, 0 empty texts.
- `scripts/index.py --rebuild` completed: 1,713 chunks, vector=1,713, FTS=1,713.
- Spot check after rebuild: `XLR-002-U008#c01` remains first for “animal adaptations”; `XLR-002-U004#c01` first for “biodiversity escape room”.
- Full suite, Ruff, and strict mypy pass. No source, manifest, ontology, T-041, or T-013 artifact changed.

## Blocked by

- None.
