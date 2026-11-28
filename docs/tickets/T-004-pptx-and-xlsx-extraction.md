# T-004 - PPTX and XLSX extraction

- **Milestone:** M1
- **Status:** Todo
- **GitHub issue:** [#4](https://github.com/tayo-boboa/boboalego/issues/4)
- **Depends on:** T-002
- **Spec:** 0002 §4.3, §4.4, §5; 0010
- **Estimate:** 0.5 day

## Goal

Extract slide text, notes, and workbook rows.

## Scope

- python-pptx: titles, bullets, notes, slide numbers.
- openpyxl read-only: sheet names, header rows, row records.
- Doc IDs per 0002 §2.1.
- Stable JSON output for the chunker.

## Deliverables

- `src/bioglow/ingest/pptx.py`
- `src/bioglow/ingest/xlsx.py`
- `tests/test_pptx_xlsx.py`

## Acceptance

- [ ] 11 decks and 152 slides are accounted for.
- [ ] The workbook's two sheets are extracted.
- [ ] Every slide carries a slide number and title.
- [ ] Rows repeat the header in normalized form.
