# T-003 - PDF text extraction

- **Milestone:** M1
- **Status:** In Progress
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

- [ ] All six canonical unique text PDFs produce page records; the duplicate alias is recorded as skipped.
- [ ] Every record carries page number and bbox.
- [ ] Headers/footers are removed consistently.
- [ ] Source files are unchanged.

## Notes

Excludes the two scanned build books (T-008/T-009).
