# T-010 - Link snapshot and approval queue

- **Milestone:** M2
- **Status:** Done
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
- `scripts/links.py`
- `data/raw/links/index.jsonl`, `data/raw/links/links.jsonl`, and `data/raw/links/snapshots/*`
- `data/chunks/link-*.jsonl`

## Acceptance

- [x] Every URL has a recorded status.
- [x] YouTube and book-retail links are skipped.
- [x] Unapproved links are excluded from coach and kid retrieval.
- [x] Approved links are coach-only; kid retrieval never exposes links (SAF-C5).
- [x] Approval flips visibility without re-ingesting.

## Closeout evidence

- Current index PDF yields 143 link annotations and 99 unique canonical URLs, not the earlier 107 estimate.
- Real snapshot run:
  - 64 permitted links attempted,
  - 56 snapshotted with HTML/readable text and retrieval date,
  - 8 failed with recorded HTTP/robots reasons,
  - 34 YouTube links and 1 mailto link skipped.
- `scripts/links.py extract|snapshot|list|approve|reject` provides the approval queue.
- `visible_links(..., role="kid")` always returns no links; coach visibility requires `approved=True`.
- `set_link_approval` rewrites the link chunks' `approved` flag without fetching again.
- Ingestion report `failed_links` now reads the link-status JSONL instead of reporting "not implemented".
- Tests cover safelinks decoding, tracking cleanup, skip rules, dedupe, PDF link extraction, snapshots, robots disallow, HTTP status/text capture, approval without refetch, and CLI approval.
