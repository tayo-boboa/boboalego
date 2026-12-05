# T-078 — Complementary page, text-layer, image, and visual annotations

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#85](https://github.com/tayo-boboa/boboalego/issues/85)
- **Parent:** T-070 / [#76](https://github.com/tayo-boboa/boboalego/issues/76)
- **Depends on:** T-071, T-076
- **Spec:** 0017A; 0017 CMP-08, CMP-14, CMP-17
- **Related:** T-068 / [#74](https://github.com/tayo-boboa/boboalego/issues/74) and T-069 / [#75](https://github.com/tayo-boboa/boboalego/issues/75) (pattern, not reopened); T-051 visual regions

## Goal

Apply the page/text-layer/image/visual-annotation pattern to the nine reviewed
complementary-source snapshots, including the seven HTML snapshots, without
committing source bytes or images and without approving any source or unit.

## Scope

- Print HTML snapshots to paginated PDFs in the private cache using the installed
  Edge browser (Playwright channel) with a browser user agent.
- Render every page to a private image layer with a stable locator and hash.
- Persist native text blocks/spans in PDF points; use OCR only for low-text
  pages.
- Extract visible raster image assets with page boxes, hashes, dimensions, and
  page-area fractions.
- Add conservative visual descriptions and region boxes for representative
  image-bearing pages.
- Record a blank print page as explicitly omitted rather than described.
- Keep every description `needs_review`; no source/unit approval, T-041 change,
  or T-013 change.

## Acceptance criteria

- [x] All nine snapshots and every rendered page are covered.
- [x] Page layers retain source/snapshot IDs, page locators, image hashes, and
  full derived text.
- [x] Native text blocks/spans retain PDF-point boxes; low-text pages use OCR.
- [x] Image assets retain page boxes, normalized boxes, hashes, dimensions, and
  private-cache paths.
- [x] Visual descriptions and regions are linked by layer, image hash, and
  optional asset hash; regions are stable under asset re-indexing.
- [x] The blank page is explicitly omitted and counted.
- [x] Source bytes and images remain in the git-ignored private cache; no source
  file, `data/manifest.json`, T-041, or T-013 artifact is changed.
- [x] Loader rejects snapshot/storage drift, unsafe paths, bad geometry,
  duplicate IDs, description leakage, and missing owner decisions.
- [x] Rebuild/load/write are deterministic; no network call at load.

## Closeout evidence

- `src/bioglow/complementary_annotations.py` provides build/load/write seams,
  private-cache page rendering, native/OCR text bounds, asset extraction,
  description/region linking, and validation.
- `src/bioglow/complementary_visual_seeds.py` holds 48 curated visible-fact
  descriptions and 103 region boxes, plus the explicit blank-page omission.
- `scripts/build_complementary_annotations.py` prepares HTML snapshots through
  Playwright/Edge, verifies the register hashes, and rebuilds the artifact.
- `data/ontology/complementary-page-annotations.json` — 9 snapshots, 141 pages,
  161 image assets, 48 descriptions, 103 regions.
  - XLR-001-S001: 7 pages
  - XLR-002-S001: 52 pages
  - XLR-003-S001: 2 pages
  - XLR-004-S001: 5 pages
  - XLR-004-S002: 6 pages (page 6 blank, explicitly omitted)
  - XLR-005-S001: 5 pages
  - XLR-005-S002: 5 pages
  - XLR-006-S001: 7 pages
  - XLR-006-S002: 52 pages
- `tests/test_complementary_annotations.py` adds 15 tests covering coverage,
  text bounds, assets, descriptions/regions, blank omission, storage policy,
  leak rejection, deterministic loads/writes, manifest preservation, and a
  fixture build with native text, OCR, and asset extraction.
- Full suite, Ruff, and strict mypy pass.

## Blocked by

- None for annotation. Visual approval, audience fit, curriculum alignment, and
  child-facing release remain separate owner/content-owner decisions.
