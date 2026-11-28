# T-007 - Ingestion CLI and report

- **Milestone:** M1
- **Status:** Todo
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

- [ ] All stages run from one command.
- [ ] Failures are listed, not silently dropped.
- [ ] Unchanged inputs are skipped.
- [ ] Report is readable in the coach view.
