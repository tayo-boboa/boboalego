# T-009 - Schema-first build-step records and Build Mode assets

- **Milestone:** M2
- **Status:** Done
- **GitHub issue:** [#9](https://github.com/tayo-boboa/boboalego/issues/9)
- **Depends on:** T-008, T-005
- **Spec:** 0002 §4.2, §5; 0010 §8; 0011; ADR-0010; FR-20
- **Estimate:** 1.5 days

## Goal

Convert the text and visual build instructions into source-located, typed
step records and Build Mode page/crop assets. Per-step prose vision captions
are superseded by the schema-first contract in spec 0011 / ADR-0010 and child
issue #40.

## Scope

- Step-number and Book/Bag detection, including word-level numerals within
  diagram image regions.
- Crop step regions with adjacent diagrams.
- Typed part concepts/occurrences, actions, and relations from source text.
- Preserve visual OCR evidence without inferring part facts from sparse
  diagram labels.
- No mandatory vision pass; any future visual observation is targeted and
  stored separately from source/OCR text.
- Store source locators, source hashes, bbox, and crop path.
- Flag low-confidence pages.

## Deliverables

- `src/bioglow/ingest/build_steps.py`
- `src/bioglow/ingest/step_records.py`
- `data/media/build/{doc_id}/page-*.png`
- `data/raw/{doc_id}/steps.json`
- `data/chunks/{doc_id}.jsonl`

## Acceptance

- [x] Step detection >= 90% on the reviewed 10-case sample.
- [x] Every detected visual step and page-level fallback has a stable build-record schema record, page, bbox, and crop path.
- [x] Source-stated part/action/relation facts carry provenance; unresolved references and unknown fields are marked for review.
- [x] Default CLI completes without a vision key and does not emit a caption placeholder.
- [x] Build chunks use deterministic verbalizations of typed facts and source OCR text.
- [x] Low-confidence pages are listed.

## Notes

### Seams (approved defaults)

- `detect_steps(page) -> list[StepRegion]` — pure. Step numbers use
  `figure_title`/circled markers and large standalone OCR word spans in image
  blocks; small part counts and page-number blocks are excluded. Multi-step
  image regions are split by marker order and position. `Book N` and `Bag N`
  are captured page-wide. No marker → one `step=None` region.
- `crop_region(page_png, page, region, out_path)` — PIL crop; scales PDF
  points to pixels, pads, clamps to the page, writes `page-{n}-step-{s}.png`.
- `parse_text_steps` / `parse_visual_page` produce source-located typed records
  with per-fact provenance, taxonomy IDs, and explicit review state.
- `build_record_chunks(records)` turns deterministic text into searchable
  chunks carrying source page, step, bbox, crop, hash, and build-schema version.
- `run_document(...)` + `run_cli` / `scripts/build_steps.py` — reads T-008 page
  JSONs, copies page PNGs to `data/media/build/{doc}/`, writes crops and typed
  step records/chunks, and parses the T-003 `build-text-1` records. The default
  path uses no vision model. Low-confidence pages are listed.

### Real-data detection findings

The original T-008 page schema preserved layout blocks but discarded OCR
word-level boxes. Number-block-only detection therefore missed multi-step
diagram pages whose digits are OCR'd inside `image` blocks. Manual inspection
confirmed this on visual Book 2 pages 4 (steps 1–4) and 40 (steps 6–7). OCR
page schema v2 now preserves word spans; `detect_steps` can use large standalone
numerals, while excluding small part-count labels and footer page numbers.

The earlier audit of 128 pages measured only recognized Paddle `number` blocks;
its zero false-positive result did not establish recall on multi-step image
panels. The updated 10-page manual QA and full-corpus span-aware audit remain
the acceptance evidence still to complete.

### Status

Schema-first extraction, word-span OCR, step crops, Build Mode assets, and
deterministic chunk writing are complete. The reviewed 10-case QA sample passes
EVA-04, including 1.00 step-marker precision/recall. The full-corpus build run
completed for both visual books, and every visual record carries a page, bbox,
and crop path. Vision captioning is not an acceptance gate; spec 0011 supersedes
the per-step caption requirement.

### Closeout evidence

- `data/reports/t009-closeout-eval.json`: EVA-04 passed; step detection 1.00/1.00.
- Book 1: 69 visual records, 0 missing bbox, 0 missing crop path.
- Book 2: 144 visual records, 0 missing bbox, 0 missing crop path.
- Chunk artifacts exist for both text and visual build books.
- Default CLI and no-vision-key behavior remain covered by the build-step tests.
- Part image assets and display variants are delivered by T-043; typed build
  records and the EVA-04 gate are delivered by T-040.

### Vision boundary

The default extraction and chunking path requires no vision key and emits no
per-step caption or placeholder. Any later visual observation must be
explicitly targeted, remain separate from OCR/source facts, and retain its crop
locator and review state.

### Run order

Page JSONs from before OCR schema v2 are deliberately rejected because they do
not preserve word-level boxes needed to distinguish diagram steps from page
numbers. Refresh OCR first (`python scripts/ocr.py --all`), then run
`python scripts/build_steps.py --all`. Neither command requires a vision key.

### Related child issues

- #40 — schema-first build-step records (caption requirement superseded; spec 0011).
- #43 — part image assets and display variants (spec 0012).
