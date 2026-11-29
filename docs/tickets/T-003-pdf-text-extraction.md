# T-003 - PDF text extraction

- **Milestone:** M1
- **Status:** Done
- **GitHub issue:** [#3](https://github.com/tayo-boboa/boboalego/issues/3)
- **Depends on:** T-002
- **Spec:** 0002 §4.1, §5, §6; ING-01..ING-12
- **Estimate:** 0.5 day

## Goal

Extract page-structured text from the six canonical unique text-layer PDFs.

## Scope

- PyMuPDF page blocks with bounding boxes.
- Heading detection and repeated header/footer removal.
- Canonical doc IDs from 0002 §2.1.
- Table blocks flagged, not split.
- Emit raw page JSON and normalized records.

## Deliverables

- `src/bioglow/ingest/pdf.py`
- `tests/test_pdf.py`
- `data/raw/{doc_id}/pages.json`

## Acceptance

- [x] All six canonical unique text PDFs produce page records; the duplicate alias is recorded as skipped.
- [x] Every record carries page number and bbox.
- [x] Headers/footers are removed consistently.
- [x] Source files are unchanged.

## Notes

Excludes the two scanned build books (T-008/T-009).

Raw pages are written to `data/raw/{doc_id}/pages.json`; normalized block
records are written to `data/raw/{doc_id}/records.jsonl`; skipped sources are
recorded in `data/raw/skipped.json`. The duplicate `multimedia-connections`
alias points at the canonical `index-page`, and both scanned build books are
recorded as deferred to T-008/T-009.
