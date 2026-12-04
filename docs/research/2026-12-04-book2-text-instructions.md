# Book 2 text instructions — structure, vocabulary and parser implications

**Research date:** 2026-12-04
**Source:** `docs/source/First-Inspires/First-Inspires/Session Material/bioglow-building-instrction-Text-2.pdf` (17 pages)
**Question:** What does the newly supplied Book 2 text add to the part vocabulary/ontology, and what breaks in the current parser/schema?

**Status:** Research / handoff. Read-only extraction with PyMuPDF and the committed `parse_text_steps`; nothing committed.

## Verdict

- Book 2 text **exists and is rich**: **265 pieces, 104 steps, bags 4–8, groups 1–21, 5 sub-builds**.
- It **closes the "no Book 2 text" gap**: Book 2 usage relations and descriptions are now derivable from text, not only from noisy visual callouts.
- It yields **69 fully specified concepts** (vs 46 for Book 1); the union is **112 concepts with only 3 shared**.
- But the current parser is **not sub-build-aware** and misreads several Book 2 structures. Step identity must include the sub-build; otherwise 104 steps collapse to 31.
- The inventory (761 pieces) is a **superset** of the two builds (184 + 265 = 449). Not every inventory part is used in Book 1/2; the ontology must allow prototyping-only/unknown usage.

## 1. Source structure

The PDF is "Build 2", 265 pieces, 104 building steps, bags 4–8 plus large pieces from bag 0. It contains five sub-builds, each with its **own step numbering starting at 1**.

| Bag (sorting) | Sub-build | Groups | Steps | Pages |
|---|---|---|---|---|
| 4 (build section says "Bag 1" — source typo) | Black and White Flying Creature | 1–5 | 1–21 | 3–6 |
| 5 | Colorful Flying Creature | 6–11 | 1–25 | 6–9 |
| 6 | Amphibious Creature | 12–16 | 1–20 | 9–12 |
| 7 | Park Ranger + Santa's Elf minifigures, then Lift Research Device | Minifig 1–2, 17–20 | 1–31 (device) | 12–16 |
| 8 | Hub and Sensor Frame | 21 | 1–7 | 16–17 |
| 0 | large pieces / supplements | — | — | 3, 12, … |

Step totals: 21 + 25 + 20 + 31 + 7 = **104**. The minifigures have no numbered steps and are not included in the 104.

## 2. Group map (sorting summary)

| Group | Bag | Step range | Notes |
|---|---|---|---|
| 1 | 4 | 1–6 | not including the red 1x2 plate from step 6 |
| 2 | 4 | step 6 | the red 1x2 plate with rounded ends |
| 3 | 4 | 7–11 | |
| 4 | 4 | 12–20 | |
| 5 | 4 | step 21 | |
| 6 | 5 | 1–6 | |
| 7 | 5 | 7–9 | |
| 8 | 5 | 10–17 | not including the black 1x1 round tile from step 15 |
| 9 | 5 | step 15 | the black 1x1 round tile |
| 10 | 5 | 18–25 | not including the black 1x1 round tile from step 23 |
| 11 | 5 | step 23 | the black 1x1 round tile |
| 12 | 6 | 1–6 | |
| 13 | 6 | 7–9 | |
| 14 | 6 | step 10 | |
| 15 | 6 | 11–19 | |
| 16 | 6 | step 20 | |
| 17 | 7 | 1–10 | + tan 8x8 plate from bag 0 |
| 18 | 7 | 11–17 | + small motor |
| 19 | 7 | 18–22 | |
| 20 | 7 | 23–31 | + small hub |
| 21 | 8 | 1–7 | + small hub and colour sensor |

