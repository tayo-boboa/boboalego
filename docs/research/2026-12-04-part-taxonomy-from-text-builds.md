# Part taxonomy from the text build instructions

**Research date:** 2026-12-04  
**Question:** Does it make sense to build a part taxonomy / part vocabulary from the text build instructions, scoped **per project and per bag/group**, and use it as the authoritative part vocabulary that makes the noisy visual-book OCR interpretable?

> **Citation note:** HEAD is `54c9a66` ("taxonomy review", 2026-12-04). `src/bioglow/ingest/step_records.py` was added in that commit and is **unmodified in the working tree**. `src/bioglow/ingest/build_steps.py`, `src/bioglow/ingest/ocr_worker.py`, `docs/spec/0002-ingestion-spec.md`, the T-008/T-009 tickets and the tests have **uncommitted working-tree changes**; none of them adds a part taxonomy. The `data/` corpus is untracked locally and is used as primary evidence, not as a committed artifact. The committed `data/raw/build-text-1/records.jsonl` is still 9 page-level text records and `data/chunks/build-text-1.jsonl` is 9 page chunks — neither is the typed step output. The typed records in this note come from a read-only run of the committed `parse_text_steps` over the real `pages.json`.

> **Update (later 2026-12-04):** The inventory has since been supplied as `LEGO-part-inventory.csv` + per-part images, and native PDF extraction was validated at 277/277 parts. The "inventory is image-only / OCR collapses" limitation below is resolved for extraction; see `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md`.

> **Book 2 update (later 2026-12-04):** `bioglow-building-instrction-Text-2.pdf` was supplied. It is **265 pieces / 104 steps / bags 4–8 / groups 1–21 / 5 sub-builds**, and it closes the earlier "Book 2 has no text companion" gap. Its 69 fully specified concepts plus Book 1's 46 give a **union of 112 concepts (3 shared)**. Its prose adds vocabulary the parser misses (axle, pin, bush, rack gear, motor, hub, colour sensor, lift-arm). The current parser is **not sub-build-aware** and misreads several Book 2 structures, so Book 2 step identity and function claims are not reliable yet. Details: `docs/research/2026-12-04-book2-text-instructions.md`.

## Finding

**The hypothesis is directionally sound, but the authoritative source is not the text build — it is the visual inventory.** The corpus **does** contain a bill of materials: `build-visual-2` pages 60–63 are the full part inventory, with a thumbnail grid grouped by colour, an `Nx` count and a LEGO element ID beside each part. That is the closest thing to a canonical parts list, and it supplies exactly what the text lacks: whole-set counts and element IDs. But it is **image-only**; the current OCR collapses each page into one merged `image` block of garbled tokens, so it must be extracted by layout/vision or curated manually. The text builds remain the **naming and semantics layer** — names, colours, dimensions, step order, bag/group ranges, and now usage/role prose — not the bill of materials. Per-step visual callouts add per-step quantities but are noisy.

Concretely:

- **Text vocabulary is compact but partial.** It yields **10 part types** and **46 fully specified type+colour+dimension concepts** across 193 part occurrences (63 steps) — small enough to curate by hand. But only **98/193 occurrences (51%)** are fully specified, **93/193 (48%)** have no colour, **59/193 (59%)** have no count, and **71/109 step records** carry an unresolved-reference review. The parser finds part *mentions*, not "parts added in this step": text step 1 lists a green 16×16 plate (a placement anchor already on the table) as well as the red 2×2 brick, and step 21 yields 11 occurrences while the visual callout shows three thumbnails (`1×`, `2×`, `3×`).
- **The visual-2 inventory is the bill of materials.** Pages 60–63 (page 64 is credits) show the whole Explore Set as a thumbnail grid: page 60 = tan/brown/red/blue/yellow, page 61 = black + green, page 62 = green + brown, page 63 = grey/pink/dark-brown/yellow, plus the LEGO service panel. Each thumbnail has an `Nx` count and an element ID (e.g. `4x 306201`, `1x 6092950`, `2x 4624223`, `1x 6448535`, `2x 6416838`, `4x 306228`, `1x 6397826`, `2x 6446106`, `7x 6487946`, `8x 6328137`, `1x 6540221`, `2x 6582498`, `6x 4211807`, `4x 6230582`, `14x 6058257`). It spans both books' colour families and is the best candidate for the whole-set inventory; whether it covers every Book 1 concept is unverified.
- **The inventory's catch is extraction, not availability.** `page-60.json` is a single `image` block whose text begins `"4×3062011x 0oo07x 41139164×41143064×6206148…"` — the grid is not segmented, and counts/element IDs run together. The same collapse affects pages 61–63. Reliable extraction needs per-thumbnail layout/vision or manual curation; the current OCR cannot parse it.
- **Per-step callouts are a separate, noisier signal.** In `build-visual-1`, 74 non-empty `image` blocks carry **0 colour words and 0 type words** (39 have a dimension, 45 an `N×` count); count tokens are clean on 39 pages, absent on 21, garbled on 4. They give per-step quantities, not identity.
- **Bag sets are a fourth scoping axis.** BK1 uses bags 1–3 with 9 group labels and stated step ranges (bag 1 = steps 1–22, bag 2 = 23–54, bag 3 = 55–63); `StepRecord.bag`/`.group` are populated for all 109 records. The owner reports **6 bags** for the core Explore Set: Book 1 = bags 1–3, Book 2 = bags 4–6 for the creatures, with bags 7–8 as extra builds inside Book 2 and bags 9–13 as prototyping (per the engineering book). The text names only **3 of 9** BK1 group contents, all bag-0 supplements; **0/9 groups list the bag's own contents**. The inventory is whole-set, so per-bag allocation still needs step ranges, the unverified circled numbers, and review.
- A naive text-vs-callout count comparison fails: across the **35** single-step pages with clean OCR count tokens, only **4** match exactly (6 on total). This is why the inventory, not the text, must seed counts.

So the useful framing is **three-source, source-tagged fusion**, not text-as-authority and not OCR-as-authority:

| Field | Best source | Why |
|---|---|---|
| Whole-set count per part | Visual-2 inventory, pp. 60–63 | `Nx` counts on the thumbnail grid |
| LEGO element ID | Visual-2 inventory, pp. 60–63 | Printed beside each thumbnail (source-stated, not inferred) |
| Part type / name / dimensions | Text build (matched to inventory thumbnails) | Prose names them; inventory is image-only |
| Colour | Inventory thumbnail + text label | Text names the new part's colour; inventory shows it |
| Per-step quantity | Visual callouts (noisy) | Inventory is whole-set, not per step |
| Step structure / order | Text build + reviewed page→step map | Clean 63-step ranges; visual key is a page number today |
| Bag/group availability | Text ranges + inventory + circled numbers (unverified) + review | Ranges are stated; per-bag split is not |
| Project identity | Document pair (`build-text-1`↔`build-visual-1`) / book | Visual-2 is Book 2 (bags 4–8) with its own steps and scope |

