# T-043 - Part image assets and display variants

- **Milestone:** M2
- **Status:** In Progress (owner waived the dependency gate for scoped image-asset work; #9 QA remains pending)
- **GitHub issue:** [#43](https://github.com/tayo-boboa/boboalego/issues/43)
- **Depends on:** T-009
- **Spec:** 0012; 0002 §4.2, §5; 0011 BKS-03/BKS-08/BKS-10
- **Estimate:** 1 day

## Goal

Add the part-image asset pipeline for the 277 inventory parts (Book 2 inventory pages 60–63) and the display variants needed by part cards, Build Mode, and Idea Lab. Implement the contract in `docs/spec/0012-part-image-assets-and-enrichment.md`.

## Scope

- Extract the native embedded raster per element ID from `build-visual-2.pdf` pages 60–63 (CSV row → placed image rect, column-major; extract `xref`; CMYK→sRGB; honour `smask`).
- Keep one canonical source per `(project_id, element_id)` with doc/page/bbox/native px/source ppi/hash.
- Generate deterministic variants: `thumb` 128, `card` 256, `detail` 512 (4× identification cap), `large_512` (Lanczos + mild unsharp), `xl_1024` on demand/offline.
- Write a manifest with target/output px, scale, method, `is_enriched`, `claim_type`, quality, bytes, hash.
- Enforce 4× max for identification/colour/QA; 8× max for unlabelled display; beyond 8× only labelled; no Q3/model enhancement by default.
- Flag `low_source_resolution` (<100 px) and `enlarged_beyond_4x`; use native for identification/colour/QA.
- No runtime enrichment or vision; variants are prebuilt/rebuildable.

## Deliverables

- `src/bioglow/assets/part_images.py` (or equivalent)
- `data/media/parts/{element_id}/{variant}.png` (gitignored)
- `data/media/parts/_manifest.json`
- Tests for extraction, variants, caps/flags, determinism, and the no-runtime-enrichment path
- CLI/ingest hook

## Acceptance

- [x] PIA-01: 277 native source assets, one per element ID, with page/bbox/native px/source ppi/hash; re-running yields identical hashes.
- [x] PIA-02: 277/277 extraction with 0 dimension mismatches; the uploaded 1024 upscales are never canonical.
- [x] PIA-03: every variant records target/output px, scale, method, `is_enriched`, claim type, quality, bytes, hash.
- [x] PIA-04: `thumb` (128), `card` (256), `detail` (512, 4× cap), `large_512`, and `xl_1024` are generated per the matrix.
- [x] PIA-05: identification/colour/QA never uses a variant above 4× or any Q3 variant.
- [x] PIA-06: `source_ppi` is stored; no variant claims a higher ppi than the source.
- [x] PIA-07: parts <100 px are flagged `low_source_resolution`; display consumers receive a label flag when enlargement exceeds 8×.
- [x] PIA-08: Q1 processing (crop/trim/pad/CMYK/alpha) is deterministic and covered by fixtures.
- [x] PIA-09: `large_512` is the default large display; `xl_1024` is optional/on demand and flagged beyond 8×.
- [x] PIA-11: storage budgets hold (`large_512` ≤40 MB total; `xl_1024` ≤110 MB or on demand).
- [x] PIA-12: no runtime enrichment/vision; all variants are precomputed and rebuildable.
- [x] PIA-14: deletion removes variants without changing the source; rebuild restores them.

## Notes

- Spec 0012; research basis: `docs/research/2026-12-04-part-image-enrichment-spec-input.md` and `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md`.
- Child of T-009; reuse the native extraction seams and Build Mode asset path.
- Out of scope: Q3 model enhancement, catalogue/manual replacement for the 13 smallest parts, colour calibration, UI layout.
- Merge comments on #40, #12, #18, #24, #41, and #9 carry the cross-issue acceptance hooks.
- **TDD verification:** 8 focused tests; full suite 133 passed / 1 skipped. Ruff and strict mypy pass.
- **Real corpus:** 277 parts / 761 pieces; native 400 ppi throughout; `large_512` 36.84 MB; optional `xl_1024` 100.30 MB; 141 XL variants >8× and all 141 require a display label.
