# T-005 - Layout-aware chunker and metadata

- **Milestone:** M1
- **Status:** Done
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
- `scripts/chunk.py`

## Acceptance

- [x] 100% of chunks have a locator and rights status.
- [x] Chunk IDs follow the documented formats.
- [x] Re-running unchanged input is byte-identical.
- [x] Duplicate chunk text is under 1%.

## Notes

### Seams

Tested through `chunk_pdf`, `chunk_pptx`, `chunk_xlsx`, `chunk_all`, and
`count_tokens`. Fixtures are small hand-built records; the real corpus was
also run end to end.

### Token counting (owner decision)

The bge-small tokenizer is vendored at
`src/bioglow/assets/bge-small-en-v1.5/tokenizer.json` and used for every
512/500-token limit, so chunk boundaries do not depend on a model download or
tokenizer version. `tokenizers` is now a direct dependency.

**Embedding-window decision:** bge-small-en-v1.5 truncates embeddings at 512
tokens. The owner chose to lower the chunk cap from 800 to 512 so the vector
index sees the whole chunk; spec 0002, ADR-0003, and the design record were
updated to match. Atomic tables/lists and merged short sections can still
exceed 512 (8 of 262 chunks do); they are never split.

### Chunking rules

- Text PDF: structural headings start sections. Font-size false positives
  (single letters, `HAVE`, `FUN`, whole sentences) stay in the body.
- Prose packs to 512 tokens with a 100-token block overlap. Sections under 50
  tokens merge into the previous chunk (or the next chunk when first).
- Tables and lists are atomic. They are grouped with neighbours up to the
  limit but never split; an atomic block larger than 512 is emitted whole.
- PPTX: one chunk per slide; oversized slides split on bullet boundaries;
  notes stay on the last chunk. Legal/trademark boilerplate slides are
  dropped.
- XLSX: one chunk per non-empty row, using the record's existing
  `workbook#rNNN` ID and repeating the generated header in `text`.
- `row` and `sheet` are emitted alongside the spec §6 fields because QA
  accepts a row locator and the workbook needs both.

### Corpus assembly

`chunk_all` canonicalizes `source_path` through `data/manifest.json` (T-004
emitted bare PPTX filenames) and skips exact duplicate chunk text after
normalization, keeping the first occurrence. Skipped counts appear in the
summary. This is what keeps the duplicate gate at 0%, not a silent loss of
unique content.

### Verification

- `tests/test_chunk.py`: 12 tests pass.
- Real corpus: 18 extracted documents, 262 chunks.
- Locator and rights status: 100%.
- Duplicate chunk text: 0%.
- Reruns produce an identical SHA-256 over all JSONL files.
- Chunk IDs: 100% match the §5 formats (`#pNNN#cNN`, `#sNN#cNN`, `#rNNN`).
- Eight chunks exceed 512 tokens (three exceed 800: 988, 845, 849) because
  they are atomic tables/lists or merged short sections; T-009 replaces the
  build-step path with step-level records.

The full-corpus 1,000-2,000 chunk gate belongs to T-012 and will be met once
build steps (T-009), links (T-010), and video transcripts (T-011) are added;
PDF/PPTX/XLSX alone produce 262.

### Verification tooling

After Windows Application Control was disabled, the full suite passes (36
tests), including the previously blocked PyMuPDF table test. `mypy --strict`
and `ruff` are clean on the chunker.
