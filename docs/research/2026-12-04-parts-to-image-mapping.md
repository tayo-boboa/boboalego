# Parts-to-image mapping for the text build instructions

**Research date:** 2026-12-04  
**Question:** Can the typed part occurrences parsed from `build-text-1` be linked or matched to their corresponding image — the whole step page, the per-step crop, or the specific diagram/callout for a single part?

> **Citation note:** `src/bioglow/ingest/build_steps.py` and `src/bioglow/ingest/ocr_worker.py` have uncommitted working-tree changes. Unless stated otherwise, line citations for those two files refer to HEAD `54c9a66` ("taxonomy review", 2026-12-04). `src/bioglow/ingest/step_records.py` is unmodified at HEAD. The `data/` corpus is untracked locally; it is used here as evidence from the real source files, not as a committed artifact.

## Finding

**Partially. A credible step-level join exists in the corpus, but the committed code does not implement it; a per-part/callout join does not exist.**

The text and visual Book 1 describe the same 63-step build. Manual inspection of the rendered `build-visual-1` pages shows printed step labels 1–63, with bag dividers at pages 2, 25 and 53, a final assembly page at 63, and a credits/parts page at 64. The text steps have exactly the same bag ranges: bag 1 = steps 1–22, bag 2 = 23–54, bag 3 = 55–63 (`data/raw/build-text-1/pages.json`, page 2 summary; `parse_text_steps` output). Spot checks match exactly:

- Text step 1 = a green 16×16 plate plus a red 2×2 brick (`build-text-1#p002-step01.1/.2`) = `build-visual-1` page 3, printed step 1 (`data/raw/build-visual-1/page-3.png`).
- Text step 35 = a green 2×3 plate plus a brown 1×4×2 ornate fence panel = page 38, printed step 35. Text steps 36/37 name the brown 1×10 plate and green 1×1 round brick; page 38 prints those as steps 36/37 (`page-38.png`).
- Text step 21 = brown/light-brown 1×1 quarter-circle tiles plus tan 2×2 macaroni tiles = page 23, printed step 21 (`page-23.png`).

But the committed visual record's `step` is not that printed label. `detect_steps` treats a Paddle `number` block in the lower page band (0.70–0.96 of page height) as the step marker (`build_steps.py:66-85`, HEAD). In this corpus that block is the **page number**: page 3 has `number` "3" at y≈0.90 and footer "…indd 3", while the printed step is 1 (`data/raw/build-visual-1/page-3.json`). Page 15 gets `step=15` but prints step 13; page 23 gets `step=23` but prints step 21; page 38 gets `step=38` but contains steps 35–37. Seventeen of 64 visual-1 pages get `step=None`. Consequently a join on `step` today produces wrong pairs, and text records never receive a `crop_path` at all (`step_records.py:561-575`; `extract_build_records` only concatenates records, `step_records.py:707-751`).

At the part/callout level there is no support: no callout or thumbnail segmentation, no part-image matching, and OCR part counts are garbled (examples below). `build-visual-2` is a different build ("BK2"; page 2 title says "FIRST LEGO League 45833 + 45345", page 3 opens bag 4, page 4 prints steps 1–2 and page 40 prints steps 6–7), so it must not be joined to `build-text-1` by step number.

**Verdict:** yes for "part → the page/crop of the step that uses it", after adding the missing page→printed-step map; no for "part → its specific callout or diagram thumbnail" with the committed code.

## What the code supports

