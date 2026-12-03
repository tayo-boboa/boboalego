# T-007 - Ingestion CLI and report

- **Milestone:** M1
- **Status:** Done
- **GitHub issue:** [#7](https://github.com/tayo-boboa/boboalego/issues/7)
- **Depends on:** T-006
- **Spec:** 0002 §3, §7, §8; ING-07..ING-09
- **Estimate:** 0.5 day

## Goal

Run ingestion in stages, resume failures, and produce a coach-readable report.

## Scope

- Stages: extract, chunk, embed, index, qa.
- Per-document status and resume.
- JSON report with counts, failures, and durations.
- Non-zero exit on failed gates.

## Deliverables

- `scripts/ingest.py`
- `src/bioglow/ingest/pipeline.py`
- `data/reports/ingest-*.json`

## Acceptance

- [x] All stages run from one command.
- [x] Failures are listed, not silently dropped.
- [x] Unchanged inputs are skipped.
- [x] Report is readable in the coach view.

## Notes

### Seams (owner-approved)

- `Pipeline.run(stages, documents, resume) -> RunReport` owns stage ordering,
  per-document status, failure isolation, counts, and QA gates.
- `RunReport.to_dict()` plus `data/reports/ingest-{timestamp}.json` is the
  coach-readable artifact.
- `run_cli(argv, settings, embedder) -> int` backs `scripts/ingest.py` and
  returns a non-zero exit only for real failures or failed gates.
- `chunk_all(..., doc_ids=...)` chunks a subset while deduplicating against the
  chunk files of unselected documents, so `--doc` matches a full run.
- `Index.build/rebuild(..., embeddings=...)` consumes vectors from the embed
  stage instead of embedding twice.

### Stage contract

- Stages run in fixed order `extract → chunk → embed → index → qa`; `--stage all`
  expands to all five, and comma-separated subsets are accepted.
- Idempotency keys: `sha256` for extract, `+ chunker_version` for chunk,
  `+ embedding_model` for embed/index. Per-document status lives in
  `data/raw/{doc_id}/status.json`; global index status in `data/status/` and the
  digest-keyed vector cache in `data/cache/` (all gitignored).
- Unchanged inputs are skipped on any rerun; `--resume` is the explicit
  continue/retry form and behaves the same because the keys already skip work.
- A failing document is recorded as a `Failure` and the rest continue; the run
  status is `partial` unless every attempted stage failed, then `failed`.
- Manifest accounting: 18 extractable documents, 2 scanned deferred to
  T-008/T-009, 11 videos deferred to T-011, 1 duplicate alias skipped. The
  canonical override keeps `index-page` and skips `multimedia-connections`.

### QA gates

- Enforced now: `coverage`, `locators`, `rights`, `empty`, `duplicate_text`,
  `index_sync`. A `False` gate makes the command exit non-zero.
- Reported but `pending` until M2/T-012: `chunk_count` (1,000–2,000 after build
  steps/links/video), `ocr_flags` (T-008), `failed_links` (T-010). Pending gates
  never fail a run.

### Verification

- `tests/test_pipeline.py`: 7 tests cover one-command stages, no-op rerun,
  per-document failure isolation and resume, `--doc` filtering, gate failure
  exit code, CLI success/bad input, and manifest accounting.
- Full suite and `ruff` pass; `mypy --strict` is clean for `pipeline.py`,
  `retrieval.py`, and `chunk.py`.
- Real corpus: `python scripts/ingest.py --stage all --report` →
  `ingest ok: 262 chunks, 262 vectors, 0 failures`
  (`data/reports/ingest-20261203T154514Z.json`). Counts: 32 manifest files,
  18 documents, 262 chunks/vectors/FTS rows, 0 duplicate vectors, 14 skipped.
  Enforced gates pass; `chunk_count`, `ocr_flags`, and `failed_links` are
  pending as designed.
- Real no-op rerun (`ingest-20261203T154831Z.json`): extract, chunk, embed, and
  index all report `skipped`; qa stays `ok`; status `ok`; zero failures.
