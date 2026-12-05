# T-069 — Add reviewed visual descriptions for extracted page layers

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#75](https://github.com/tayo-boboa/boboalego/issues/75)
- **Parent:** T-062 / #68
- **Depends on:** T-068 / #74 extraction report; T-063 / #70 source register
- **Spec:** 0016; ELR-03..ELR-05, ELR-08
- **Related:** T-051 visual regions; T-056 visual context; T-066 semantic activities

## Goal

Add concise, precise visual descriptions for extracted page layers that have no
OCR text, without treating visual review as OCR or inferring curriculum meaning.

## Scope

- Review the six text-missing layers in the T-068 extraction report that contain
  visible content.
- Record the two blank pages as intentionally omitted, not as descriptions.
- Store a short description and a small list of visible elements per described
  layer.
- Retain image hash, source/page locator, extraction layer ID, and
  `method=visual_review`.
- Keep descriptions `needs_review` until owner review; approval does not imply
  BIOGLOW alignment, outcome, or child-facing release.
- Keep the blank-page omission visible through an explicit summary field.
- Do not modify `ocr_text`, source files, the extraction report, or existing
  semantic artifacts.

## Acceptance criteria

- [x] Every reviewed text-missing extraction layer has exactly one visual
      description.
- [x] Each record retains layer ID, source ID, image hash/path, and page locator.
- [x] Descriptions contain a short factual summary and visible-element list.
- [x] The two blank pages are explicitly omitted and counted, not guessed.
- [x] `method` is `visual_review`; no OCR-derived text is copied.
- [x] Owner review is recorded; all six descriptions are `reviewed` with owner,
      date, scope, and statement. No curriculum alignment is claimed.
- [x] Loader rejects unknown layers, hash mismatches, duplicates, missing
      locators, OCR-derived descriptions, or alignment leaks.
- [x] Rebuilds are deterministic and leave the extraction report/source files
      unchanged.

## Closeout evidence

- `data/ontology/extended-learning-visual-descriptions.json` holds six descriptions for the text-missing layers that contain visible content. The eight text-missing layers and the two omitted blank IDs (`ELR-053#p003`, `ELR-053#p004`) are recorded in the summary.
- Each record retains layer ID, source ID, image path/hash, exact page locator, short description, visible elements, `method=visual_review`, and `review_state=reviewed`.
- The artifact records owner approval with reviewer, date `2026-12-05`, scope, and statement. Approval covers the six descriptions only; curriculum alignment, audience fit, and child-facing release remain separate decisions.
- Descriptions were produced from direct visual inspection of the rendered page images, not from OCR. `ocr_text` and the extraction report were not modified.
- ELR-053 pages 3 and 4 were found blank and are intentionally omitted rather than described. The omission is explicit and cannot be silently dropped.
- `src/bioglow/visual_descriptions.py` provides deterministic build/load/write seams and rejects unknown layers, hash/locator mismatches, missing descriptions, descriptions for intentionally omitted blanks, OCR/curriculum leakage, review-state drift, and missing approval evidence.
- `tests/test_visual_descriptions.py` — 10 tests covering reviewed-layer coverage, image evidence, owner approval, explicit blank omission, unknown/duplicate layers, hash/locator mismatch, OCR/alignment leaks, review-state/approval drift, deterministic rebuild, and deterministic writes.
- Full suite, Ruff, and strict mypy pass. No source, manifest, extraction, T-013, T-041, or T-066 artifact was modified.

## Blocked by

- None for annotation; child-facing use or curriculum alignment still requires
  coach/content-owner review.
