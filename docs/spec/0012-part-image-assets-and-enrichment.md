# 0012 — Part Image Assets and Display Enrichment

- **Status:** Approved; implementation issue [#43](https://github.com/tayo-boboa/boboalego/issues/43)
- **Version:** 1.0
- **Date:** 2026-12-04
- **Depends on:** 0002 §§4.2, 5 (page renders, crop metadata); 0011 BKS-03/BKS-08/BKS-10 (provenance, targeted enrichment, rebuild); 0007 §3/§11 (asset lifecycle); ADR-0008; ADR-0010
- **Related:** T-008, T-009, T-012, T-018, T-024, T-040, T-041
- **Research basis:** `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md`; `docs/research/2026-12-04-part-image-enrichment-spec-input.md`

## Problem Statement

The 277 part images for part cards, Build Mode, and Idea Lab come from `build-visual-2` pages 60–63. The uploaded 1024×1024 PNGs are soft upscales of 200 dpi crops; the native PDF rasters are the best source but are small: 46–933 px max dimension, median 125 px; 98 parts are under 100 px.

There is no contract for:

- which asset is canonical and how it is regenerated;
- what "higher DPI" means when the source is a fixed raster;
- which display variants exist, at what size, and how far they may be enlarged;
- how enrichment (resampling, sharpening, model super-resolution, catalogue replacement) is labelled and kept out of identification/colour decisions;
- how page assets behave when Build Mode zooms.

Without that contract, the product either shows soft images at large sizes or silently presents upscaled/generated pixels as source detail.

## Solution

Make the **native embedded raster** the single canonical part image. Derive all display variants from it with a documented quality ladder, store provenance and a quality flag per variant, and cap enlargement by use:

- **Identification/colour/QA** uses native or a ≤4× deterministic variant only.
- **Display** uses a Q2b (Lanczos + mild unsharp) `large_512` by default; `xl_1024` is optional/on demand.
- **Generated detail** (Q3 model super-resolution) is off by default, labelled `enriched`, and never used for identification.
- **Replacement sources** (licensed catalogue/manual photo) are allowed for the smallest parts with their own provenance.

Page assets follow the same truth: the 300 dpi render is the ceiling for scanned build pages; higher render DPI does not add step detail.

## Inputs, outputs, failure modes

| Kind | Item |
|---|---|
| Input | `LEGO-part-inventory.csv` (277 rows, element ID, quantity, page, original px) |
| Input | `build-visual-2.pdf` (embedded part rasters, pages 60–63) |
| Input | Options: target sizes, padding, Q3 on/off, rights record |
| Output | One canonical native asset per element ID + provenance |
| Output | Variant set (`thumb`, `card`, `detail`, `large_512`, `xl_1024`) + manifest |
| Output | Quality flags (`low_source_resolution`, `enlarged_beyond_4x`, `replaced_source`, `unavailable`) |
| Failure | No native match → `unavailable`, Q5 fallback, do not invent an image |
| Failure | Source max-dim <100 px → flag; cap display or use Q4/Q5 |
| Failure | CMYK/alpha/trim anomaly → `needs_review`; do not silently alter colour |
| Failure | Q3 changes geometry/colour → reject the variant; keep native |
| Failure | Rights missing for a replacement source → block Q4 |
| Failure | Variant deleted/corrupt → rebuild from source; source is unaffected |

## User Stories

1. As a child, I see a clean, large part image in a card without the image looking blurry or blocky.
2. As a child identifying a part, I am not shown a generated/enlarged image as if it were the real part.
3. As a coach, I can trace any asset to its source page, bbox, native pixels, and enrichment method.
4. As a developer, I can regenerate all variants deterministically from the source PDF and CSV.
5. As a team using an offline pack, I know which variants are included and can keep the pack within budget.
6. As the owner, I can decline model-based enhancement and still ship usable large part images.
7. As a reviewer, I can see which parts are below the source-resolution threshold and need a catalogue/manual replacement.

## Implementation Decisions

### 1. Canonical source

- Extract the embedded raster per part from `build-visual-2` inventory pages 60–63 using the validated native-extraction method (match CSV row to placed image rect, column-major; extract `xref`; CMYK→RGB; honour `smask`).
- One canonical source per `(project_id, element_id)`.
- Store `doc_id`, page, `bbox_pt`, `xpix`/`ypix`, `source_ppi`, extraction method, and `sha256`.
- The uploaded 1024×1024 set is **never** canonical and is not committed.

### 2. Pixel and DPI semantics

- `source_ppi = source_px / (placed_pt / 72)`. For this corpus it is **400 ppi** at the printed size.
- DPI is a placement density; a variant never "increases" source ppi.
- For screen, the requirement is `device_px = display_css_px × devicePixelRatio`; for print it is physical size × 300 dpi.
- `required_scale = device_px / source_px`.
- A 46 px source upscaled to 1024 px is still 46 px of real detail; UI copy must not call it higher resolution.

### 3. Quality ladder

| Level | Method | Adds detail? | Claim type | Use |
|---|---|---|---|---|
| Q0 | Native embedded raster | — | `source_stated` | canonical; identification; colour; QA |
| Q1 | Deterministic clean-up (crop/trim/pad, CMYK→sRGB, alpha) | No | `derived` | all variants |
| Q2 | Lanczos resample | No | `derived` | modest enlargement |
| Q2b | Lanczos + mild unsharp | No | `derived` | large display |
| Q3 | Model super-resolution | **Yes, plausible pixels** | `enriched` | display only; disabled by default |
| Q4 | Licensed catalogue / manual photo | New source | `source_stated` (new provenance) | smallest parts, if rights allow |
| Q5 | Silhouette / "ask coach" | — | `unverified` | no acceptable source |

### 4. Variant matrix and caps

| Variant | Target | Method | Use |
|---|---|---|---|
| `thumb` | 128 px max | Q1 + Q2 | icons/lists |
| `card` | 256 px max | Q1 + Q2 | part cards |
| `detail` | 512 px max, capped at 4× | Q1 + Q2 | identification/detail |
| `large_512` | 512 px | Q2b | default large display |
| `xl_1024` | 1024 px | Q2b | optional large display; on demand/offline |
| `print` | 300 dpi at physical size | Q0/Q1 | print up to 1.33× original size |

Caps:

- **4× linear** maximum for identification/colour/QA.
- **8× linear** maximum for an unlabelled display variant.
- Beyond 8× only as a labelled "large display, low source detail" variant; never identification.
- Q3 never for identification, colour matching, or QA.

### 5. Asset record

```json
{
  "asset_id": "part-image:306201",
  "project_id": "bioglow-core",
  "element_id": "306201",
  "source": {
    "doc_id": "build-visual-2", "page": 60,
    "bbox_pt": [49.17, 49.17, 57.45, 61.95],
    "xpix": 46, "ypix": 71, "source_ppi": 400,
    "method": "native_pdf_extract", "sha256": "…",
    "claim_type": "source_stated"
  },
  "variants": [
    {
      "variant": "large_512", "path": "…/large_512/306201.png",
      "target_px": 512, "output_px": 512, "scale": 7.21,
      "method": "lanczos+unsharp", "is_enriched": false,
      "claim_type": "derived", "quality": "enlarged_beyond_4x",
      "bytes": 123456, "sha256": "…"
    }
  ],
  "review_state": "source_stated"
}
```

Required variant fields: `variant`, `target_px`, `output_px`, `scale`, `method`, `is_enriched`, `claim_type`, `quality`, `bytes`, `sha256`.
`quality` values: `ok`, `low_source_resolution`, `enlarged_beyond_4x`, `replaced_source`, `unavailable`.

### 6. Deterministic processing

- Crop to the part bbox; exclude printed IDs, circled numbers, and page decorations unless part of the source image; record excluded overlays separately.
- Trim uniform background; pad to a square with **white** by default (transparent is an allowed alternative but must not be mixed).
- Convert CMYK→sRGB with a documented profile; no auto-white-balance that changes the part's colour.
- Honour `smask`; do not invent transparency.
- No sharpening in Q0/Q1; Q2b applies a fixed mild unsharp only when enlarging.
- Same `(pdf_hash, csv_hash, options)` → same bytes/hash.

### 7. Enrichment policy

- Q3 is **disabled by default**. If enabled, it is precomputed at ingest, stores model id/version/settings, is reviewed on a stratified sample, and is labelled in the UI as illustrative/not source detail.
- Q4 requires a rights record and a new provenance entry; it is preferred over Q3 for the 13 parts under 64 px.
- Q5 is the explicit fallback; do not silently enlarge beyond the cap.

### 8. Storage and lifecycle

- Native sources and variants live under gitignored `data/media/` and are regenerated from the source PDF/CSV.
- `large_512` is the default large variant (measured 36.8 MB for 277 parts).
- `xl_1024` is generated on demand or included in offline packs (measured 100.2 MB); do not ship it by default.
- Deleting an element removes its variants; the source asset and its provenance remain until the source is removed.
- No runtime enrichment or vision call on the asset path.

### 9. Page assets

- The T-008 300 dpi page render is the canonical Build Mode page asset.
- Step pages are ~300 ppi rasters; re-rendering at 600/1200 dpi does not add step detail.
- Build Mode zoom beyond ~2× is an enlargement and follows the same variant/label policy.

### 10. Rights

- Keep the source PDF rights record; derived native crops inherit it.
- Catalogue/manual replacements have their own licence/provenance.
- Do not commit the 95 MB uploaded upscale set or the generated 137 MB variant set.

## Testing Decisions

- Test at the asset and manifest boundaries, not private helpers.
- Use the real `LEGO-part-inventory.csv` + `build-visual-2.pdf` as fixtures for the 277/277 extraction test.
- Use a small synthetic fixture for CMYK/alpha/trim/pad edge cases.
- Assert deterministic hashes on a second run.
- Assert caps and flags per variant; assert no Q3 variant is reachable from identification/colour/QA.
- Assert the runtime path makes zero model/vision calls.
- Human review a stratified 30-part sample (10 small, 10 medium, 10 large) for studs, colour, silhouette; reject invented features.
- Measure `effective_ppi` at each UI size and report parts below the threshold.
- Confirm identification accuracy with and without `large_512` is not reduced.

## Acceptance Criteria

| ID | Criterion |
|---|---|
| PIA-01 | 277 native source assets exist, one per element ID, with page/bbox/native px/source ppi/hash; re-running yields identical hashes. |
| PIA-02 | Extraction is 277/277 with 0 dimension mismatches; no uploaded 1024 upscale is canonical. |
| PIA-03 | Every variant records target/output px, scale, method, `is_enriched`, `claim_type`, quality, bytes, hash. |
| PIA-04 | `thumb` (128), `card` (256), `detail` (512, 4× cap), `large_512`, and `xl_1024` are generated per the matrix. |
| PIA-05 | Identification/colour/QA never uses a variant above 4× or any Q3 variant. |
| PIA-06 | `source_ppi` is stored; no variant claims a higher ppi than the source. |
| PIA-07 | 13 parts <64 px and 98 parts <100 px are flagged `low_source_resolution`; UI shows a note or Q4/Q5 fallback. |
| PIA-08 | Q1 processing (crop/trim/pad/CMYK/alpha) is deterministic and covered by fixtures. |
| PIA-09 | Q2b `large_512` is the default large display; `xl_1024` is on demand/offline and flagged beyond 8×. |
| PIA-10 | Q3 is disabled by default; if enabled it is labelled and excluded from identification/colour/QA. |
| PIA-11 | Storage budgets hold: `large_512` ≤40 MB total; `xl_1024` ≤110 MB or on demand. |
| PIA-12 | No runtime enrichment/vision; all variants are precomputed and rebuildable. |
| PIA-13 | Page assets use the 300 dpi render; no high-dpi page render is claimed as more detail. |
| PIA-14 | Deletion removes variants without changing the source; rebuild restores them. |
| PIA-15 | A 30-part stratified review confirms native and Q1/Q2 preserve colour and silhouette; no invented features. |
| PIA-16 | Rights/provenance are recorded per source; catalogue/manual replacements have their own rights record. |

## Out of Scope

- 3-D reconstruction, build verification, or part geometry inference.
- Runtime vision, runtime super-resolution, or runtime catalogue lookup.
- Replacing the source PDF or inventing unprinted part images.
- Colour calibration for the whole inventory (separate concern).
- UI layout decisions beyond the variant names and caps.
- Committing the uploaded upscale set or the generated large variant set.

## Issue mapping (for `to-tickets`)

Use this map to create only what cannot merge. The new issue **#43** is a child of T-009; everything else is merged into existing issues.

| Work item | Existing issue | Action |
|---|---|---|
| Native extraction + variant pipeline (Q0–Q2b, manifest, caps, tests) | [#9](https://github.com/tayo-boboa/boboalego/issues/9) T-009 | **Created [#43](https://github.com/tayo-boboa/boboalego/issues/43)** ("Part image assets and display variants"), child of #9. Waiting on #9; not `ready-for-agent` until #9 closes or the dependency is waived. |
| `asset_id` + variant refs on the part concept | [#40](https://github.com/tayo-boboa/boboalego/issues/40) T-040 | **Merge**: add the asset reference and provenance link to the part concept/occurrence schema. |
| Low-res/missing/enriched asset checks in the QA gate | [#12](https://github.com/tayo-boboa/boboalego/issues/12) T-012 | **Merge**: add PIA-07/PIA-09/PIA-15 checks to the ingestion QA gate. |
| Offline pack inclusion and size budget | [#18](https://github.com/tayo-boboa/boboalego/issues/18) T-018 | **Merge**: add `large_512` default, `xl_1024` optional, and the PIA-11 budget. |
| Part cards / Idea Lab use of `large_512` | [#24](https://github.com/tayo-boboa/boboalego/issues/24) T-024 | **Merge**: add the asset dependency and the "no generated detail as fact" UI rule. |
| Game co-creation part chips | [#41](https://github.com/tayo-boboa/boboalego/issues/41) T-041 | **Merge**: add the asset reference; no pipeline work. |
| Page asset 300 dpi ceiling | [#8](https://github.com/tayo-boboa/boboalego/issues/8) T-008 / [#9](https://github.com/tayo-boboa/boboalego/issues/9) T-009 | **Merge**: add a note that higher render DPI is not more detail; no new work. |
| Q3 model enhancement | none | **Defer**; only open a separate issue if the owner explicitly accepts labelled generated detail. |
| Catalogue/manual photos for the 13 smallest parts | none | **Optional backlog issue**; not required for v1. |
| Colour calibration | none | **Separate issue**; cross-reference the vocabulary/ontology work. |

**Merge rule:** if an existing issue already has an acceptance list, append the relevant PIA criterion and the manifest/asset path; do not duplicate the pipeline. If an issue is closed, reopen only if the owner agrees.

**Merge comments posted (2026-12-04):** #9 (child link + page ceiling), #40 (asset refs), #12 (QA flags), #18 (offline budget), #24 (part cards), #41 (game chips). #8 is closed; its page-ceiling note is carried on #9.

### Created issue #43

- **GitHub:** [#43](https://github.com/tayo-boboa/boboalego/issues/43)
- **Status:** Todo; blocked by #9 per the board rule (native seams implemented; #9 QA pending). `ready-for-agent` is withheld until #9 closes or the owner waives the dependency.
- **Title:** T-043: Part image assets and display variants (child of T-009 / #9)
- **Parent:** #9 T-009
- **Spec:** 0012; 0002 §4.2/§5; 0011 BKS-03/BKS-08/BKS-10
- **Depends on:** T-009 native extraction seams; source CSV/PDF available
- **Estimate:** 1 day
- **Scope:** native part extraction, Q0–Q2b variants, manifest, caps/flags, deterministic tests, no runtime enrichment.
- **Acceptance:** PIA-01, PIA-02, PIA-03, PIA-04, PIA-05, PIA-06, PIA-08, PIA-09, PIA-11, PIA-12, PIA-14.
- **Out of scope:** Q3 model enhancement, catalogue/manual replacement, colour calibration, UI layout.
- **Deliverables:** `src/bioglow/assets/part_images.py` (or equivalent), `data/media/parts/{element_id}/{variant}.png` (gitignored), `_manifest.json`, tests, CLI hook.

### Merge snippets for existing issues

| Issue | Append to acceptance/scope |
|---|---|
| #40 T-040 | "Part concepts/occurrences expose `asset_id` and variant refs; provenance includes the source page/bbox and variant method." |
| #12 T-012 | "QA flags parts with `low_source_resolution`, missing variants, or Q3/enriched variants used on an identification path." |
| #18 T-018 | "Offline packs include `large_512` by default; `xl_1024` is optional and counted against the pack budget (PIA-11)." |
| #24 T-024 | "Part cards use `large_512`; generated/enriched details are never presented as source facts." |
| #41 T-041 | "Game part chips reference `asset_id`; no pipeline work." |
| #8 T-008 / #9 T-009 | "300 dpi page render is the ceiling; higher render DPI is not more step detail." |

## Open Items

Defaults below are chosen so tickets can start; changing them does not change the contract.

| Item | Default | Needed by |
|---|---|---|
| UI display sizes | `thumb` 128, `card` 256, `detail` 512 | T-024 / UI |
| Padding | white | implementation |
| `xl_1024` delivery | on demand / offline pack | T-018 |
| Q3 model enhancement | disabled in v1 | owner |
| Catalogue/manual replacement | optional backlog | owner |
| Final asset path naming | `data/media/parts/{element_id}/{variant}.png` | implementation |

## Further Notes

- Research evidence and measured comparisons: `docs/research/2026-12-04-part-image-enrichment-spec-input.md`.
- Native extraction method and 277/277 validation: `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md`.
- Part identity/affordance context: `docs/research/2026-12-04-part-vocabulary-and-ontology.md`; `docs/research/2026-12-04-thin-slice-lift-mechanism-spec-input.md`.
- Spec 0011 remains the build-step schema; this spec adds the part-image asset contract and proposes a BKS-14 note ("part image asset and enrichment provenance") rather than editing the approved 0011 body.
