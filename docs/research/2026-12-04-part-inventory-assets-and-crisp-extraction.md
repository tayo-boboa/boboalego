# Part inventory assets and crisp per-part extraction

**Research date:** 2026-12-04
**Question:** Does the newly supplied `LEGO-part-inventory.csv` + per-part images give a usable bill of materials, and what is the best way to produce **crisp** per-part images for larger output? What contract should a spec/ticket adopt?

**Status:** Research / handoff. No production code or ticket has been changed. A prototype extraction was run read-only against the PDF and written to gitignored `data/media/`.

## Verdict

**Yes.** The supplied CSV is a real bill of materials and the PDF can supply crisper images than the uploads.

- `LEGO-part-inventory.csv` has **277 parts**, **277 unique element IDs**, and **761 pieces** total, split across inventory pages 60–63 (86 / 62 / 79 / 50 parts).
- The 277 uploaded PNGs match the CSV element IDs exactly, but they are 1024×1024 **upscales** of 23–238 px crops and are soft (95 MB total).
- The same pages contain **native embedded rasters** at ~2× the uploaded crop resolution. Extracting them matched **277/277** parts, produced **277 PNGs in 6.14 MB**, and reaches **933×543** for the largest parts.
- **Ceiling:** the PDF's embedded raster is the maximum real detail. 98/277 parts have a max dimension under 100 px and 222/277 under 200 px. For very large display of the smallest parts, the corpus has no higher-resolution source; a licensed catalogue or original high-res assets would be required.

**Recommendation:** use the **native PDF rasters** as the canonical part image (deterministically regenerated at ingest, stored under `data/media/`), not the 1024 upscales. Document the small-part ceiling instead of pretending an upscale adds detail.

## 1. What was supplied

| Artifact | Path | Size |
|---|---|---|
| Inventory CSV | `docs/source/First-Inspires/First-Inspires/Session Material/LEGO-part-inventory.csv` | 20 KB |
| Uploaded part images | `.../Session Material/Lego-part-images/<element_id>.png` | 277 files, 95 MB |
| Source PDF | `.../Session Material/biglow-buidling-instrction-visual-2.pdf` | 64 pages |

CSV columns: `element_id, quantity, instruction_page, original_width_px, original_height_px, original_image, enlarged_image`.

### Validation

| Check | Result |
|---|---|
| Rows | 277 |
| Unique element IDs | 277 (no duplicates) |
| CSV IDs ↔ uploaded PNGs | exact 1:1, none missing/extra |
| Total pieces | **761** |
| Page 60 | 86 parts / 206 pieces |
| Page 61 | 62 parts / 172 pieces |
| Page 62 | 79 parts / 249 pieces |
| Page 63 | 50 parts / 134 pieces |
| Quantity range | 1–20 (1× = 92 parts, 2× = 89) |
| Non-numeric IDs | none |

Spot-checks against the rendered pages all matched (`306201 ×4`, `6058257 ×14`, `6043656 ×13`, `4112838 ×7`). The CSV also independently confirms the earlier correction: page 61 prints `4112838 ×7`, not `6112838`.

### Caveats in the upload

- **Broken image paths.** The CSV references `original/<id>.png` and `1024px/<id>.png`; the uploaded folder is flat (`Lego-part-images/<id>.png`). Resolve by element ID, not by the CSV path.
- **Only the upscales were uploaded.** All 1024×1024; the `original/` crops are absent.
- **`instruction_page` is the inventory page (60–63), not the bag.**
- **761 is internally consistent but is not the sum of the two builds.** Book 1 states 184 pieces and Book 2 states 265 pieces; `184 + 265 = 449`. The inventory is therefore a **superset** of the two core builds (761 pieces), explained by reuse across builds, the lift/research builds (bags 7–8), prototyping bags 9–13, and spares. Not every inventory part has a Book 1/2 step.

## 2. Why the uploads are soft, and where crisp images come from

Each uploaded 1024×1024 image is an upscale of a small crop. Examples from the CSV:

| Element | CSV crop | Uploaded | PDF native | Native gain |
|---|---|---|---|---|
| `306201` | 23×36 | 1024×1024 | **46×71** | 2× linear |
| `6058257` | 50×48 | 1024×1024 | **99×95** | 2× linear |
| `6540221` | 57×68 | 1024×1024 | **113×135** | 2× linear |
| `4611414` | 467×272 | 1024×1024 | **933×543** | 2× linear |

The 1024 canvas adds no detail beyond the crop. The PDF pages embed the part renders as native rasters (CMYK, no alpha in the samples checked), so the native image is the resolution ceiling.

### Native set measured

The prototype extracted all 277 parts:

| Metric | Value |
|---|---|
| Matched | **277 / 277** (0 misses) |
| Files | 277 PNG |
| Total size | **6.14 MB** (vs 95 MB for the upscales) |
| Native max dimension | min 46, median 125, max **933** |
| Parts < 100 px max-dim | 98 |
| Parts < 200 px max-dim | 222 |
| Parts ≥ 400 px max-dim | 7 |
| Dimension mismatches | 0 |
| Quantity sum | 761 |