- **The schema has the seam.** `StepRecord` carries `page`, `step`, `substep`, `bag`, `group`, `bbox`, `crop_path`, `parts`, `actions`, `relations` (`step_records.py:94-112`). Per-fact `FactEvidence` also has `page`, `text_span`, `bbox` and `crop_path` (`step_records.py:35-42`). So both a step-level image reference and a future part-level image reference have a place to live.
- **Text parsing produces rich facts but no image link.** `parse_text_steps` parses `data/raw/build-text-1/pages.json` into 109 records over 63 distinct steps, with 193 part occurrences, bag ranges 1/2/3 = 47/47/15 records, and group ranges 1–9 (`step_records.py:494-643`; measured with the parser). It never sets `crop_path`; every part's evidence is the step body's union bbox and the sentence text span (`step_records.py:534-557`), not a part-specific box. `uses_part` relations are emitted for every extracted part (`step_records.py:576-600`), including parts mentioned only as placement anchors.
- **Visual parsing produces page-level records with crops.** `parse_visual_page` calls `detect_steps`, then stores `page`, `step`, `bbox` and one `crop_path` per detected region (`step_records.py:646-704`). It deliberately refuses to infer typed part facts from sparse diagram OCR (`step_records.py:679-687`).
- **Detection is one marker per page.** HEAD `detect_steps` returns one `StepRegion` per lower-band `number` block, or one page-level `step=None` region if there is no marker (`build_steps.py:178-230`). There is no multi-step splitting in the committed code. `crop_region` scales PDF points to rendered pixels and writes a padded PNG (`build_steps.py:147-175`, HEAD); `run_document` writes the page PNG and `page-{n}-step-{s}.png` crops (`build_steps.py:543-611`, HEAD).
- **The merge step does not link.** `extract_build_records` combines text and visual records into one sorted list, but the optional `crop_paths` lookup is keyed only by visual `record_id`; text records stay unchanged (`step_records.py:707-751`). There is no cross-document field, relation, or table joining a text step to a visual step.
- **Chunks carry one crop path.** `build_record_chunks` puts `record.crop_path` into chunk metadata (`build_steps.py:441-470`, HEAD), and `chunk._chunk` accepts a single `crop_path` (`chunk.py:108-150`). A text chunk therefore cannot point to a visual crop unless the text record is enriched or a separate link record is emitted.
- **Spec intent is ahead of implementation.** Spec 0011 requires every populated fact/relation to carry a text span or diagram bbox/crop and review state (`docs/spec/0011-build-step-knowledge-schema.md:78-90`; acceptance BKS-03 at `:139`), and requires source-located records and queries (`:133-146`). Spec 0002 §4.2 says to union the step block with adjacent diagram blocks into one crop (`docs/spec/0002-ingestion-spec.md:77-90`), and the build chunk should carry source text, typed facts, provenance, bbox and crop path (`:129-151`). The committed code unions all content blocks, not a step block and its adjacent diagrams.

## Granularity analysis

| Granularity | What "corresponding image" means | Committed code support | Real-data feasibility | Evidence |
|---|---|---|---|---|
| **A. Whole step page** | A text step maps to the full rendered page for that step (Build Mode fallback) | Infrastructure exists: page PNG is copied to `data/media/build/{doc}/`, and the record has `page`/`crop_path`. No text→visual link exists. | **High** with a page→printed-step map. The corpus has a clean 1:1 63-step alignment; every text step has a page. | `build_steps.py:543-611`; `data/raw/build-visual-1/page-3.png`, `page-38.png`; `data/raw/build-text-1/pages.json` |
| **B. Step region/crop** | A crop around one step's callout plus its assembly diagram | Partial: one crop per detected region, but detection is one marker per page. No multi-step split. The bbox is the union of all content blocks, not a tight step unit. | **Medium.** For one-step pages, page crop ≈ step crop. On multi-step pages 38/39/40 (and visual-2 pages 4/40) there is no split. | HEAD `build_steps.py:178-230`, `:147-175`; measured mean crop bbox ≈ 58% of page area on visual-1 |
| **C. Specific diagram/callout for a single part** | A text part occurrence points to its thumbnail in the callout box, or to the arrow/placement target in the assembly diagram | **None.** No callout detection, no thumbnail segmentation, no part-image matching, no association between `PartOccurrence` and an image region. | **Low** without new vision/layout work. Callout boxes are visually regular but contain 1–3+ thumbnails; text part lists are over-inclusive and OCR counts are noisy. | `page-3.json` image block text `"8 1X 1"` merges step 1 and count 1×; `page-38.json` image block text `"oocccccooo 2× 36 OO の 2× 37 90 YOOO"` |

