# T-041 step image pipeline

- **Status:** Accepted data pipeline. Adds build artifacts and page-image crops; no UI.
- **Date:** 2026-12-08
- **Ticket:** [#92 T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](https://github.com/tayo-boboa/boboalego/blob/main/docs/adr/0015-buildplan-object.md)

## 1. Scope

The build surface shows a child one picture per assembly step, not a whole
instruction page. This document describes the three-stage pipeline that turns
the cleared building-instruction PDFs into per-step images:

1. render every build page to `page-N.png`;
2. index each page as a step, reference, or section, and resolve its image;
3. split each step page into one crop per authored step.

It also records the correction that reopened this work: the builds previously
listed as having no page images do ship images inside their PDFs.

## 2. The missing-images correction

An earlier inventory treated the following ten builds as having no page images:

`animal-alarm`, `car-launcher`, `catapult`, `cooling-fan`, `crazy-floors`,
`detecting-motion`, `flashing-snail`, `go-cart`, `grabber`, `treehouse-camp`.

The premise was wrong. Each of those sources ships a building-instruction PDF
whose pages are page-sized raster images. The example that settled it,
`animal-alarm-building-instruction-session3.pdf`, is 28 pages, each
`559 × 419 pt`, and every page embeds two or three images. Rendering it at
150 dpi produces a complete, child-facing instruction set.

`scripts/render_build_page_images.py` now renders every registered build that
has a source PDF but no page PNGs. Its first run rendered **232 pages across
the ten builds** into `data/media/supplement-builds/<build_id>/` and wrote
`data/ontology/build-page-media.json` with the size and sha256 of every page.
The remaining 32 builds already had images and were skipped; no source PDF is
missing.

Two of those builds (`catapult`, `crazy-floors`) had zero page records even
though their PDFs were present. Their guides use the heading
`## Page N (printed page M) — …`; the page-heading parser now accepts the
printed-page clause. The page artifact gained 42 records (18 + 24), taking the
corpus from 978 to 1020 pages. No registry, part, availability, or
substitution row changed.

## 3. Page index

`data/ontology/build-step-page-index.json` is built by
`scripts/build_step_page_index.py` from the page artifact and the registry. It
changes no source data.

Each build records `media_dir`, `page_count`, `step_count`, `sub_builds`,
`pages`, and `steps`. Each page records:

| Field | Meaning |
|---|---|
| `page` | The page number whose `page-N.png` is used. |
| `printed_page` | The printed page number from the guide. |
| `record_id` | Source record, e.g. `catapult#p016`. |
| `kind` | `step`, `reference`, or `section`. |
| `sub_build` | Leading code such as `A1`, `C3`, `D6`. |
| `source_steps` | Step numbers named on the page, in order. |
| `method` | How the numbers were found: `range`, `named`, `field`, `none`. |
| `ordinal` | Position among step pages. |
| `title` | Page heading. |
| `media_dir`, `image` | Resolved image directory and file. |

### 3.1 Parsing rules

- Substeps are removed first, so `Step 25, substeps 4-5` is one step.
- A range needs an explicit `Steps N-M` phrase and yields every number.
- Otherwise named `Step N` phrases win, then the page record's `step` field.
- A page that names steps is a `step` page.
- Covers, finished-model overviews, back covers, and demonstration pages are
  `reference` pages.
- A leading sub-build code that differs from the current one is a `section`.
- A page under an existing code with no number is its own unnumbered step.
- Anything left is `needs_review`; the current corpus has none.

### 3.2 Numbering and image resolution

A record page number and `provenance.pdf_page` are not always equal:

- most standalone guides number PDF pages and record pages the same;
- the book sources use printed pages 15+, 33+, 40–66 while the rendered files
  are named by PDF page 1+;
- the simple-machines additions (`catapult`, `crazy-floors`) have record pages
  15+/33+ and PNGs named 1+/1+;
- `bobsled` has PNGs named by book page 40–66 while `pdf_page` is 1–27.

The index therefore compares both candidate sets against the page numbers that
actually exist in the media directory and uses whichever numbering covers the
files better. This keeps resolution data-driven instead of hard-coded per
build.

Every page in the index resolves to an image: 1020 page records over 999
distinct `page-N.png` files (a few records share a page image).

Current index shape:

| Metric | Value |
|---|---|
| Builds | 42 |
| Pages | 1020 |
| Steps | 1062 |
| Step pages | 975 |
| Reference pages | 38 |
| Section pages | 7 |
| Pages holding more than one step | 97 |
| Steps spanning more than one page | 23 |
| Pages in the review queue | 0 |

Step identity is `(build_id, sub_build, step)`; a numbered step key is
`<sub_build>:<number>`, an unnumbered step key is `<sub_build>:u<ordinal>`.
A step that spans pages carries every page in `pages`.

## 4. Rendered pages

`python scripts/render_build_page_images.py` renders with
`bioglow.ingest.ocr_worker.render_pages` at 150 dpi, matching the existing
corpus. It is idempotent: a build with a `page-1.png` is skipped unless
`--force` is passed.

`data/ontology/build-page-media.json` records each rendered build, its source
PDF, media directory, dpi, page count, and per-page path, pixel size, and
sha256. Later runs merge with earlier records so the manifest always covers
every rendered source.

The publication manifest picks the new page images up automatically. Page
images rose from 782 to 1014 files.

## 5. Step crops

`data/ontology/build-step-crops.json` is built by
`scripts/build_step_crops.py` from the page index. It writes one crop per step
page panel to `data/media/supplement-steps/<build_id>/`.

### 5.1 Preparation

Before any split:

1. **Corner marks.** Small isolated ink blobs in the bottom outer corners are
   erased component by component. Model parts that reach the corner are larger
   than the area/width/height limits and survive.
2. **Header banner.** A solid full-width brand strip across the top (up to 20 %
   of height, rows at least 60 % ink, at least 2 % of height) is cleared. A
   narrow requirement strip does not qualify.
3. **Content box.** The 1.5 % page border and the bottom 10 % footer are
   ignored; the box is the ink bounding box with a small pad.

### 5.2 Splitting a spread

A landscape page (`width / height >= 1.15`) with a full-height empty vertical
band whose centre lies in the middle 36–64 % of the width is treated as a
two-page spread. Its binding gutter is split first, then each half is cut into
step bands.

Most step layouts start with a pale-blue requirement strip. The swatch
`(177, 214, 243)` is stable across the book sources, so it anchors the bands:

- rows covered 5–65 % by the swatch, at least 1.2 % of page height, form a
  strip; the upper bound keeps a pale-blue page background from qualifying;
- each band runs from its strip top to the next strip top, with a 1 % margin;
- each band's x-range is the ink column run that overlaps its strip, so a
  bleed image from the previous step at the outer page edge is excluded;
- if one half has no strip but does have content, it becomes one band, which
  covers finishing cutaways such as weightlifter step 28;
- if the strip counts do not account for the expected steps, the generic
  splitter handles the page.

On the book spreads this turns a 2×2 layout into reading order: left page top
to bottom, then right page top to bottom.

### 5.3 Generic split

Elsewhere the page is cut recursively at the widest empty row or column band.
The background colour is the mode of the 3-pixel border ring, so coloured
layouts work as well as white ones. A gap needs 98 % empty coverage and a thin
line across it (up to 0.6 % of the long side) is bridged, which handles book
gutters and rules.

Each cut allocates the expected panels across the two sides by area, clamped by
the number of natural leaves on each side. That capacity clamp is what lets a
page with one small panel and two large ones allocate 1 / 2 instead of slicing
through a step.

### 5.4 Naming and manifest

A crop is named by its step, not by its panel index:

- numbered: `sNN-pPPP.png`, prefixed with the sub-build when one exists;
- unnumbered: `oNNN-pPPP.png`;
- example: `A1-s01-p002.png`.

A step that spans pages yields one crop per page under the same step id.

Each manifest row records `build_id`, `step_id`, `step_key`, `step_number`,
`sub_build`, `ordinal`, `page`, `printed_page`, `record_id`, panel position,
panels expected, crop path, bounding box, pixel size, sha256, and status.

Current crop shape:

| Metric | Value |
|---|---|
| Builds | 42 |
| Step pages processed | 975 |
| Crops written | 1085 |
| Steps covered | 1062 |
| Split mismatches | 0 |
| Review queue | 0 |

The 1085 crops exceed the 1062 steps because 23 steps span pages.

## 6. Determinism and review

The pipeline only reads cleared artifacts and rendered pages. Every step is
deterministic: the same page and expected count produce the same crops. A page
that does not split into the expected panel count, or whose steps do not
resolve in the index, goes to the manifest's `review_queue` rather than being
silently dropped. Both queues are currently empty.

## 7. Commands

Run in order after a source or page-record change:

```bash
python scripts/render_build_page_images.py
python scripts/build_step_page_index.py
python scripts/build_step_crops.py --force
```

`--force` rewrites crops; without it existing crops are left in place. Pass
`--limit N` to the crop builder to sample the first N builds.

All three scripts depend on `pillow` and `numpy`, both already pinned in
`requirements.lock`; `pymupdf` renders the PDFs.
