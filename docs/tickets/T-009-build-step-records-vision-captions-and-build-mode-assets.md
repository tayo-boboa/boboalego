# T-009 - Build step records, vision captions, and Build Mode assets

- **Milestone:** M2
- **Status:** Todo
- **GitHub issue:** [#9](https://github.com/tayo-boboa/boboalego/issues/9)
- **Depends on:** T-008, T-005
- **Spec:** 0002 §4.2, §5; 0010 §8; FR-20
- **Estimate:** 1.5 days

## Goal

Convert scanned pages into step-level, captioned build records.

## Scope

- Step-number and Book/Bag detection.
- Crop step regions with adjacent diagrams.
- Vision caption per step; no invented parts.
- Merge OCR and caption; store bbox and crop path.
- Flag low-confidence pages.

## Deliverables

- `src/bioglow/ingest/build_steps.py`
- `data/media/build/{doc_id}/page-*.png`
- `data/chunks/build-visual-*.jsonl`

## Acceptance

- [ ] Step detection >= 90% on the 10-page sample.
- [ ] 100% of steps have a caption.
- [ ] Every record has page, step, bbox, and crop path.
- [ ] Low-confidence pages are listed.
