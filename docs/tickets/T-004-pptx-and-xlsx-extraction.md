# T-004 - PPTX and XLSX extraction

- **Milestone:** M1
- **Status:** Done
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
- `data/raw/{doc_id}/slides.json`
- `data/raw/{doc_id}/sheets.json`

## Acceptance

- [x] 11 decks and 152 slides are accounted for.
- [x] The workbook's two sheets are extracted.
- [x] Every slide carries a slide number and title.
- [x] Rows repeat the header in normalized form.

## Notes

### Seams

`extract_pptx`, `extract_all_pptx`, `extract_xlsx`, and `extract_all_xlsx`.
Chunking and token splitting stay in T-005.

### Slide title fallback (owner-approved)

No deck uses a real title placeholder, so the title is chosen in this order:

1. The first non-empty paragraph of the first text frame.
2. On slide 1 only, join that frame's paragraphs with ` | `
   (for example `SESSION 1 | Canopy Connections`).
3. If the slide has no text at all, `{deck_title} — slide {n}`, where
   `deck_title` is the last segment of the slide-1 title (the intro deck's
   three textless slides become `INTRODUCTION — slide 2..4`).

The remaining paragraphs of the text frames become `bullets`, preserving shape
order. Notes are taken verbatim from the notes slide.

### Workbook header policy (owner-approved)

Neither sheet has a conventional header row: `Onboarding` row 1 is itself data
and `Sheet2` row 1 is a lone section title. Column A is treated as the row
label and a generated header (`section`, `item 1`, …) is stored on every
non-empty row and repeated as a `key: value` prefix in `text`, so no source
cell is dropped. Blank rows are skipped; the source row number is preserved.

### Artifacts

- `data/raw/{doc_id}/slides.json` and `records.jsonl` per deck
  (record IDs `slides-4#s07`).
- `data/raw/workbook/sheets.json` and `records.jsonl` (record IDs
  `workbook#r001`…, sheet name and source row number per record).
- `records.jsonl` is byte-identical across runs; `extracted_at` lives only in
  the raw JSON.

Excludes videos, links, and the scanned build books (T-008/T-009).