The text-derived vocabulary should be used to **name and normalise** inventory concepts and to **constrain/validate** per-step OCR; the inventory supplies counts and element IDs; the bag ranges constrain which parts are available in a phase. The current OCR still cannot be "read" by vocabulary alone — type and colour words are absent from the callouts — but the inventory means the taxonomy no longer has to derive counts from text.

One scoping correction: **the engineering book itself still has no parts list, but the part list exists elsewhere.** The repo's `bioglow-student-engineering-book.pdf` (32 pages) is a student activity workbook whose text only says "Build the tree model … using Book 1 and Bags 1–3" and "Use Book 2 and Bags 4–6" (pages 9–10, 16, 18, 19). The actual inventory is `build-visual-2` pp. 60–63. The engineering book confirms the bag/project boundary; the visual book supplies the parts.

## What the committed schema/spec already provides

`src/bioglow/ingest/step_records.py` (committed, unmodified) already has the activity-level seams:

| Taxonomy level | Meaning here | In committed schema? | Where |
|---|---|---|---|
| Part concept | Normalised `type + colour + dimensions` | **Partial.** `concept` is a free string; `concept_id` is type-only | `PartOccurrence.concept`, `concept_id` (`step_records.py:45-55`, built at `:346-355`) |
| Category / type | brick, plate, tile, arch, panel, … | **Yes**, as `part:{type}` | `_PART_TYPES` (`:174-192`), `concept_id` (`:350-355`) |
| Colour | Normalised colour | **Yes**, single word | `colour` (`:51`), `_COLOURS` (`:158-172`) |
| Dimensions / shape | `1x2`, `1x5x4`, … | **Yes**, as an unparsed string | `shape` (`:52`), `_DIMENSION` (`:173`), `_dimensions_of` (`:293-300`) |
| Count | Instances in this mention | **Yes**, but per mention, not per new part | `count` (`:50`), `_count_of` (`:311-329`) |
| LEGO element ID | Printed ID such as `306201` | **No.** No field for a source-stated element ID | n/a |
| Whole-set inventory | One reviewed record per part with count + element ID | **No.** No inventory/manifest type; only per-step occurrences | n/a |
| Aliases / synonyms | Source term ↔ canonical concept | **No.** `wording` preserves the raw fragment; spec 0011 asks for aliases (`docs/spec/0011-build-step-knowledge-schema.md:66-67`) but the code has no alias store | `wording` (`:49`) |
| Bag / group supply location | Which physical bag/group supplies the part | **Partial.** The occurrence record has `bag`/`group`; there is no bag-level manifest or concept→bag mapping | `StepRecord.bag`, `.group` (`:102-104`); group→bag map (`:508-523`, `:621-625`) |
| Project scope | Which build the vocabulary belongs to | **No** taxonomy scope. `StepRecord` has `doc_id`, `book`, `bag`, but `concept_id` is global (`part:brick`) | `StepRecord` (`:94-112`) |
| Provenance / uncertainty | Source and review state per fact | **Yes** | `FactEvidence` (`:35-42`), `ReviewState` (`:27-32`), `uses_part` (`:576-600`) |

Four structural limits are important:

1. `concept_id` is **type-only** (`part:brick`, `part:plate`). Every brick shares one ID regardless of colour or dimensions; the actual label lives in the free-text `concept` and in `uses_part.qualifiers.part_label` (`:580-588`). That is enough for a coarse relation but not an authoritative concept registry.
2. There is **no alias table, no canonical part catalog, and no project scope**. Spec 0011 defines the *part concept* (`:64-70`) and BKS-02 requires concepts/occurrences to be separate (`:138`), but implementation stops at a per-record derived string.
3. There is **no bag/group supply manifest**. `bag`/`group` are integers on the step, not a list of parts supplied by that bag; `bag 0` is not modelled at all. The physical packaging layer the owner describes has no schema object.
4. There is **no element-ID or whole-set inventory field**, even though `build-visual-2` pp. 60–63 print both. Spec 0011 allows an external canonical ID only if it is not inferred from appearance (`:64-68`); a *printed* element ID is source-stated, so it may be stored once extracted and reviewed — but the schema has nowhere to put it today.

Spec/ADR intent that the taxonomy can satisfy:

- Spec 0011: "A part concept is a normalized source term in the part taxonomy. Store source wording and aliases" (`:66-67`); "source-supported part taxonomy" (`:25`); BKS-02/BKS-03/BKS-04/BKS-10 (`:138-146`).
- Spec 0002 §4.2 step 6 requires normalising "part concepts and occurrences" with source spans (`docs/spec/0002-ingestion-spec.md:84`); §5 defines the build chunk as one step with typed facts/relations (`:134`); §6 carries bbox/crop metadata.
- ADR-0010 requires typed part concepts/occurrences with provenance and no inferred official IDs (`docs/adr/0010-source-located-build-knowledge.md:20-25`). A **printed** element ID on the inventory page is not inferred; it should be stored as source-stated with a page/bbox/crop and review state.
- Spec 0011 Out of Scope forbids inferring official LEGO part IDs, colour, or counts without evidence (`:148-159`). A text-derived vocabulary is compatible **only if** it remains a source term register; the inventory's printed IDs and counts are compatible because they are evidence, not inference.

## Real-data assessment

Read-only measurements against `data/raw/build-text-1/pages.json` using committed `parse_text_steps` (`source_hash='x'`), plus the visual OCR JSONs.

### Vocabulary size and completeness

| Measure | Value | Evidence |
|---|---|---|
| Text step records / distinct steps | 109 / 63 | `parse_text_steps` output; bag ranges 1–22, 23–54, 55–63 |
| Part occurrences | 193 | Sum of `record.parts` |
| Distinct part types (`concept_id`) | 10 (+2 `None`) | `arch, brick, cylinder, inverted-half-arch, panel, plate, quarter-circle-tile, quarter-cylinder, slope, tile` |
| Distinct type+shape | 43 | e.g. `brick:1x2`, `brick:2x4`, `plate:6x5` |
| Distinct type+colour+shape | 46 | The usable "fully specified" concept count |
| Distinct colours produced | 7 | black, blue, brown, dark green, green, red, yellow |
| Distinct shape strings | 28 | 2- and 3-dimensional |
| Fully specified occurrences (colour+shape+type) | **98 / 193 (51%)** | 46 distinct concepts |
| No colour | **93 / 193 (48%)** | 71 of these still have a shape |
| No shape | 23 / 193 (12%) | e.g. `brick`, `arch`, `tile` |
| No count | **59 / 193 (31%)** | Mostly anchor references |
| No `concept_id` | 2 / 193 | Colour-only or untyped fragments (`green`, `dark green 4x3`) |
| Records with unresolved-reference review | **71 / 109** | `_UNRESOLVED_REF` (`:265-273`), review note (`:601-604`) |

Type distribution over occurrences (from `concept_id`): brick 62, plate 42, inverted-half-arch 32, arch 17, tile 15, quarter-circle-tile 10, quarter-cylinder 5, panel 5, slope 2, cylinder 1, `None` 2. The long tail is small: the ten types cover the whole build, which is why a hand-reviewed vocabulary is realistic.

