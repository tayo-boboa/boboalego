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

- `detect_steps(page) -> list[StepRegion]` — pure. Standalone integers 1–99
  near the left/top margin (or circled ①–⑳ anywhere) become step markers; a
  region spans from its marker to the block before the next marker. `Book N`
  and `Bag N` are captured page-wide. No marker → one `step=None` region.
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

### Status

Host side and captioner adapters are complete and tested against synthetic
T-008 fixtures with an injected fake captioner (21 tests; full suite green;
`ruff` and `mypy --strict` clean). The real 128-page run depends on (1) the
T-008 OCR JSONs and (2) one vision key (OpenAI primary or Gemini fallback).

### Vision keys

Exactly one of `OPENAI_API_KEY` or `GEMINI_API_KEY` is needed for the real
caption pass; no GHL, tunnel, or STT/TTS key is required. T-009 uses the same
provider switch (`BIOGLOW_LLM_PROVIDER`) as generation.