So the native set is ~15× smaller than the uploads and ~2× sharper in each axis. Large parts (e.g. the 16×16 plate) are genuinely crisp; small parts are limited by the source.

**Prototype output:** `data/media/build/parts/<element_id>.png` plus `_manifest.json` (element ID, quantity, page, bbox in PDF points, native pixels). `data/media/` is gitignored, so this is derived, not committed.

## 3. Extraction method (reproducible)

The element IDs are outlined text, so matching is geometric, not textual. The CSV's `original_width_px` is the placed size at 200 DPI, so:

```
expected_placed_pt = original_px × 72 / 200
```

Algorithm, per inventory page (60–63):

1. `page.get_images(full=True)` → `(xref, smask, native_w, native_h, …)`.
2. `page.get_image_rects(xref)` → placed `Rect` in PDF points.
3. Sort placements column-major: `(round(x0, 1), y0)`.
4. For each CSV row in order, pick the unused rect whose `width/height` is closest to `expected_placed_pt` (tolerance ±0.35 pt), breaking ties by earliest position.
5. Extract `xref` with `pymupdf.Pixmap(doc, xref)`, apply `smask` if present, convert CMYK→RGB, save PNG.

Minimal core:

```python
import pymupdf
doc = pymupdf.open(pdf_path)
page = doc[page_no - 1]
rects = []
for info in page.get_images(full=True):
    xref, smask, w, h = info[0], info[1], info[2], info[3]
    for r in page.get_image_rects(xref):
        rects.append((round(r.x0, 1), r.y0, r.width, r.height, xref, smask, w, h))
rects.sort(key=lambda t: (t[0], t[1]))

# expected_placed = csv_original_px * 72 / 200; match nearest size, then extract:
pix = pymupdf.Pixmap(doc, xref)
if smask:
    pix = pymupdf.Pixmap(pix, pymupdf.Pixmap(doc, smask))
if pix.colorspace is None or pix.n != 3:
    pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
pix.save(out_path)
```

### Why size matching is safe

- The CSV crop and the PDF placement share the same source geometry; the size match is exact to rounding.
- Each page has a few non-part images (decorative strips, service-panel/mascot art): page 60 = 2 extra, 61 = 2, 62 = 0, 63 = 18. Their sizes do not match a CSV row, so they are skipped.
- Processing rows in column-major order disambiguates the many parts that share a size (e.g. several 23×22 pieces).

## 4. What the inventory supplies, and what it still lacks

| Field | Supplied? | Source / action |
|---|---|---|
| Element ID | **Yes** | Printed on pp. 60–63 |
| Whole-set count | **Yes** | `quantity` |
| Part image | **Yes** | Native PDF raster |
| Inventory page | **Yes** | `instruction_page` (60–63) |
| Part type / name | No | Match to `build-text-1` / `build-text-2` concepts; inventory-only if no match |
| Stud dimensions | No | Text build (e.g. `2x2`, `1x2x5`), with normalisation |
| Colour | No (column) | Derive from the image and the page's colour grouping; cross-check text |
| Bag / group | No | Step ranges + unverified circled numbers + review |
| Circled number | Not captured | Re-extract during QA; meaning unconfirmed |
| Aliases | No | Text build wording |

The inventory is **whole-set and colour-grouped**, not bag-split. Bag allocation remains the hardest unsolved field.

## 5. Spec-ready contract

This is the handoff a to-spec skill should turn into a ticket. It extends spec 0011 rather than replacing it.

### Artifacts

| Artifact | Key | Fields |
|---|---|---|
| `PartInventoryRecord` | `(project_id, element_id)` | `quantity`, `instruction_page`, `bbox_pt`, `image_path`, `native_px`, `colour?`, `review_state`, provenance |
| `PartConcept` | `(project_id, concept_key)` | `element_id`, `type`, `dimensions`, `colour`, `aliases`, `display_name`, source refs |
| `PartSupply` / `BagManifest` | `(project_id, bag, group, concept_key)` | `count`, source refs, `review_state` |
| Link to step | `(project_id, step, concept_key)` | reuse `PartOccurrence` / `StepRecord` |

- `concept_key = {project_id}:{element_id}` (fallback `{project_id}:{type}:{dimensions}:{colour}` when no printed ID).
- Keep concept identity **project-level** so a part supplied in two bags stays one concept.
- Keep supply **bag/group-level** so "what is in bag 2?" is answerable.
- Project scope: `bk1` = Book 1 / bags 1–3 + bag 0; `bk2` = Book 2 / bags 4–8 (core creatures 4–6; lift + minifigures 7; hub/sensor frame 8); bags 9–13 prototyping.

### Invariants / acceptance criteria