### Book 2 text: merged vocabulary (added later)

The Book 2 text changes the vocabulary size but not the method:

| Measure | Book 1 | Book 2 | Union |
|---|---|---|---|
| Fully specified `(type, colour, dims)` concepts | 46 | 69 | **112** (3 shared) |
| Part occurrences | 193 | 286 | — |
| Parsed part types | 10 | 6 | 8 across the union |
| Steps / pieces | 63 / 184 | 104 / 265 | — |
| Bags | 1–3 | 4–8 | 1–8 |
| Sub-builds | n/a | 5 | 5 |

Book 2 types parsed are only `brick, gear, jumper-plate, plate, slope, tile`; its prose also uses **axle, pin, bush/bushing, rack gear, motor, hub, colour sensor, lift-arm, axle/pin connector, beam**, which the current `_PART_TYPES` does not classify. So the union's 112 concepts are a **naming seed**, not the full vocabulary: the mechanical/electronic terms must be added before their affordances can fire. The same normalisation defects recur (`tan`, `light brown`, `dark brown`, `light green`, compound types, `Bag 0.`, sub-build step collisions); see `docs/research/2026-12-04-book2-text-instructions.md`.

### What the prose actually says (and where the parser loses it)

The opening page is itself a small controlled vocabulary — it defines "Plate", "Tile", "Jumper plate", "Stud", "Anti-stud", "Vertically/Horizontally", "That one/ppp = previously placed piece" (`data/raw/build-text-1/pages.json:22`). It also states the build is **184 pieces, 63 steps** (`pages.json:58`). That sentence is the author's own scope statement, and it is a useful check on any derived inventory.

The parser's colour list is incomplete relative to the prose. Terms present in the text but absent from `_COLOURS` (`:158-172`):

| Term | Occurrences in prose | Parsed as |
|---|---|---|
| `tan` | 9 | `colour=None` (not recognised) |
| `light brown` | 8 | `brown` (modifier dropped) |
| `dark brown` | 6 | `brown` (modifier dropped) |
| `light green` | 6 | `green` (modifier dropped) |

So the real colour vocabulary is larger than the 7 values the parser emits. This is a normalisation defect, not a source limitation: the prose distinguishes tan / light brown / dark brown / light green, and a taxonomy should preserve those as aliases or distinct values.

The type taxonomy is also **compound**, and the parser flattens it. Prose contains `slope brick` 15×, `tall slope` 8×, `double slope` 6×, `macaroni tile` 6×, `jumper plate` 1×, `technic connector` 2×. `_PART_TYPES` is ordered so `brick` wins over `slope` (`:174-192`); consequently "2x2x2 tall slope brick" is emitted as `2x2x2 brick` and "brown 2x2 double slope brick" as `brown 2x2 brick`. A useful taxonomy needs composite type keys (`slope_brick`, `macaroni_tile`, `inverted_half_arch`, `quarter_circle_tile`) rather than one flat token.

Dimension parsing has a similar edge: `_DIMENSION = \b(\d+)x(\d+)(?:x(\d+))?\b` (`:173`) does not match the one spaced `16 x 16 plate` in the prose, producing a spurious `count=16` from `_count_of`. A normaliser must accept `N x N` spacing.

### Counts and over-inclusion

The prose cannot reconstruct the stated 184 pieces by naive summation:

- Sum of all explicit counts = **670**, inflated by `501` from "Bricks for the Blind is a registered tax exempt 501(c)(3) corporation", `16` from the spaced `16 x 16`, and descriptive numbers (five half-arches, four pairs).
- Excluding counts above 3 gives **144** explicit units, while **59** occurrences have no count. Neither total is the 184-piece inventory.
- 47 steps mention one part, 40 mention two, 14 mention three, and 3 mention none; the distribution is shaped by anchor references, not by parts added.

Anchor over-inclusion is systematic, not occasional:

- Step 1: `[green 16x16 plate ×1, red 2x2 brick ×1]`, but the callout shows one `1×` (the red brick). The 16×16 is the base from bag 0.
- Step 21: 11 occurrences (brown 1×1 quarter-circle tiles, tan 2×2 macaroni tiles, 1×2 inverted-half-arch anchors, the 16×16 plate) versus visual callout `1×, 2×, 3×` — three thumbnails.
- Step 36: text lists the brown 1×10 plate **and** the previously placed 2×3 plate; visual callout lists `1×` for the new plate.
- Step 41: text extracts count 1 for the brown 1×12 brick; the callout lists `2×`, because the prose says "Repeat symmetrically on the right side."

Ambiguous reference is pervasive: `previous` 64×, `repeat symmetrically` 22×, `this piece` 18×, `another` 16×, `each of the two` 1×. The parser correctly flags 71 records, but a taxonomy alone does not resolve these; it needs a "new vs anchor vs repeat" role and explicit expansion rules.

### Visual OCR: what a vocabulary could match against

Block inventory over both books:

| Book | pages | image blocks | image blocks with text | type/colour words in image text | pages with clean count tokens |
|---|---|---|---|---|---|
| `build-visual-1` | 64 | 76 | 74 | **0 colour, 0 type** | 39 clean / 4 noisy / 21 none |
| `build-visual-2` | 64 | 84 | 81 | 0 colour, 0 type (spot check) | Counts present but noisier |

Representative callout text:

- `page-3.json:19`: `"8 1X 1"` — step 1's single `1×` count plus two garbage digits.
- `page-7.json`: `"8 88888888881X 2×1x"` — a run of count-like tokens inside one merged block.
- `page-23.json`: three tokens `1×, 2×, 3×`, matching the three thumbnails in the callout.
- `page-38.json:55`: `"oocccccooo 2× 36 OO の 2× 37 90 YOOO"` — counts 2× and 2× merged with step labels 36/37.
- `build-visual-2` `page-10.json`: `"1×1X 1X 0o001X 1oa91X"` — no recoverable structure.

The critical point: OCR yields **counts** and sometimes **step numbers**, but does not yield the words `brick`, `plate`, `tile`, or any colour. A vocabulary of types/colours therefore cannot be matched against OCR text tokens; it can only be matched against the *expected* step, or against pixels. The visual callout blocks are also merged (one bbox for the whole callout panel, not per thumbnail), so a token run cannot be assigned to a specific part without layout/vision.

## The visual-2 part inventory (pp. 60–64)

`build-visual-2` pages 60–63 are a **full part inventory**; page 64 is the credits/trademark page. This was verified by viewing the rendered PNGs directly, not from the OCR text.

| Page | Colour groups | Example entries (count + element ID) |
|---|---|---|
| 60 | tan / brown / red / blue / yellow | `4x 306201`, `1x 6092950`, `2x 4624223`, `1x 6448535`, `4x 4633914`, `2x 6271820` |
| 61 | black + green | `2x 6416838`, `4x 306228`, `1x 6397826`, `2x 370526`, `4x 6115616`, `7x 4112838` |
| 62 | green + brown | `2x 6446106`, `8x 6301284`, `7x 6487946`, `8x 6328137`, `1x 6540221`, `2x 6582498` |
| 63 | grey / pink / dark-brown / yellow, plus LEGO service panel | `6x 4211807`, `4x 6230582`, `14x 6058257`, `13x 6043656`, `2x 6313188` |