### Visual-1 structure (manual reconstruction)

This table explains why the join is feasible but not a simple `page == step`. It was reconstructed by reading the page PNGs and cross-checked against the text bag ranges; it is **not** a committed artifact.

| `build-visual-1` pages | Contents | Printed steps | Text equivalent |
|---|---|---|---|
| 1 | cover | — | — |
| 2 | bag 1 divider | — | bag 1 |
| 3–24 | one step per page | 1–22 | bag 1, steps 1–22 |
| 25 | bag 2 divider | — | bag 2 |
| 26–37 | one step per page | 23–34 | bag 2, steps 23–34 |
| 38 | three steps on one page | 35, 36, 37 | bag 2, steps 35–37 |
| 39 | three steps on one page | 38, 39, 40 | bag 2, steps 38–40 |
| 40 | two steps on one page | 41, 42 | bag 2, steps 41–42 |
| 41–52 | one step per page | 43–54 | bag 2, steps 43–54 |
| 53 | bag 3 divider | — | bag 3 |
| 54–62 | one step per page | 55–63 | bag 3, steps 55–63 |
| 63 | final assembly | — | — |
| 64 | credits/parts glossary | — | — |

The structure is internally consistent: 22 bag-1 steps + (12 + 3 + 3 + 2 + 12) bag-2 steps + 9 bag-3 steps = 63. The text bag ranges are exactly 1–22, 23–54 and 55–63 (measured from `parse_text_steps`). Bag markers are visual icons, not OCR text, so this alignment is a strong validation signal rather than a code-derived key.

## Available joins

| Key | Text side (`build-text-1`) | Visual side (`build-visual-1`) | Usable today? |
|---|---|---|---|
| `step` | 1–63, stable; substeps 1.1, 1.2, … | HEAD produces the lower-corner **page number** (2–64) or `None` | **No.** Wrong pairs: text step 1 ↔ visual page 3 record `step=3`; text step 35 ↔ page 38 record `step=38`. |
| `page` | text PDF pages 2–9 | visual PDF pages 1–64 | **No.** Different documents and pagination. |
| `bag` | 1/2/3 with ranges 1–22, 23–54, 55–63 | No OCR text: 0 pages contain `Bag N`; dividers are images | **No direct join.** Derivable from step ranges once the step map exists; dividers at p2/p25/p53 corroborate. |
| `group` | 1–9 with clean step ranges (e.g., group 5 = 23–30, group 8 = 55–61) | No equivalent | **No.** Text-only grouping. |
| `book` | `None` for all 109 records (text has no "Book N" header) | `None` (OCR finds no "Book N") | **No.** |
| `doc_id` / `record_id` | `build-text-1#pNNN-stepSS[.sub]` | `build-visual-1#pNNN-stepSS` | **No.** Different `doc_id` and ID scheme. |
| `bbox` | PDF points on 612×792 text pages | PDF points on 623×566 visual pages; converted to pixels only within the visual page | **No cross-document join.** Within a visual page, `crop_region` correctly scales points→pixels. |
| **Step order / printed step label** | 1–63 | Printed labels 1–63 (manual reconstruction) | **Yes, after recovery.** This is the practical key, but it is not stored by the committed code. |
| **Text step ↔ visual step** | 1–63 | 1–63 | **Yes at step level** once the visual side is keyed by printed label; 109 text records collapse to 63 visual steps (substeps share a page). |
| Colour/count | 193 part occurrences; 93 have no colour; counts are sometimes 1 when the source says "each of the two" | Callout thumbnails with counts; OCR counts frequently garbled | **Weak validation only.** Not a reliable primary key. |

Concrete mismatches that make a naive `step` join unsafe:

