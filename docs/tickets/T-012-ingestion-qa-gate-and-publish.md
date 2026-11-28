# T-012 - Ingestion QA gate and publish

- **Milestone:** M2
- **Status:** Todo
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

- [ ] All QA thresholds from 0002 §7 are enforced.
- [ ] Failed gates block publish.
- [ ] Report lists flagged pages and failed links.
- [ ] A clean run publishes atomically.