Each thumbnail is a rendered part image with an `Nx` count and an element ID printed beneath or beside it. Parts are grouped by colour, not by bag or step. The inventory spans the colour families of both books — tan/brown/red/blue/yellow and black/green/grey/pink/dark-brown — so it is most likely the **whole Explore Set** rather than Book 2 alone. It clearly includes large green plates/leaves and the brown/tan families used in Book 1, but exact coverage of every Book 1 concept is **unverified** until the grid is extracted and dimensions/colours are matched.

### Why it matters

- It is the **closest thing to a bill of materials** in the corpus: whole-set counts and element IDs, which the text build does not provide. It can seed a reviewed `PartConcept` registry with `element_id`, `count`, `colour`, and thumbnail crop.
- It supplies **canonical counts** for validation: summing the inventory should reconcile to the set's stated piece total (not necessarily the Book 1 "184 pieces" figure, which is a single-book count) and can cross-check the per-step callout totals.
- It supplies **colour thumbnails**, which is exactly where the text is weakest (93/193 occurrences have no colour) and where the per-step callouts have no colour words at all.
- Element IDs are **source-stated**, not inferred. Spec 0011 forbids inferring official LEGO IDs from appearance, but a printed ID may be stored with provenance and review.

### The catch: the current OCR cannot parse the grid

The four inventory pages are image-only in the OCR JSON:

- `page-60.json` is a single `image` block (`confidence 0.8904`) whose text runs counts, IDs, and garbage together: `"4×3062011x 0oo07x 41139164×41143064×6206148…"`.
- `page-61.json` is one block with `"0000000004×9oOCD 2x 64168384×306228…"`.
- `page-62.json` has three tiny image fragments (`"88887x"` etc.), and `page-63.json` has **no** image text at all.
- There are **no per-thumbnail bboxes or word spans** for the grid, so a token cannot be tied to a specific part.

Reliable extraction therefore needs **per-thumbnail layout/vision or manual curation**, not the current OCR. The regular grid (rows/columns of thumbnails) is a good candidate for a targeted layout pass or a vision model asked for `(row, column, count, element_id)` observations, run first on a sample and reviewed. This is an extraction problem, not a missing-source problem: the inventory exists and is legible to a human.

### Circled numbers (open question)

Some thumbnails carry a **circled number** — observed `3`, `4`, `6`, `8`, `9`, `15` (e.g. page 60 has 6, 3 and 15; page 61 has 9, 4 and 8). This is plausibly a **bag/section indicator** or a build grouping, which would be very useful for bag-scoped manifests, but it is **not confirmed**. Treat it as an open question: record the circled number and its bbox during extraction, but do not use it to assign bags until it is verified against the bag ranges or the physical kit.

## Bag-set scoping

### Bag → group → step-range structure

The physical kit is a **bag set**. The **core Explore Set has six bags**: Book 1 = bags 1–3, Book 2 = bags 4–6 for the three creatures (engineering book pp. 9–10). The Book 2 text also builds **bag 7** (minifigures + lift research device) and **bag 8** (hub/sensor frame); the engineering book separately mentions bag 7 (lifting platform, p16), bag 8 (research device, p19), and prototyping bags 9–13 (p18). Treat bags 7–8 as **extra builds inside Book 2** and bags 9–13 as **prototyping outside the core six**. The taxonomy is therefore not "all parts in the project" but **per-project *and* per-bag/group**: a part occurrence should be attributable to the bag/group that physically supplies it, because that is the layer the child opens and the layer retrieval should present.

The detailed tables below are **BK1 (Book 1, bags 1–3)**. Book 2's core bags are 4–6, with bags 7–8 as extra builds inside Book 2. The whole-set inventory on visual-2 pp. 60–63 gives counts but is not visibly split by bag, so per-bag allocation still needs the step ranges, the unverified circled numbers, and review.

From the summary on `data/raw/build-text-1/pages.json` pages 1–2 and the in-instruction `Group N.` / `Bag N.` headers (BK1):

| Bag | Groups in summary | Steps | Records | Part mentions | Fully specified concepts |
|---|---|---|---|---|---|
| 1 | 1–3, plus colour-split group 4 | 1–22 | 47 | 96 | 18 |
| 2 | 5–7 | 23–54 | 47 | 76 | 31 |
| 3 | 8–9 | 55–63 | 15 | 21 | 4 |

| Group | Bag | Summary step range | Parser step range | Records | Part mentions | Contents named in the summary |
|---|---|---|---|---|---|---|
| 1 | 1 | 1–6 | 1–6 | 14 | 21 | "Include a green 16x16 plate from bag 0" |
| 2 | 1 | 7–14 | 7–14 | 17 | 44 | none |
| 3 | 1 | 15–22, excluding step 21 | 15–20 | 8 | 12 | none |
| 4 | 1 | step 21 | 21–22 (over-extended) | 8 | 19 | "a brown 1x1 quarter circle tile from the next step" |
| 5 | 2 | 23–30 | 23–30 | 12 | 23 | "Include two brown 3x3x5 quarter cylinders with 1x2 arch tops from bag 0" |
| 6 | 2 | 31–43 | 31–43 | 18 | 28 | same bag-0 supplement |
| 7 | 2 | 44–54 | 44–54 | 17 | 25 | none |
| 8 | 3 | 55–61 | 55–61 | 11 | 14 | none |
| 9 | 3 | 62–63 | 62–63 | 4 | 7 | none |

**Why this matters for the taxonomy:**

- A child opens **one bag at a time**, so retrieval should be able to answer "what is in bag 2?" and "which parts do I need for steps 23–54?" without surfacing parts that are still sealed. That is a different question from "all parts in the project".
- Availability is **phase-scoped**: bag 1 covers steps 1–22, bag 2 steps 23–54, bag 3 steps 55–63, with bag 0 supplying large pieces. The candidate part set for a step is bounded by the open bag plus bag 0 — exactly the constraint a noisy OCR needs.
- **Colour sorting means a group is not always a clean step range** (group 4 is the split for step 21), so group attribution needs review rather than a simple step-range lookup.

Two structural details matter:

- **Group 4 is a colour-split, not a normal contiguous group.** The bag-1 heading says "3 groups of bricks", yet there are four group labels: group 3 covers steps 15–22 "*not including* the brown 1x1 quarter circle tile from step 21", and group 4 exists only because the sorting instructions split colours across groups so the builder can tell them apart (`pages.json:22`). The actual instructions insert "Group 4 contains a brown 1x1 quarter circle tile from the next step." (`pages.json`, p4), and step 21.1 says "from group 4".
- **The parser over-extends group 4 to step 22.** There is no "return to group 3" line, so `parse_text_steps` keeps `group=4` through step 22; the summary says group 3 is steps 15–22 excluding 21 and group 4 is step 21 only. Group attribution from prose is therefore approximate and needs review.

