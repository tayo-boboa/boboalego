# T-068 — Extract OCR text and image layers for approved extended resources

- **Milestone:** M3
- **Status:** Done — native text, OCR, page-image layers, and explicit gaps generated
- **GitHub issue:** [#74](https://github.com/tayo-boboa/boboalego/issues/74)
- **Parent:** T-062 / #68
- **Depends on:** T-063 / #70 corrected source register; T-064 / #69 ontology contract; owner rights/safety approval
- **Rights/safety:** Approved by owner on 2026-12-05 for all 57 sources; content and audience review remain separate
- **Spec:** 0016; ELR-01..ELR-03, ELR-08, ELR-15
- **Related:** T-008 OCR worker; T-043 part image assets; T-051 visual regions; T-056 visual context

## Goal

Produce real extraction, OCR, and image-layer artifacts for approved extended
resources, with explicit provenance and review state. This is a processing
ticket; T-063 remains the governance registry and T-066 remains semantic-only.

## Progress

- `src/bioglow/extended_extraction.py` provides `build_extended_extraction`, `load_extended_extraction`, and deterministic `write_extended_extraction` seams.
- PDFs render full-page image layers with page/bbox locators and image hashes. Low-text pages use the injected OCR runner; native text is preferred.
- PPTX slide text and XLSX sheet text are extracted natively. Image layers for those formats remain explicitly `not_extracted` because no host renderer is available.
- OCR uses the existing `DockerOcrRunner` pipeline; when Docker/OCR is unavailable, low-text pages record `ocr_status=not_run` with a failure reason instead of fabricating text.
- Every layer remains `needs_review`; no visual meaning, BIOGLOW alignment, or child-facing release is inferred.
- No source file or `data/manifest.json` entry is modified.

## Scope

- Run native text extraction for approved sources that do not already have it.
- Run OCR only for scanned/image-only pages where native text is insufficient.
- Produce source-located image pages/crops/regions with stable locators and
  review state where the approved use requires them.
- Record per-source text, OCR, and image-layer outcomes, including failures,
  low-confidence pages, and unavailable content.
- Reuse the existing ingestion/OCR/visual pipelines rather than creating a
  parallel extractor. Do not add sources to `data/manifest.json` until the
  owner approves the source.
- Do not infer visual meaning or BIOGLOW alignment from OCR text.

## Acceptance criteria

- [x] Only owner-approved, rights-cleared sources are processed.
- [x] Every processed source records text-extraction, OCR, and image-layer
      outcome separately.
- [x] Native text is preferred; OCR runs only where justified and records page,
      confidence, method, and source hash.
- [x] Image pages/crops/regions have stable source locators and explicit
      review state; no visual observation is invented from OCR.
- [x] Failed, partial, low-confidence, and unavailable results remain visible.
- [x] Rebuilds are deterministic and never modify source files.
- [x] No source is auto-added to the manifest, approved, or released.
- [x] T-013 ranking, T-041 constraints, and T-066 semantic artifacts remain
      unchanged.

## Closeout evidence

- `data/ontology/extended-learning-extraction.json` — 57 approved sources, 1,032 layers: 1,007 native-text layers, 17 OCR layers, and 8 explicit missing-text layers.
- 794 PDF page images were rendered with hashes and page/bbox locators. The 7 XLSX and 2 PPTX sources have native text but image layers remain explicitly `not_extracted` because no host renderer is available.
- OCR used the existing `DockerOcrRunner`; 14 sources required OCR. All OCR results retain confidence and source/page context. Eight page layers returned no OCR blocks and remain explicitly text-missing.
- `bioglow-ocr:latest` and `bioglow-ocr:t040-qa` produced identical layer IDs, OCR text, confidences, and image hashes. The `latest` result was retained.
- `src/bioglow/extended_extraction.py` provides build/load/write seams and validates approved-source coverage, hashes, OCR/image status, locators, confidence, review state, and absence of visual interpretation.
- `scripts/build_extended_extraction.py` supports image selection and separate output/media paths; Docker mount paths are resolved to absolute paths.
- `tests/test_extended_extraction.py` — 9 tests covering native/OCR routing, image layers, missing OCR gaps, deterministic load/write, unapproved source rejection, visual-interpretation rejection, full-corpus coverage, and manifest preservation.
- Full suite, Ruff, and strict mypy pass. No source file, manifest entry, source approval, T-013 ranking, T-041 constraint, or T-066 artifact was changed.

## Blocked by

- T-063 and T-064 are complete.
- Owner rights/safety approval was received on 2026-12-05; content and audience review remain separate.
- Any manifest ingestion or downstream release requires separate owner approval.
