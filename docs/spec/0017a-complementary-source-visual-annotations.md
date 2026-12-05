# 0017A — Complementary-Source Page, Text-Layer, and Visual Annotations

- **Status:** Owner-directed addendum to 0017, 2026-12-05.
- **Version:** 0.1
- **Date:** 2026-12-05
- **Depends on:** 0017; T-071 source register; T-076 populated families/units.
- **Related:** T-068/T-069 (ELR extraction and visual-description pattern);
  T-051 visual regions; T-041, T-013 (unchanged).
- **Scope:** the nine reviewed snapshots in
  `complementary-learning-source-register.json`.

## 1. Why this addendum exists

Spec 0017 deliberately deferred OCR, visual-layer extraction, and visual review of
the six complementary sources. The owner has now asked for the same page/text/
image/visual-annotation treatment used for the ELR corpus, applied to the new
complementary-source snapshots. This addendum adds that layer without changing
0017's registers, approvals, release rules, or requirement IDs.

## 2. Owner decisions

| Decision | Value |
|---|---|
| Annotation scope | All nine complementary snapshots, including the seven HTML snapshots and two PDF snapshots. |
| HTML treatment | Print each HTML snapshot to paginated PDF through the installed Edge browser so it receives the same page, text-layer, and image treatment as a PDF. |
| Derived text | Full derived text is stored in the committed annotation artifact for all nine snapshots. This is an explicit owner decision for this annotation layer only. |
| Source/media storage | Source bytes, HTML responses, prepared PDFs, page renders, and extracted image assets stay in the git-ignored private cache (`data/cache/complementary/`). No source file or image is committed. |
| Review state | Every visual description remains `needs_review`; the owner decision covers text storage, not visual approval. |
| Approval | No source family, snapshot, unit, or child-facing release is approved by this layer. |

## 3. Artifact and identifiers

Artifact: `data/ontology/complementary-page-annotations.json`

IDs:

- Page layer: `XLR-###-S###-p###` written as `XLR-###-S###` + `#p###`.
- Image asset: `<layer_id>#img##`.
- Visual description: `<layer_id>#desc`.
- Region: `<layer_id>#r###`.

Each snapshot record retains the register's `snapshot_id`, `source_id`,
`media_type`, `content_hash`, and `storage`, plus the prepared PDF path/hash and
page count.

Each page layer records its page locator, page render path/hash, native or OCR
text method, full derived text, and text blocks/spans in PDF points.

Each image asset records its page box, normalized box, pixel size, page-area
fraction, image hash, media type, and private-cache path. Assets are filtered to
visible raster images of at least 80x60 pixels and 0.5% of the page area.

Each visual description records the layer, page image hash/path/locator, a short
visible-fact description, visible elements, `method=visual_review`, and review
state. Each region records the description, layer, optional asset ID and asset
hash, label, page box, normalized box, page image hash, and page locator.
Regions are keyed by image hash as well as position so rebuilding does not
silently re-point a description at a different image.

## 4. Text and OCR rules

- Native PDF text is preferred. Blocks and spans retain PDF-point bounding boxes.
- OCR runs only when native text is below the existing 20-character threshold.
- OCR uses the existing `normalize_page` pipeline and retains block/span
  confidence.
- Text boxes are clamped to the page rectangle; the text is not changed.
- Full derived text is committed only because the owner explicitly approved it
  for this annotation layer. Redistribution and adaptation remain unchanged.

## 5. Rights and storage

- `docs/source/` is not touched.
- `data/manifest.json` is not touched.
- Private cache is not committed.
- No source or unit approval is granted.
- The artifact records the owner decision, the private-cache policy, and the
  absence of source/unit approval and manifest mutation.

## 6. Determinism and limitations

- Canonical output uses sorted IDs and keys and does not include retrieval
  timestamps or volatile HTTP headers.
- Loading makes no network call.
- HTML page counts and prepared-PDF hashes depend on the installed Edge/
  Playwright rendering environment; the artifact records the prepared hash so a
  changed render is visible.
- HTML images loaded lazily or rendered as CSS backgrounds may appear in the
  page render but not as separately extracted raster assets. The page render
  remains the authoritative image layer for those pages.
- Visual descriptions are conservative visible-fact statements, not curriculum
  alignment, audience review, or child-facing release.

## 7. First populated result

- 9 snapshots, 141 page layers, 161 image assets.
- 140 native-text layers, 0 OCR layers, 1 blank page explicitly omitted
  (`XLR-004-S002#p006`).
- 48 visual descriptions and 103 region boxes.
- All descriptions remain `needs_review`.