### What the committed code captures vs what is missing

Captured:

- `StepRecord.bag` and `.group` exist (`step_records.py:102-104`) and are populated for **109/109** records (bag 1 = 47, bag 2 = 47, bag 3 = 15; groups 1–9).
- `parse_text_steps` builds the group→bag map from the summary ("Bag 1 … Group 1 …", `:508-523`) and resolves each group header against it (`:621-625`). This is why group 4 correctly resolves to bag 1 even though group 4 has no "Bag 1" heading of its own.
- The build chunk can carry `bag`/`group` metadata, so retrieval can filter by bag today.

Missing:

- **No per-bag or per-group part manifest.** There is no `PartManifest`/`BagContents` type, no bag-level concept list, and no count per bag. `StepRecord.parts` is per step, and `bag`/`group` are just integers on the step.
- **No concept→bag/group supply mapping.** Nothing says "this brown 2×2 brick is supplied in bag 1, group 2". All 193 occurrences inherit their step's bag/group; they are not attributed to a supplying group.
- **No bag 0.** The intro says "some large pieces from bag 0"; the explicit bag-0 items are 1 green 16×16 plate (group 1) and 2+2 brown 3×3×5 quarter cylinders (groups 5 and 6) = 5 units. Bag 0 has no record and no model.
- **No per-bag counts.** The only stated total in the text is 184 pieces for the Book 1 build (`pages.json:58`); no bag or group states a piece count. The visual-2 inventory gives whole-set counts but is not visibly split by bag.

### Are the text instructions sufficient to derive each bag's manifest?

**No, not directly from the text.** The summary is a *sorting guide*, not a parts list:

- **9/9 groups state a step range.**
- **3/9 groups name any part at all** (groups 1, 5, 6), and all three are `Include … from bag 0` supplements — large pieces stored outside the numbered bag.
- **0/9 groups list the bag's own contents.**
- **0/3 BK1 bags state a piece count.**

What can be derived from text is a *mention aggregate* per bag (96 / 76 / 21 occurrences; 18 / 31 / 4 fully specified concepts). That is not a manifest: it double-counts anchors, and it is not a partition. Seven fully specified concepts appear in both bag 1 and bag 2 (brown 1×2, brown 2×2, brown 2×4, dark green 2×6, green 1×1, green 1×3×3 inverted half arch, brown 3×3 plate), so bag membership is a **supply location**, not a concept identity. A project-level concept can be supplied from more than one bag.

The whole-set counts therefore come from the **visual-2 inventory (pp. 60–63)**, and the per-bag allocation comes from the text step ranges plus review (and possibly the circled numbers). The text supplies the *names* and the *ranges*; the inventory supplies the *counts and element IDs*; the physical bag/group supplies the *availability boundary*. A per-step manifest still has to be validated against the callouts, but it is no longer derived from text counts.

### How bag sets help denoise/validate the visual OCR

- **Section boundaries.** Visual-1 has bag dividers at pages 2, 25 and 53 (and a final assembly page at 63), matching the text ranges. They segment the 63-step build into three coarse blocks. However, the OCR contains **no `Bag N` text** on any page (0/64 in the prior audit); the dividers are images. The boundary must come from the reviewed page→step map, not from OCR.
- **Inventory as the whole-set anchor.** Visual-2 pp. 60–63 give one count per part for the whole set. That is the expected total against which per-step callouts can be reconciled, and it avoids deriving counts from the text's anchor-heavy mentions.
- **Circled numbers (unverified).** Some inventory thumbnails carry circled numbers (`3`, `4`, `6`, `8`, `9`, `15`). If these turn out to be bag/section keys, they would let the whole-set inventory be allocated to bags without guessing; until verified, record them but do not use them as bag facts.
- **Candidate pruning.** Once a page is mapped to a printed step, its bag narrows the candidate vocabulary: steps 1–22 can only use bag-1 (plus bag-0) concepts, steps 23–54 only bag-2 (plus bag-0), steps 55–63 only bag-3. That prunes the expected part set per page and makes a cleaned OCR count token easier to accept or reject.
- **Limits.** Bag scope prunes but does **not** uniquely identify: seven fully specified concepts recur across bags 1 and 2, the dividers give only three coarse sections (not nine group boundaries), and groups share pages with no separators. The inventory is whole-set, not bag-split, so it cannot by itself say "this part is in bag 2". Group-level scoping is mostly useful for retrieval ("what is in group 5?") and for review, not as an OCR key.

## The "engineering book" question

Searched the repo for engineering/notebook/design-book references:

- `data/manifest.json:35-39` lists `Session Material/bioglow-student-engineering-book.pdf`, 32 pages, sha256 `5435cc…1083b`, kind `pdf`.
- `src/bioglow/ingest/pdf.py:21` maps it to doc ID `student-engineering-book`; `:49` treats "engineering notebook" as a curriculum phrase.
- `docs/spec/0002-ingestion-spec.md:28` lists the same 32-page doc; `docs/spec/0010-curriculum-content-spec.md:28` and `docs/spec/0008-evaluation-spec.md:28` refer to "Engineering Notebook page 27" as a session task.

The extracted text (`data/raw/student-engineering-book/pages.json`, 32 pages) contains **no part inventory**. Its build-related lines are instructions to use the *other* books:

- p9: "Build the tree model from the Explore Set using Book 1 and Bags 1-3."
- p10: "Use Book 2 and Bags 4-6 to build the animals in the Explore Set."
- p16: "Use the building instructions in Book 2 and Bag 7 to build the lifting platform."
- p19: "Use the building instructions in Book 2 and bag 8 to build the research device."
- p18: prototyping pieces / Bags 9-13 (extra builds).

**Assumption used:** "the engineering book" is this student workbook, and the owner is using it loosely to mean the official build documentation. It has no parts list, but **the corpus does contain one elsewhere**: `build-visual-2` pp. 60–63 (see the section above). So the engineering book is not the source of the taxonomy; it is the source of the **bag/project boundary** (Book 1 = bags 1–3; Book 2 = bags 4–6 for the creatures, 7–8 for the lift/research builds; bags 9–13 prototyping). The naming/dimension layer is `build-text-1` **and, now supplied, `bioglow-building-instrction-Text-2.pdf`**; the count/element-ID layer is the visual-2 inventory. If a different engineering/design book exists outside the repo, it was not supplied and is not used here.

## Using the vocabulary to denoise visual OCR

The inventory changes the order of work: **extract the inventory first**, then use it as the count/ID anchor for the per-step callouts. A realistic pipeline, and its limits:

**1. Inventory extraction (highest value, highest effort).** Segment the thumbnail grid on visual-2 pp. 60–63 and record, per thumbnail: `(page, row, column, count, element_id, colour, bbox, crop_path)`. The grid is regular, so a targeted layout pass or a constrained vision prompt is viable; run it on one page first and review against the PNG. This yields the whole-set bill of materials the text cannot. Store as a reviewed `PartInventory` record with source provenance (BKS-02/BKS-03).