| ID | Criterion |
|---|---|
| INV-01 | Inventory parses to exactly 277 rows with 277 unique element IDs and total quantity 761. |
| INV-02 | Per-page counts are 86 / 62 / 79 / 50; per-page quantities are 206 / 172 / 249 / 134. |
| INV-03 | Every inventory row has exactly one native crop; crop dimensions equal `native_px`; image file exists. |
| INV-04 | Extraction is deterministic and offline: same CSV + PDF hash → same element IDs, bboxes, and image hashes. |
| INV-05 | Every fact carries provenance (document hash, page, bbox, method, review state). |
| INV-06 | No element ID is inferred; only printed IDs are stored. |
| INV-07 | Inventory-only parts are retained with `type`/`colour` unresolved and `needs_review`, not guessed. |
| INV-08 | Bag/group supply counts reconcile to the inventory total, or the unreconciled remainder is explicit. |

Map to spec 0011: **BKS-02** (concepts/occurrences separate), **BKS-03** (provenance), **BKS-04** (explicit unknown), **BKS-08** (vision targeted/optional), **BKS-10** (rebuild on schema change). Propose **BKS-11**: "per-project part inventory, concept registry and bag/group supply manifest with printed element IDs, native crops, aliases and source refs."

### Tests (TDD order)

1. CSV loader: row count, uniqueness, total, per-page counts.
2. Native extractor: 277/277 matches, dimension equality, file existence, no extra files.
3. Idempotence/hash stability on a second run.
4. Concept matcher: known text concepts resolve; unmatched inventory rows stay `needs_review`.
5. Bag manifest: counts sum to 761 or documented remainder; BK1/BK2 manifests never share keys.
6. No network / no vision call in the deterministic path.

### Out of scope

- Inferring unprinted LEGO IDs, colours, or counts.
- 3-D reconstruction or build verification.
- Runtime vision for inventory/retrieval.
- Committing the 95 MB upscale set as canonical assets.

## 6. Open questions / decisions needed

1. **Coverage:** the inventory covers the whole core set (761 pieces) and is a **superset** of Book 1 (184) + Book 2 (265) = 449. It spans both colour families and both books' parts, but exact concept-by-concept coverage still needs the join.
2. **Total:** 761 is internally consistent (277 unique element IDs) but no single source states a whole-set total; it is larger than the two builds combined, so it includes extra/prototyping/spare parts.
3. **Bag split:** no source splits the inventory by bag. Use step ranges, the circled numbers (unverified), and review; do not guess.
4. **Circled numbers:** `3, 4, 6, 8, 9, 15` appear next to some thumbnails; meaning unconfirmed.
5. **Colour source of truth:** image + page grouping vs text. Text is incomplete (93/193 occurrences lack colour); the image is the better colour signal.
6. **Asset location:** keep the CSV as tracked source and regenerate native PNGs into gitignored `data/media/`; or commit a small native set. Recommend regenerate-at-ingest.
7. **Small-part ceiling:** accept native resolution, or source higher-res licensed assets if large output is mandatory.

## 7. Recommended next step

Create a ticket (child of T-009 or a new `T-0xx`) for **"Part inventory, native crops, concept registry and bag manifests"**, split into three TDD phases:

1. **Deterministic inventory + native crops** (this note's method): CSV → `PartInventoryRecord` + 277 native PNGs, no vision.
2. **Concept matching:** inventory rows ↔ `build-text-1` + `build-text-2` `(type, dimensions, colour)`; normalise `tan`, `light brown`, `dark brown`, `light green`, compound types (`slope_brick`, `macaroni_tile`), and spaced dimensions (`16 x 16`). Book 2 adds 69 concepts (union 112); mechanical/electronic terms still need to be added to the parser.
3. **Bag/group supply:** allocate the 761 pieces using step ranges + review, with explicit remainder.

Keep the native extraction as a pure function of `(csv_hash, pdf_hash)` so derived assets can be rebuilt and verified.

**Next layer:** the taxonomy vocabulary, description model, and semantic ontology built on this inventory are in `docs/research/2026-12-04-part-vocabulary-and-ontology.md`. The display/enrichment contract for these native crops (variants, upscale caps, "higher DPI" reality) is in `docs/research/2026-12-04-part-image-enrichment-spec-input.md`.

## Sources examined

- `docs/source/First-Inspires/First-Inspires/Session Material/LEGO-part-inventory.csv` (277 rows).
- `docs/source/First-Inspires/First-Inspires/Session Material/Lego-part-images/` (277 PNG, 1024×1024).
- `docs/source/First-Inspires/First-Inspires/Session Material/biglow-buidling-instrction-visual-2.pdf` (pp. 60–63).
- `docs/source/First-Inspires/First-Inspires/Session Material/bioglow-building-instrction-Text-2.pdf` (Book 2 text: 265 pieces / 104 steps; reconciliation).
- `docs/research/2026-12-04-part-taxonomy-from-text-builds.md` (three-source fusion, bag scoping, taxonomy).
- `docs/spec/0011-build-step-knowledge-schema.md` (BKS-01…BKS-10, out-of-scope).
- Measurements from a read-only PyMuPDF pass on 2026-12-04; prototype output in `data/media/build/parts/`.