Bag 7 also contains **Minifigure Group 1** (Park Ranger) and **Minifigure Group 2** (Santa's Elf), which are not step-numbered.

## 3. Vocabulary added by Book 2

`parse_text_steps` on the Book 2 PDF yields **227 records, 286 part occurrences, 69 fully specified concepts** (before parser fixes; see §5). Union with Book 1:

| Measure | Book 1 | Book 2 | Union |
|---|---|---|---|
| Fully specified concepts | 46 | 69 | **112** (overlap 3) |
| Part occurrences | 193 | 286 | — |
| Part types | 10 | 6 parsed | — |
| Colours | 7 parsed | 9 parsed | — |

Book 2 types parsed: `brick`, `gear`, `jumper-plate`, `plate`, `slope`, `tile`.
Book 2 colours parsed: `black`, `blue`, `dark green`, `gray`, `green`, `light blue`, `red`, `white`, `yellow`.

The prose introduces vocabulary the current parser does not model well: **lift-arm**, **axle**, **pin**, **bush/bushing**, **gear** (including rack gear), **motor**, **hub**, **colour sensor**, **axle/pin connector**. These need category/alias entries, not just `part:*` tokens.

Normalisation gaps are the same as Book 1 and now more visible: `light gray`, `dark gray`, `tan`, `light brown`, `dark brown`, `light green` are merged or dropped; compound types (`double curved slope tile`, `triple inverted slope`, `plate with rounded ends`, `brick with three pin holes`) are flattened.

## 4. Relations now derivable for Book 2

Because Book 2 has prose, the ontology can derive:

- `used_in_step` and `within_group` from the numbered instructions.
- `precedes` from step order.
- `attached_to`, `placed_on`, `left_of`, `right_of`, `behind`, `in_front_of`, `symmetrically`, `repeat_of` from the assembly sentences.
- `supplied_by` from the group→bag map (with the parser fixes below).
- `sub_build` membership (five sub-builds), which is a new scoping level between bag and step.

This means Book 2 no longer depends on the noisy visual callouts for usage relations. The visual book is now a **validation/QA** source for Book 2, not the only source.

## 5. Parser and schema gaps (must fix before relying on Book 2)

| # | Gap | Evidence | Fix |
|---|---|---|---|
| 1 | **Sub-build step collision** | 5 sub-builds restart at step 1; parser reports **31 distinct steps** instead of 104 | Add `sub_build`/`sub_build_id` to `StepRecord`; step key = `(project, sub_build, step, substep)` |
| 2 | **"Bag 0." misread as a bag header** | summary line `Bag 0.` sets `current_bag=0`, so groups 18–20 get **bag 0** (34 records) | distinguish "from Bag 0" supplement text from a `Bag N` section header |
| 3 | **"Bag 1." typo** | sorting says Bag 4; build section says `Bag 1.` for the first sub-build | map by group/sub-build, not the build-section bag label; flag source inconsistency |
| 4 | **Minifigure groups missed** | `Minifigure Group 1/2` does not match `_GROUP_HEADER` | add a minifigure-group pattern and a no-step build type |
| 5 | **Group 21 missing** | parser output has groups 1–20 only | handle Bag 8 / group 21 and the hub/sensor supplements |
| 6 | **Numbered list items misread as steps** | 227 records for 104 steps; e.g. `1. Next…`, `2. Push…` inside a step | sequence-check step numbers or scope headers to the current step block |
| 7 | **Bag/group state leaks** | bag 0 and group state carry across sections | explicit section scoping; reset on each `Bag`/`Group`/`Sub-Build` |
| 8 | **`book` never set** | Book 2 records have `book=None` | set `book=2` from the document, or derive from `doc_id` |

These are correctness issues for the vocabulary/ontology, not cosmetic: they change which parts are attributed to which bag/step and therefore the `supplied_by` / `used_in_step` edges.

## 6. Inventory reconciliation

- Book 1 = **184 pieces**; Book 2 = **265 pieces**; sum = **449**.
- Inventory = **761 pieces** (277 unique element IDs). The inventory is therefore a **superset**, not the sum of the two builds.
- Reuse across builds and the prototyping/spare bags (9–13) explain the gap. **Not every inventory part is used in Book 1/2.**
- The ontology must allow `usage: none` / `prototyping` and `bag: 9–13` / `unknown`; do not force every element ID into a step.

## 7. Recommended next steps

1. **Register the PDF**: add it to `data/manifest.json` and `DOC_IDS` in `src/bioglow/ingest/pdf.py` (`build-text-2`), then ingest to `data/raw/build-text-2/pages.json`.
2. **Amend the schema**: add `sub_build` (and optionally `minifigure_group`) to `StepRecord`; update the step key. Propose a BKS-01 amendment or BKS-13.
3. **Fix the parser edge cases** in §5 with red tests first (TDD), using Book 2 as the fixture.
4. **Re-run the vocabulary/ontology enrichment with the merged 112 concepts** (done in the prototype seed: 112 concepts, 5 sub-builds, 21 groups, 19 affordance rules). Then join inventory element IDs to concepts via text match + reviewed vision/manual.
5. **Keep the visual-2 step diagrams as QA**, not the primary Book 2 usage source.

## Sources examined

- `docs/source/First-Inspires/First-Inspires/Session Material/bioglow-building-instrction-Text-2.pdf` (17 pages; extracted read-only with PyMuPDF).
- `src/bioglow/ingest/step_records.py` (`parse_text_steps`, `_BAG_HEADER`, `_GROUP_HEADER`, `_STEP_HEADER`).
- `docs/research/2026-12-04-part-vocabulary-and-ontology.md` (vocabulary/ontology model).
- `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md` (277 parts / 761 pieces).
- `docs/research/2026-12-04-part-taxonomy-from-text-builds.md` (Book 1 taxonomy and bag scoping).