**2. Token normalisation of callouts (high value, low cost).** Normalise `1X`, `1x`, `1×`, `IX`, `2X` to integer counts; split merged runs like `"2×1x"` into `[2, 1]`; drop non-numeric runs (`oocccccooo`, `YOOO`, `888`). This cleans the per-step callout text and is independent of the taxonomy.

**3. Plausibility filtering with inventory counts (medium value).** The inventory gives the whole-set count per part, so a per-step callout token is plausible only if it is a small integer consistent with the step's share of that part (almost all per-step quantities are 1–2). A token like `54882` or `522` is implausible and can be rejected. This is a strong, cheap constraint; it no longer depends on deriving counts from text.

**4. Bag/step-range candidate pruning (medium value, cheap).** Once a page is mapped to a printed step, the text bag/group ranges restrict the candidate vocabulary: steps 1–22 → bag 1 + bag 0; 23–54 → bag 2 + bag 0; 55–63 → bag 3 (BK1). This prunes the expected part set and makes a cleaned count token easier to accept or reject. It needs the page→step map and a bag-scoped registry.

**5. Step-level expected-set matching (medium value, conditional).** Once the page→printed-step map from `docs/research/2026-12-04-parts-to-image-mapping.md` exists, each page has an expected part set (inventory concept ∩ bag range ∩ step semantics). Compare the cleaned OCR count multiset to it. The earlier text-only version matched on only 4/35 pages; an inventory-seeded expected set should do better, but it should still be a `needs_review` signal, never an auto-correction.

**6. Fuzzy/synonym matching against OCR text (low value here).** Fuzzy matching would help if OCR emitted `brck` or `plat`, but it emits no type/colour words at all. Vocabulary-driven fuzzy matching is therefore not the lever for this corpus. It becomes useful only after targeted vision produces type/colour observations.

**7. Colour recovery from inventory thumbnails (high value).** 93/193 text occurrences have no colour, and the callout OCR has none. The inventory thumbnails are colour-grouped, so the colour can be taken from the inventory page (with the element ID as a cross-check) rather than guessed from text. Store as a reviewed observation with the crop.

**8. Vocabulary as a vision prior (medium value).** Because the inventory + text give the candidate set for a step (e.g. brown 2×2 brick, green 1×3×3 inverted half arch), a targeted vision prompt can be constrained to those concepts instead of open-ended identification. This is exactly the "vision only for unresolved image-grounded fields" direction in spec 0011 (`:29-32`, BKS-08).

**Limits to state plainly:** the inventory pages are also merged `image` blocks in the current OCR, so the grid must be segmented by layout/vision or curated by hand; the per-step callout text is merged into whole-panel `image` blocks, so tokens cannot be bound to thumbnails without sub-block layout or vision; there are no type/colour words in the callout OCR to match. The inventory fixes the *missing-source* problem (counts, IDs, colours now exist); it does not fix the *parsing* problem (the OCR does not expose the grid).

## Per-project scoping

The two builds must not share a vocabulary or an ID space, but they are part of the **same core six-bag Explore Set**:

- `build-text-1` + `build-visual-1` = **Book 1 / Bags 1–3**, the 63-step tree, 184 pieces.
- `build-visual-2` = **Book 2 / Bags 4–8** (core creatures 4–6; lift device + minifigures 7; hub/sensor frame 8), with its own steps 1–7+ on pages 4/40. Bags 9–13 are prototyping, per the engineering book. Book 2 **now has a text companion**: `bioglow-building-instrction-Text-2.pdf` (265 pieces, 104 steps, 5 sub-builds).
- The visual-2 inventory (pp. 60–63) appears to cover the **whole core set (bags 1–6)**, not just Book 2, because it spans both books' colour families. Treat that as a working assumption until the inventory is extracted and matched to BK1 concepts.
- A global `part:brick` would merge the two builds' concepts and any future book's. That is acceptable as a *category*, but not as the authoritative concept identity.

Recommended scoping keys (two levels, not one):

- **Concept identity is project-level:** `concept_key = {project_id}:{element_id}` (or `{project_id}:{type}:{dimensions}:{colour}` when no element ID is available), e.g. `bk1:306201` / `bk1:brick:2x2:brown`. Store `element_id`, `type`, `colour`, `dimensions`, `count` and `aliases` (source strings such as `brown 2x2 brick`, `2x2 brown brick`, `brown 2x2 brick from bag 1`). Keep it project-level so the same brick supplied in two bags is the *same* concept.
- **Supply location is bag/group-level:** `manifest_key = {project_id}:{bag}:{group}:{concept_key}` with a count (e.g. `bk1:bag1:group2:bk1:brick:2x2:brown → 4`). This is the physical packaging layer and can list the same concept in more than one bag/group. Only this layer should answer "what is in bag 2 / group 5?".
- Add `project_id`/`build_id` to both: `bk1`, `bk2`. Derive it from the document pair / manifest SHA, not from a page number.
- Keep category-level types global if useful (`brick`, `plate`), but scope concepts, aliases and manifests. `StepRecord.doc_id`/`book` already provide the occurrence-side scope (`step_records.py:95-104`); the missing piece is the registry-side scope and the bag manifest.
- **BK1 and BK2 must not share bag manifests.** BK1 = bags 1–3 plus bag 0; BK2 = bags 4–6 core creatures, plus 7–8 as extra builds inside Book 2, with 9–13 prototyping (per the engineering book, pp. 9–10, 16, 18, 19). Bag numbering continues across the core set (1–3 then 4–6), but a future project could restart it, so the manifest key must include `project_id`.
- Store the text↔visual pairing explicitly (`text_doc_id`↔`visual_doc_id`) so a taxonomy lookup cannot pull BK2 aliases or bags into a BK1 step.

## Gaps & risks

