# T-010 - Link snapshot and approval queue

- **Milestone:** M2
- **Status:** Todo
- **GitHub issue:** [#10](https://github.com/tayo-boboa/boboalego/issues/10)
- **Depends on:** T-002, T-005
- **Spec:** 0002 §4.6; 0004 §2; FR-21
- **Estimate:** 1 day

## Goal

Capture permitted index links as approved-gated snapshots.

## Scope

- Extract 107 URLs; decode tracking wrappers.
- Canonicalize, dedupe, skip YouTube and book retail.
- Respect robots.txt; rate limit; 15 s timeout.
- Snapshot HTML and readable text with retrieval date.
- Insert pending; approve or reject via CLI.

## Deliverables

- `src/bioglow/ingest/links.py`
- `data/raw/links/*.html`
- `data/chunks/link-*.jsonl`

## Acceptance

- [ ] Every URL has a recorded status.
- [ ] YouTube and book-retail links are skipped.
- [ ] Unapproved links are excluded from kid retrieval.
- [ ] Approval flips visibility without re-ingesting.