- `page-3.json`: `number` block "3" at `[566.96, 508.59, 573.2, 516.51]` (y≈0.90), footer `"45833_BI_BK1_V29_V39.indd 3"`; printed step is 1. HEAD produces `build-visual-1#p003-step03`, not a step-1 record.
- `page-38.json`: `number` block "38" at `[48, 508, 61, 517]`; the page actually contains printed steps 35, 36 and 37. HEAD produces one record with `step=38`.
- `page-39.json` and `page-40.json`: no lower-band `number` block, so HEAD produces `step=None` pages; they contain steps 38–40 and 41–42.
- `page-23.json`: `vision_footnote` "21" at `[68, 104, 94, 125]`, while the lower-corner `number` is "23"; printed step is 21.
- `page-46.json`: the lower-corner number "46" is in the footer strip (y≈0.98), so HEAD excludes it and produces `step=None`; the printed step is 48.
- Bag dividers p2, p25, p53 and final page p63 each have a lower-corner page number, so HEAD treats them as "steps" even though they are not step pages.

A read-only run of HEAD `detect_steps` on the local visual-1 JSONs produced a marker on 47/64 pages and `step=None` on 17/64. Even the 47 are page-number labels, not printed step labels.

## Gaps and risks

1. **The committed visual `step` key is a page-number detector, not a step detector.** The lower-corner Paddle `number` block matches the page number and the footer (`...indd N`); the printed step number is a separate large numeral in the callout header, often inside a large `image` block. This is the central blocker. The ticket notes themselves caution that the earlier 128-page audit measured only recognized `number` blocks and did not establish recall on multi-step panels (`docs/tickets/T-009-build-step-records-vision-captions-and-build-mode-assets.md:76-79`).
2. **Multi-step pages are unsolved.** Visual-1 pages 38 (steps 35–37), 39 (38–40) and 40 (41–42) carry multiple step units; HEAD creates one region per page. Visual-2 has the same shape (page 4 steps 1–2; page 40 steps 6–7). A page-level crop cannot represent three different steps, and a page-level record cannot be assigned one correct step.
3. **There is no text↔visual link.** `extract_build_records` concatenates but never joins (`step_records.py:707-751`). Text records have `crop_path=None`; there is no `visual_doc_id`, `visual_page`, `visual_crop_path`, or `has_visual_evidence` relation. A consumer cannot get from a `PartOccurrence` to a page or crop without ad-hoc code.
4. **The crop is whole-page, not step/diagram/callout.** HEAD unions all content blocks between markers; because the only marker is the bottom page number, the union is essentially the page (measured mean ≈58% of page area on visual-1; page 3's content union is ≈68%). There is no segmentation of the callout box from the assembly diagram, and no thumbnail boxes.
5. **Text part extraction is over-inclusive and noisy.** 193 part occurrences across 63 steps; 71 records carry an unresolved-reference review; 93/193 parts have no colour; 2 have no `concept_id`. Parts mentioned only as anchors are included: text step 36 lists the brown 1×10 plate **and** the previously placed 2×3 plate; step 37 lists the green 1×1 round brick **and** the previously placed 1×4×2 panel; step 21 has 11 extracted occurrences while its visual callout shows only three thumbnails (1×, 2×, 3×). `uses_part` is emitted for all of them (`step_records.py:576-600`). A matcher needs a "new parts added in this step" distinction that the schema does not have.
6. **Text counts undercount repeated placements.** Text step 36 says "under each of the two overhanging studs" but extracts count 1; visual page 38 step 36 lists 2×. Text step 41 extracts count 1 for the brown 1×12 brick, while the callout lists 2×. Count-based visual matching will systematically under-match.
7. **OCR of callout counts is unreliable.** Counts and step labels are frequently merged into large `image` blocks: `"8 1X 1"` on page 3, `"oocccccooo 2× 36 OO の 2× 37 90 YOOO"` on page 38, `"1×1X 1X 0o001X 1oa91X"` on visual-2 page 10, `"5× 10 5X"` on visual-1 page 12. Only three `vision_footnote` step labels were found in each book. There are zero `Bag N` text blocks. The OCR JSON exposes image blocks with bboxes and text, but not reliable per-part counts.
8. **Visual-2 is a different build.** Page 2 is the "FIRST LEGO League 45833 + 45345" title with motors/hubs; page 3 opens bag 4; page 4 prints steps 1–2 and page 40 prints steps 6–7. Its step numbering restarts and its model is not the tree in `build-text-1`. A global `step` join would pair text step 1 with both visual-1 page 3 (correct) and visual-2 page 4 step 1 (false). The join must be scoped to the document pair `build-text-1` ↔ `build-visual-1`.
9. **Coordinate spaces differ.** Text bboxes are PDF points on 612×792 pages; visual bboxes are PDF points on 623×566 pages. `crop_region` scales points→pixels using the visual page's `width_px/width` and `height_px/height` (`build_steps.py:147-175`, HEAD), which is correct within a visual page. Cross-document bbox comparison is meaningless and should not be attempted.
10. **The local pipeline is not end-to-end validated.** The local OCR JSONs have no `schema_version` and zero word spans (64/64 pages in both books); the committed OCR worker emits blocks only (`ocr_worker.py:68-140`, HEAD), so the committed step detector is the only one that runs on this data. The working tree contains an uncommitted schema-v2/span rewrite, but a read-only run of its `detect_steps` against these files returned `step=None` for all 64 visual-1 pages because there are no spans to split. The local `data/chunks/build-visual-1.jsonl` is a 5-record synthetic/test artifact (`sha256: "dummy"`, captions like `"Caption for page-1.png."`), not a full typed run; `data/chunks/build-text-1.jsonl` has 9 page chunks, not the 109 typed records. Claims about the real pipeline should be treated as code-capability claims plus corpus spot checks, not as a validated full run.

## Recommended approach

Ordered by cost/benefit, reusing committed seams:

1. **Recover the visual-1 page→printed-step map first.** The cheapest reliable step is a small, reviewed mapping artifact for the 64 pages: `2 -> null`, `3..24 -> 1..22`, `25 -> null`, `26..37 -> 23..34`, `38 -> [35,36,37]`, `39 -> [38,39,40]`, `40 -> [41,42]`, `41..52 -> 43..54`, `53 -> null`, `54..62 -> 55..63`, `63 -> null`. This is 63 step units and can be validated against the text bag ranges and callout counts. It avoids depending on OCR for the printed label. A later version can replace the static map with header-region OCR/vision. **Lands in:** T-009 / child issue #40; spec 0011 BKS-01 and BKS-05; spec 0002 §4.2.5.
2. **Make the link explicit and scoped.** Add `visual_doc_id`, `visual_page`, `visual_bbox` and `visual_crop_path` to the text `StepRecord` (or emit a `has_visual_evidence` relation / link table) and join only `build-text-1` ↔ `build-visual-1`. Filtering by document pair prevents the visual-2 collision. Attach the visual crop to the text chunk so Build Mode and retrieval can show it beside the typed facts. This is a schema-version change, so derived indexes must be rebuilt (BKS-10). **Lands in:** spec 0011 "Evidence and uncertainty" and BKS-03/BKS-05; spec 0002 §6 chunk metadata; T-009/#40.
3. **Use the whole step page/crop as the minimal viable image for every part in that step.** This gives all 193 text part occurrences an image reference (63 distinct visual step images; 109 text records collapse to 63 steps because substeps share a page). It is honest: it says "this is the diagram for the step where the part is used", not "this is the part's thumbnail." For multi-step pages 38/39/40, either use the whole page initially or add three/two manual sub-rects; do not claim a tight step crop until the sub-regions are verified. **Lands in:** T-009 Build Mode assets; spec 0011 user story 3/9; spec 0002 §4.2 "Build Mode assets".
4. **Validate the link with bag ranges and callout counts.** Check that every step's bag (from the text ranges) matches the visual divider section, and compare the text step's expected new parts with the callout's printed counts/colours. Store disagreements as `needs_review`; do not auto-merge. Use count matching only for simple steps (13 steps with one part; 47 with three or fewer) and expect undercounts where the text says "each of the two". **Lands in:** spec 0011 testing decisions and BKS-02/BKS-04.
5. **Defer part/callout-level matching until step-level linking works.** If a child-facing feature needs the exact thumbnail or arrow, the practical option is targeted ingestion-time vision or layout analysis: for each step crop, return typed callout observations (thumbnail index, bbox, count, colour) and store them as `VisualObservation` with `review=needs_review`; never infer an official part ID from appearance alone. Run it on the 10-page QA sample first and compare with manual labels. **Lands in:** spec 0011 BKS-08 and the "Vision is optional and targeted" decision; a new child issue under T-009 if pursued.
6. **Do not map visual-2 to build-text-1.** Treat `build-visual-2` as a separate build requiring its own text source or its own manually/vision-derived records. Document this explicitly so a future `step` join does not accidentally pair the two books.

The minimal viable join is therefore: **text step → visual-1 page/step crop**, with all parts in that step sharing the image, plus a reviewed page→step map. The harder callout-level association is a separate, vision/layout-assisted feature and should remain a reviewable observation, not a source-stated fact.

## Verdict

**Partially — yes at step granularity under conditions; no at part/callout granularity; no for visual-2↔text.**

- **Yes** if "corresponding image" means "the `build-visual-1` page or step crop for the step that uses this part." The corpus supports a clean 63-step 1:1 alignment, the schema has `page`/`bbox`/`crop_path` seams, and the crop helper works. Conditions: recover the printed step label (static map or header OCR), add an explicit scoped link, and accept whole-page/step-crop granularity for multi-step pages.
- **No today out of the box.** The committed code does not create the link, and its visual `step` is the page number, not the printed step number. A naive `step` join produces wrong pairs and misses `step=None` pages.
- **No** for "each part occurrence → its own callout thumbnail or diagram arrow." There is no callout segmentation, no part-image matcher, and OCR counts are too noisy; this needs targeted vision/layout plus review.
- **No** for `build-visual-2` against `build-text-1`; it is a different build with its own numbering.

## Sources examined

- Code: `src/bioglow/ingest/step_records.py` (committed, unmodified); `src/bioglow/ingest/build_steps.py` and `src/bioglow/ingest/ocr_worker.py` at HEAD `54c9a66` and in the working tree; `src/bioglow/ingest/chunk.py`.
- Specs/records: `docs/spec/0011-build-step-knowledge-schema.md`; `docs/adr/0010-source-located-build-knowledge.md`; `docs/spec/0002-ingestion-spec.md` §§4.2, 5, 6; `docs/tickets/T-009-build-step-records-vision-captions-and-build-mode-assets.md`; `docs/research/2026-12-03-legorag-vision-caption-need.md` (style and prior findings).
- Data: `data/raw/build-text-1/pages.json`; `data/raw/build-visual-1/page-*.json` and `page-*.png` (especially pages 2, 3, 15, 23, 25, 38, 39, 40, 46, 53, 63); `data/raw/build-visual-2/page-*.json` and `page-*.png` (especially pages 2, 3, 4, 40); `data/raw/build-visual-1/ocr.json`; `data/chunks/build-text-1.jsonl`; `data/chunks/build-visual-1.jsonl`.
- Measurements (read-only Python against the local corpus): 109 text records / 63 steps / 193 part occurrences; bag ranges 1–22, 23–54, 55–63; 47/64 visual-1 pages with a HEAD lower-band marker, 17/64 `step=None`; mean crop bbox ≈58% of page area; 0 `Bag N` text blocks in either visual book; 3 `vision_footnote` step labels per book; 64/64 local OCR pages without `schema_version` and 0 blocks with spans.