1. **No structured taxonomy artifact or alias store exists in-repo.** The inventory exists as an image, not data; the only machine-readable vocabulary is the prose plus the parser's 10-type/13-colour constants. Spec 0011 asks for aliases (`:66-67`) but no code or data implements them. Building the registry is net-new work.
2. **Text is a mention list, not a bill of materials.** Anchor over-inclusion (step 1, 21, 36), symmetric repeats ("repeat symmetrically" 22×), and "each of the two" undercounts mean counts derived from text will disagree with the callouts. Measured: 4/35 exact count matches today.
3. **Colour is incomplete and inconsistently normalised in text.** 93/193 occurrences lack colour; `tan`, `light brown`, `dark brown`, `light green` are dropped or merged by `_COLOURS`.
4. **Compound types are flattened.** `slope brick`, `tall slope`, `double slope`, `macaroni tile`, `inverted half arch` need composite keys; the current ordered-substring matcher misclassifies slope bricks as bricks.
5. **Dimension parsing misses spacing** (`16 x 16`) and produces a spurious count.
6. **Per-step callout OCR provides counts, not names.** 0/74 text-bearing `image` blocks in visual-1 carry type or colour words; callouts are merged into one block. Vocabulary cannot directly parse them.
7. **Step key is still the page number.** The committed visual `step` is a page-number detector (see prior note); any vocabulary validation depends on the reviewed page→printed-step map, which is not committed.
8. **The inventory is image-only and OCR collapses the page.** `page-60.json` is one `image` block with counts, IDs, and garbage concatenated; `page-61.json` is similar; pages 62–63 have almost no text. There are no per-thumbnail bboxes or word spans for the grid.
9. **Inventory extraction needs layout/vision or manual review.** The grid is regular and legible to a human, but the current OCR cannot bind a count/element ID to a thumbnail. A per-thumbnail layout pass or a constrained vision prompt, run on a sample and reviewed, is required.
10. **Inventory coverage of Book 1 is unverified.** The inventory spans both books' colour families and includes large green plates/leaves and tan/brown parts, so it is likely the whole core set (bags 1–6), but exact BK1 coverage must be checked concept by concept.
11. **Circled numbers are unverified.** `3`, `4`, `6`, `8`, `9`, `15` appear next to some inventory thumbnails; they may be bag/section keys, but do not use them to assign bags until confirmed.
12. **Licence/source concerns.** The text PDF is a Bricks-for-the-Blind adaptation; the engineering book and inventory are FIRST/LEGO copyrighted. Store only derived vocabulary (type/colour/dimension/count/element ID) with source locators, not reproduced page images or full copyrighted pages, and keep rights status from the manifest/ingestion contract (`docs/spec/0002-ingestion-spec.md`, design record §16).
13. **Review burden.** 46 text concepts plus a multi-page inventory are tractable, but normalising colours, compound types, aliases, element IDs, and the bag split is manual. Budget a reviewed seed list plus per-build QA, not a fully automatic extractor.
14. **Printed element IDs are source-stated but OCR-garbled.** An ID printed on the inventory page may be stored (it is evidence, not inference), but the current OCR runs IDs into counts (`4×306201…`). Only store an ID after it is read from the image and reviewed; never infer an unprinted ID (spec 0011 Out of Scope `:148-159`).
15. **No per-bag/group manifests exist.** The inventory is whole-set, not bag-split; the text states 9 step ranges but only 3 bag-0 `Include` notes, 0/9 groups list their own contents and 0/3 BK1 bags state a count. Per-bag allocation still needs the step ranges, circled numbers, and review.
16. **Group attribution is approximate.** Group 4 is a colour-split for step 21, but with no "return to group 3" line the parser assigns step 22 to group 4; the summary says group 3 = steps 15–22 excluding 21. Bag 0 has no record and only 5 explicit units (1 plate + 4 quarter cylinders).
17. **Bag numbering spans the core set, not the project.** BK1 = bags 1–3; BK2 = bags 4–6 core creatures, 7–8 extra builds inside Book 2, and 9–13 prototyping. A manifest key without `project_id` would break if a future project restarts at bag 1.

## Recommended approach

The inventory is now the seed, so the work starts there, not with text-derived counting. Ordered by cost/benefit, mapped to spec 0011 / T-009:

1. **Extract the visual-2 inventory (pp. 60–63) into a reviewed `PartInventory` record (highest value, highest effort).** Segment the thumbnail grid and record one row per thumbnail: `(project_id, page, row, column, count, element_id, colour, circled_number?, bbox, crop_path, review_state)`. The grid is regular, so a targeted layout pass or a constrained vision prompt (asked for `row, column, count, element_id`) is viable; run it on page 60 first and compare against the PNG before scaling. Store printed element IDs and counts as source-stated with provenance; never infer an unprinted ID. **Maps to:** spec 0011 evidence (`:78-90`), BKS-02/BKS-03 (`:138`), ADR-0010.
2. **Build a reviewed `PartConcept` registry seeded from the inventory and matched to text concepts.** For each inventory entry, match to a text `(type, dimensions, colour)` concept; the inventory supplies `element_id`, canonical `count`, colour thumbnail and crop, the text supplies type/name/dimensions and aliases. Normalise colours (`tan`, `light brown`, `dark brown`, `light green`), compound types (`slope_brick`, `macaroni_tile`), and spacing in dimensions. Where an inventory entry has no text match, keep it inventory-only with the type unresolved pending review rather than guessing. Store as a versioned JSON artifact with a loader, `project_id`, and `aliases`, not as ad-hoc parser strings. **Maps to:** spec 0011 "part concept" (`:64-70`), BKS-02/BKS-10 (`:138,146`).
3. **Allocate the whole-set inventory to bags/groups as a supply layer.** Add a `PartSupply`/`BagManifest` record keyed `(project_id, bag, group, concept_key)` with a count and source locator; include `bag 0` for large pieces. Seed the split from the bag/group step ranges (and the 3 explicit `Include … from bag 0` notes), use the unverified circled numbers only as a cross-check, and validate against the per-step callouts. Keep concept identity project-level so a concept supplied in two bags stays one concept. **Maps to:** spec 0011 occurrence/concept split (`:64-76`), BKS-02/BKS-03; the owner's bag-set model.
4. **Separate "new part added" from "anchor/repeat" (accuracy lever for step semantics).** Add a role to `PartOccurrence` (`new`/`anchor`/`repeat`/`unknown`) or a `new_in_step` flag; resolve `another` and `repeat symmetrically` into explicit count multipliers where the prose is unambiguous; keep "each of the two" and "previous piece" as unresolved with a review state. This is what lets text occurrences be compared to the inventory totals and callout counts. **Maps to:** BKS-04 (`:140`), spec 0011 review state (`:78-90`).
5. **Recover the reviewed page→printed-step map** (from the prior note) and use it to scope vocabulary lookups and bag boundaries. Without it, visual records still carry the page number as `step` and the bag dividers cannot be used. **Maps to:** BKS-01/BKS-05 (`:137,141`), spec 0002 §4.2.
6. **Use the inventory + registry to clean and validate callout OCR.** Normalise `N×` tokens, reject implausible tokens using the inventory's per-part totals and the per-step plausibility range, compare the cleaned multiset to the expected new-part set, and emit `needs_review` on mismatch. Report precision/recall on the existing 10-page QA sample. Do not auto-rewrite OCR. **Maps to:** BKS-05 (`:141`), BKS-08 (`:144`).
7. **Targeted vision only where the inventory and text still leave a gap.** For colourless text occurrences or unmatched inventory thumbnails, run a constrained vision prompt over the candidate vocabulary; store as `VisualObservation(needs_review)` (`step_records.py:85-92`). **Maps to:** BKS-08, spec 0011 vision boundary (`:29-32`).
8. **Do not build an external LEGO catalogue beyond the printed IDs, and do not cross-build IDs.** Keep the registry project-scoped and source-stated. **Maps to:** spec 0011 Out of Scope (`:148-159`).

