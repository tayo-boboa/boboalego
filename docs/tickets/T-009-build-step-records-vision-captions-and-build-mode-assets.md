# T-009 - Build step records, vision captions, and Build Mode assets

- **Milestone:** M2
- **Status:** In Progress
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

## Notes

### Seams (approved defaults)

- `detect_steps(page) -> list[StepRegion]` — pure. Step numbers are Paddle's
  `number` layout blocks in the page's lower corner, plus circled ①–⑳; footer
  page numbers and part counts are excluded. A region spans from its marker to
  the block before the next marker (header/footer blocks are dropped from the
  region). `Book N` and `Bag N` are captured page-wide. No marker → one
  `step=None` region.
- `crop_region(page_png, page, region, out_path)` — PIL crop; scales PDF
  points to pixels, pads, clamps to the page, writes `page-{n}-step-{s}.png`.
- `VisionCaptioner` protocol + `OpenAIVisionCaptioner` / `GeminiVisionCaptioner`
  / `FallbackCaptioner` / `build_captioner(settings)`. Fixed "do not invent"
  prompt, temperature 0. Same provider as generation (OpenAI primary, Gemini
  fallback); `BIOGLOW_VISION_MODEL` overrides the model.
- `merge_text(ocr, caption)` — `[OCR]` and `[VISION]` labels.
- `build_step_chunks(page, regions, captions, crop_paths)` — uses `_chunk`
  (extended with `step`/`crop_path`), IDs `{doc}#p{page:03d}-step{step:02d}`
  and `{doc}#p{page:03d}` for the page-level fallback.
- `run_document(...)` + `run_cli` / `scripts/build_steps.py` — reads T-008
  page JSONs, copies page PNGs to `data/media/build/{doc}/`, writes crops,
  `data/raw/{doc}/steps.json`, and `data/chunks/{doc}.jsonl`. Caption failures
  emit the placeholder and flag the page; low-confidence pages are listed.

### Real-data detection findings

The spec's "standalone integers 1–99 near the left/top margin" heuristic is
ambiguous on the real corpus: part-list pages print part counts ("1×", "2×",
a bare "2") that look identical to step numbers by position. Paddle's layout
model, however, reliably classifies step numbers with the `number` type in the
page's lower corner. `detect_steps` therefore trusts the `number` type (plus
circled numbers) and drops the plain-integer fallback — a documented deviation
from 0002 §4.2.3.

Measured over all 128 pages: **0 false positives, 0 step/page mismatches**.
build-visual-1 has 47 step pages and 17 part-list/cover pages (step=None);
build-visual-2 has 40 step pages and 24 part-list/cover pages. The step number
equals the page number throughout (one step per page).

### Status

All seams are implemented and tested (23 tests; full suite green; `ruff` and
`mypy --strict` clean). Step detection and cropping are verified end-to-end on
the real OCR data with an injected fake captioner. Remaining: (1) the 10-page
manual spot-check for step detection, and (2) the real vision-caption pass,
which needs one vision key.

### Vision keys

Exactly one of `OPENAI_API_KEY` or `GEMINI_API_KEY` is needed for the real
caption pass; no GHL, tunnel, or STT/TTS key is required. T-009 uses the same
provider switch (`BIOGLOW_LLM_PROVIDER`) as generation.
