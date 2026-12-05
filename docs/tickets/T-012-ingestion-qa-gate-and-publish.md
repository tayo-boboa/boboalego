# T-012 - Ingestion QA gate and publish

- **Milestone:** M2
- **Status:** Done — all §7 QA gates enforced; publish blocked by failed gates
- **GitHub issue:** [#12](https://github.com/tayo-boboa/boboalego/issues/12)
- **Depends on:** T-007, T-009, T-010, T-011
- **Spec:** 0002 §7; ING-01..ING-12; 0008 §4
- **Estimate:** 0.75 day

## Goal

Enforce ingestion thresholds and gate publication.

## Scope

- Manifest reconciliation and chunk coverage.
- OCR confidence and step-detection sample.
- Duplicate and empty-chunk checks.
- Link status and approval checks.
- Block publish on failed gates.

## Deliverables

- `src/bioglow/ingest/qa.py`
- `data/reports/ingest-*.json`

## Acceptance

- [x] All QA thresholds from 0002 §7 are enforced.
- [x] Failed gates block publish.
- [x] Report lists flagged pages and failed links.
- [x] A clean run publishes atomically.

## Link schema/taxonomy gate

- `src/bioglow/ingest/qa.py` validates every link record and link chunk before publish.
- Required link record fields: identity, canonical URL, domain class, page/bbox, section, status, approval/review state, chunk ID.
- Required link chunk fields include coach-only visibility, schema version, link status/domain/taxonomy, retrieval date, section, and skip reason.
- Taxonomy enums:
  - status: `pending`, `approved`, `rejected`, `failed`, `skipped`
  - domain: `first`, `lego`, `youtube`, `book_retail`, `other`, `unsupported`
- Approved links are coach-only; any link chunk marked for kid visibility fails the approval gate.
- Missing/invalid schema or taxonomy fails `link_schema` or `link_taxonomy`.

## §7 gate closeout

- `src/bioglow/ingest/qa.py` now evaluates:
  - `manifest_reconciliation`: 32 unique files, one duplicate group, zero unclassified.
  - `chunk_coverage`, `citation_completeness`, `empty_chunks`, `duplicate_chunks`
    (<1% normalized), `chunk_count` (1,000–2,000), and `approval_state`.
  - `link_fetch` (every link has a recorded status), in addition to the existing
    link schema/taxonomy/approval gates and `failed_links`.
  - `ocr_confidence` (≥0.80 per page; flagged pages listed).
  - `step_detection` (latest T-040 evaluation report, precision/recall ≥0.90).
  - `build_provenance` (build-step page/step/chunk/source/review locators) and
    `build_uncertainty` (zero unsupported populated facts and full fact
    provenance).
  - `determinism` (chunk fingerprint matches the most recent prior QA report).
- The QA report records manifest/chunk statistics, failed links, flagged OCR
  pages, chunk fingerprint, and per-stage durations.
- `23` tests in `tests/test_ingestion_qa.py` cover every gate, the clean publish
  path, blocked publish, link taxonomy/approval, OCR, step/build evidence,
  determinism, and publish fingerprinting.

## Real-run evidence

- Current worktree run: `data/reports/ingest-qa-2026-12-05T15-00-00.json`
  (report directory is git-ignored).
- Publish is blocked by: `chunk_coverage`, `empty_chunks`, `duplicate_chunks`,
  `step_detection`, and `build_uncertainty`.
- The report records 1,650 chunks, 1 empty chunk, 7.03% duplicate normalized
  text, 12 manifest documents without chunks, and explicit step/build evidence
  gaps. No failed gate is silently dropped.

- `data/reports/ingest-qa-2026-12-04T22-35-35.json`
- 99 link records / 56 link chunks validated.
- `link_schema`: pass; `link_taxonomy`: pass; `link_approval`: pass.
- `failed_links`: fail with 8 recorded failures, so publish is blocked.
- 13 low-confidence OCR pages are listed.
- `scripts/ingest_qa.py --publish` writes the report and publishes only when all gates pass.

## Related part-image work (spec 0012 / #43)

- Flag `low_source_resolution`, missing variants, and any Q3/enriched variant used on an identification path (PIA-07/PIA-09/PIA-15).
