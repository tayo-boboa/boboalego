# T-008 - PaddleOCR worker

- **Milestone:** M2
- **Status:** Todo
- **GitHub issue:** [#8](https://github.com/tayo-boboa/boboalego/issues/8)
- **Depends on:** T-002
- **Spec:** 0002 §4.2; ADR-0003; 0009 §2
- **Estimate:** 1 day

## Goal

Run PaddleOCR PP-StructureV3 in Docker for the 128 scanned pages.

## Scope

- Docker image with Python 3.11 and PaddleOCR.
- Render pages at 300 dpi.
- Layout blocks, OCR text, reading order, confidence.
- Output JSON per page.

## Deliverables

- `docker/ocr/Dockerfile`
- `src/bioglow/ingest/ocr_worker.py`
- `data/raw/build-visual-*/page-*.json`

## Acceptance

- [ ] 128 pages processed.
- [ ] Reading order and confidence are stored.
- [ ] Low-confidence pages are flagged.
- [ ] The worker runs without host Paddle installs.

## Notes

Requires Docker Desktop running.