Suggested ticket: a child issue under T-009 (or a new `T-0xx "Part inventory, concept registry and bag manifests"`) covering steps 1–3 and the reviewed artifact, with step 6 as an evaluation task on the 10-page sample. Spec 0011's existing BKS-02/BKS-03/BKS-04/BKS-10 already cover most of the contract; if the inventory and concept registry are adopted as first-class artifacts, propose a BKS-11 for "per-project part inventory, concept registry and bag/group manifest with element IDs, aliases and source refs" rather than silently expanding scope.

## Verdict

**Yes — with a correction to where the authority lives.** The corpus **does** contain a bill of materials: `build-visual-2` pp. 60–63 give whole-set counts, LEGO element IDs and colour thumbnails, grouped by colour. That is the canonical count/ID layer and the right seed for the taxonomy. But it is **image-only**, and the current OCR collapses each page into one merged `image` block, so it must be extracted by layout/vision or curated by hand before it can be used. Text-only count derivation is no longer necessary.

The realistic division of labour is a **three-source fusion**, not one authoritative book:

- **`build-visual-2` inventory (pp. 60–63):** canonical per-part counts, printed element IDs and colour thumbnails for the whole set.
- **Text build (`build-text-1`):** part names, dimensions, colours where stated, aliases, and step/bag/group semantics — but **not** the bill of materials. It remains partial (93/193 occurrences lack colour, 59/193 lack count, 71/109 records have unresolved references) and anchor-heavy, so its counts are a mention aggregate, not a manifest.
- **Per-step visual callouts:** per-step quantity, still noisy and without type/colour words — a validation signal, not an identity source.

Keep every field source-tagged, scope identity by `(project, concept)` (or `(project, element_id)`), scope supply by `(project, bag, group, concept)`, and keep unresolved references unresolved. Core Explore Set = bags 1–6 (Book 1 = 1–3, Book 2 = 4–6 creatures), with bags 7–8 as extra builds inside Book 2 and 9–13 as prototyping; per-bag split of the whole-set inventory still needs step ranges plus review, and the circled numbers are an open question, not a bag key.

## Sources examined

- Code: `src/bioglow/ingest/step_records.py` (committed at `54c9a66`, unmodified in working tree; `PartOccurrence` `:45-55`, `FactEvidence` `:35-42`, `StepRecord` `:94-112`, `parse_text_steps` `:494-643`, `_extract_parts` `:332-368`, `_COLOURS` `:158-172`, `_PART_TYPES` `:174-192`, `_count_of` `:311-329`, `uses_part` `:576-600`, `parse_visual_page` `:646-704`, `extract_build_records` `:707-751`, `verbalize` `:754-787`); `src/bioglow/ingest/build_steps.py`, `src/bioglow/ingest/ocr_worker.py`, `src/bioglow/ingest/pdf.py:21,49` (working tree / HEAD as noted).
- Specs/records: `docs/spec/0011-build-step-knowledge-schema.md` (part concept `:64-76`, evidence `:78-90`, BKS-02/03/04/08/10 `:138-146`, out of scope `:148-159`); `docs/adr/0010-source-located-build-knowledge.md`; `docs/spec/0002-ingestion-spec.md` §§4.2, 5, 6 (`:77-159`); `docs/spec/0010-curriculum-content-spec.md` §8 and `:28`; `docs/spec/0008-evaluation-spec.md:28`; `docs/tickets/T-009-build-step-records-vision-captions-and-build-mode-assets.md`; `docs/research/2026-12-04-parts-to-image-mapping.md` and `2026-12-03-legorag-vision-caption-need.md`.
- Data: `data/manifest.json:35-39`; `data/raw/build-text-1/pages.json` (p1 glossary, sorting instructions and 184-piece/63-step statement `:22,58`; p1–2 bag/group summary; p4 "Group 4 contains a brown 1x1 quarter circle tile from the next step"; p5/p8 `Bag 2.`/`Bag 3.` headers); `data/raw/student-engineering-book/pages.json` (pp. 9, 10, 16, 18, 19); `data/raw/build-visual-1/page-2.json`, `page-25.json`, `page-53.json` (bag dividers; no `Bag N` text), `page-3.json:19`, `page-7.json`, `page-23.json`, `page-38.json:55`; `data/raw/build-visual-2/page-4.json`, `page-10.json`; the inventory pages `data/raw/build-visual-2/page-60.png`–`page-64.png` and their OCR `page-60.json`–`page-64.json`; `data/raw/build-text-1/records.jsonl` (9 page records); `data/chunks/build-text-1.jsonl` (9 chunks); `data/chunks/build-visual-1.jsonl` (5 synthetic chunks).
- Inventory PNG inspection (viewed directly at 300 dpi, not from OCR): p60 tan/brown/red/blue/yellow; p61 black + green; p62 green + brown; p63 grey/pink/dark-brown/yellow + LEGO service panel; p64 credits. Each thumbnail has an `Nx` count and a printed element ID (examples confirmed: `4x 306201`, `1x 6092950`, `2x 4624223`, `1x 6448535` on p60; `2x 6416838`, `4x 306228`, `1x 6397826` on p61; `2x 6446106`, `7x 6487946`, `8x 6328137`, `1x 6540221`, `2x 6582498` on p62; `6x 4211807`, `4x 6230582`, `14x 6058257` on p63). Some thumbnails carry a circled number (observed `3`, `4`, `6`, `8`, `9`, `15`) — unconfirmed meaning.
- OCR collapse on the inventory pages (measured): `page-60.json` has one text-bearing `image` block whose text begins `"4×3062011x 0oo07x 41139164×41143064×6206148…"` (counts, IDs and garbage concatenated); `page-61.json` similarly one block (`"0000000004×9oOCD 2x 64168384×306228…"`); `page-62.json` three tiny fragments (`"88887x"` etc.); `page-63.json` no image text; `page-64.json` credits only. There are no per-thumbnail bboxes or word spans for the grid.
- Measurements (read-only Python over the local corpus): 109 text records / 63 steps / 193 part occurrences; 10 type IDs + 2 `None`; 43 type+shape; 46 type+colour+shape; 98/193 fully specified; 93/193 no colour; 59/193 no count; 23/193 no shape; 71/109 unresolved-reference records; colour-term counts `tan` 9, `light brown` 8, `dark brown` 6, `light green` 6; compound type counts `slope brick` 15, `tall slope` 8, `double slope` 6, `macaroni tile` 6; explicit-count sum 670 vs 184 stated; visual-1 74 text-bearing image blocks with 0 colour/type words, 39 clean / 4 noisy / 21 no count pages; 4/35 exact and 6/35 total count-multiset matches on single-step pages; bag records 47/47/15 and mentions 96/76/21; fully specified concepts per bag 18/31/4; 3/9 group summaries name a part (all bag-0 `Include` notes), 0/9 name the bag's own contents, 0/3 bags state a count; 7 fully specified concepts recur across bags 1 and 2; 5 explicit bag-0 units (1 green 16×16 plate + 4 brown 3×3×5 quarter cylinders); parser group ranges match the summary except group 4, which over-extends to step 22.
