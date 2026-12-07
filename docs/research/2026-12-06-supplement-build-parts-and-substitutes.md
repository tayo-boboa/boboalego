# Supplemental build parts and substitutes

- **Date:** 2026-12-06
- **Status:** research dossier, coach-only, `needs_review: true`; not approved curriculum, not a rights decision.
- **Worktree:** `boboalego-spec-0017`
- **Related:** T-041 / issue #41, wayfinder map #92, tickets #93–#101
- **Rights:** LEGO Education lesson and building-instruction material is non-commercial home/personal use only. This dossier is local working research. Do **not** commit the PDFs, printed lesson pages, or page images it references. The owner states that this private, non-commercial use is also covered by an affiliation with First Inspire; that owner statement is recorded in the registry's `rights` block and does not permit redistribution.

---

## 0. How to read this dossier

This is an input to the T-041 inventory/eligibility seam, not runtime content. It answers one question:

> When a child's session needs a part, and the part is not in the physical bin, what is it, where else does it appear, and what can safely stand in for it?

### Coverage at a glance

**No — this dossier is not a part-by-part extraction of every building-instruction PDF.** It is a main-first part and substitution research layer, and the coverage is deliberately uneven:

| Layer | What is actually covered | Part identity | Per-build BOM |
|---|---|---|---|
| Main BioGlow build | All 277 inventory elements, quantities, page locators | A for quantity; B for catalogue identity | **Yes** — 177 part numbers / 171 design families / 761 pieces |
| Parent sets 45345 and 45401 | Full set inventories, used to estimate supplement availability | A for quantity; B for identity | **Set-level only** — not what a given model consumes |
| Five P1 supplemental builds | Page-level callouts, page images, mechanism and part-family mapping | C — callout counts, no part labels | **No** — inferred from parent set + montage; `needs_review` |
| All local BI files (52 distinct BI-like files, 1,317 pages) | Page counts, product/unit, mechanism family, main-build overlap | C — by mechanism, not by part | **No** — not extracted step by step |
| Core thirty-build shortlist (5.7) | 30 builds chosen for mechanism and part overlap with the main course | C — selection rationale, not part labels | **No** — core extraction target |
| Requested additions (5.8) | 8 builds added by owner request; total target is 38 | C — filenames mapped to existing BIs | **Yes** — one written companion per build, generated 2026-12-06 |
| 30 detailed part cards | Full card per priority part: identity, role, other uses, comparables, substitutes | B | n/a — part-level, not build-level |
| Literary Randomizer written guide | Text-labelled pieces for all 18 steps | B–C — descriptive names, candidate IDs | **Yes, descriptive** — quantities exact; IDs need mapping |

So the dossier researches **all main-build parts**, the **shared part families**, and the **substitution rules**. It does **not** yet research every part in every PDF. Only one local BI is text-labelled; the rest are image-only callout pages, and exact per-build BOMs would require a step-by-step extraction of roughly 1,300 pages.

The dossier does **not** change T-041 mechanics, T-013 ranking/filtering, `docs/source/`, `data/manifest.json`, or any approved spec. It does not add a model call, a score, a ranking, a progress judgement, or a child-facing assessment. Any child-facing use must still obey the T-041 rules: inventory-only, one question at a time, 2–3 choices, 3–5 turns, ≤20 minutes, age-adjusted, tied to the session and Core Value, child chooses, save/WIP respected, optional ideas labelled `Extra` / `Extra idea`, and no scoring.

Three cautions before using any row:

1. **The supplement builds are models, not full sets.** The quantities in this dossier come from the parent set inventory (SPIKE Essential 45345 or BricQ Motion Essential 45401). A given build uses only a subset. Treat supplement quantities as "available in the parent set", not "consumed by this build".
2. **Element IDs are not design IDs.** All element→design/part identities here are resolved through the Rebrickable bulk catalogue. They are catalogue-derived, not reviewed against the printed inventory images. Every identity is `needs_review`.
3. **A substitute is not automatically allowed.** T-041 uses a hard inventory gate. The engine never silently swaps a part. A coach must confirm the physical part or explicitly approve a substitute.

---

## 1. Scope and priority rule

The comparison is **main-session first**. The main ten-session BioGlow build is the baseline because it is the only build the child actually plays through. Supplemental parts matter only to the extent that they overlap, extend, or repair that baseline.

Priority is assigned in this order:

| Priority | Rule | Why |
|---|---|---|
| **P1** | Part appears in the main 277-element BioGlow inventory **and** in at least one supplemental build. | Direct reuse; the child already handles it, and a missing piece blocks both main and supplemental flows. |
| **P1-mech** | Part is a main-build Technic/electrical part that carries the lift-research mechanism, even at low quantity. | Function-critical; a cosmetic substitute cannot preserve the learning. |
| **P2** | Part is supplement-only but is required for that supplement's core mechanism (hub, motor, sensor, rack, counterweight, wheel, turntable). | Blocks the supplemental flow if absent; no main-build equivalent. |
| **P3** | Part is supplement-only and representational/decorative (eyes, flowers, minifig accessories, printed tiles). | Replaceable by craft material or a different colour/print without changing the mechanism. |

Main-build counts are the sum of `quantity` in `data/media/build/parts/_manifest.json` (277 elements, **761 pieces**). Those elements resolve to **177 Rebrickable part numbers**, or **171 design families** when printed/variant part numbers are merged. The difference is variant suffixes such as `3069b` vs `3069`, `3040b`, `41879a`, `2456` vs `44237`, `3245c`, `3749` vs `6562`, `3678b`, `3941` vs `6143`, `33320` vs `28841`, `30089b` vs `4724`, `3713` vs `42798`, and `3626cpr0752` vs `96004`.

Supplement overlap, counted by Rebrickable part number:

| Parent set | Used by | Parts in set | Shared with main |
|---|---|---|---|
| SPIKE Essential **45345** | High-Tech Playground, Literary Randomizer, Trash Monster Machine, Winning Goal | 118 | **36** |
| BricQ Motion Essential **45401** | Weightlifter | 152 (162 before variant merge) | **34** |

The union is **55 distinct shared part numbers**; 15 appear in both parent sets. (An earlier working count of 38/36 used BrickLink-style design IDs and did not normalise variants. Use the 36/34/55 figures here and mark the difference `needs_review`.)

---

## 2. Sources and method

| Source | What it gave | Confidence |
|---|---|---|
| `data/media/build/parts/_manifest.json` | Main-session element IDs, quantities, page locators, bounding boxes. 277 elements / 761 pieces. | A for inventory; B for identity (catalogue-resolved). |
| `docs/source/First-Inspires/.../LEGO-part-inventory.csv` | Same main inventory as printed, with original/enlarged image paths. | A. |
| `data/media/build/parts/_vocabulary.seed.json` | Categories, colours, capabilities, functional roles, affordance rules, glossary. | A for vocabulary. |
| `data/ontology/part-image-candidates.json` | 277 elements, 122 concepts, 465 occurrences; wording evidence from the build text. Substitutes field is unavailable. | B. |
| `data/ontology/supplement-build-annotations.json` | 196 page-level records for the five supplement builds (page, callout counts, visual role). No part labels. | C for identity; B for page structure. |
| Rebrickable bulk downloads: `elements.csv.gz`, `parts.csv.gz`, `colors.csv.gz`, `part_categories.csv.gz` | Element→part number→name→colour→category resolution. | B (catalogue, not reviewed). |
| `inv-45345-1.csv`, `inv-45401-1.csv` | Parent-set inventories for SPIKE Essential and BricQ Motion Essential. | A for set inventory; C for per-build usage. |
| `ELR-060/062/064/066/068` page montages and part contact sheets | Visual confirmation of the first build pages and callout shapes. | B for shape/colour; C for exact ID. |
| `bioglow-building-instrction-Text-2.pdf` (local, not committed) | Text evidence for the lift-research device: rack gear, 12t/20t/8t gears, axles, pins, motor, hub, colour sensor. | A for text; B for part identity. |
| Brickset part pages | Attempted per-element verification. Rate-limited (HTTP 429); not used. | — |

**Method.** (1) Resolve every main element to a Rebrickable part number and colour. (2) Resolve every supplement element the same way; fall back to the CSV `DesignID`/`ElementName` only when the element is absent from the bulk catalogue. (3) Match by part number. (4) Order by main quantity and mechanical function. (5) Read the build text and page montages for role evidence. (6) Write role, reuse, comparables, and substitutes; flag every unresolved identity.

---

## 3. Identity conventions and confidence

- **Element ID** (e.g. `306201`) is the moulded element in a specific colour. It is what the printed inventory and the manifest use.
- **Part/design number** (e.g. `3001`) is the shape. This is the comparison key.
- **Variant suffix** (e.g. `3069b`, `3040b`, `3678b`) marks a mould revision. Variants are usually interchangeable physically but can differ in clutch or underside geometry. Treat as `needs_review` when a step depends on the underside.
- **BrickLink vs Rebrickable divergence.** Some familiar BrickLink numbers are not the Rebrickable part number: rack 1×4 is `3743` on Rebrickable but commonly called `4296`; Technic beam 1×9 is `40490` on Rebrickable but commonly `64289`; 8-tooth gear is `10928` on Rebrickable but commonly `8169`. Both numbers are listed where relevant.
- **Confidence legend:** **A** = printed inventory or build text; **B** = catalogue-resolved and visually plausible; **C** = inferred from page callouts or set inventory only.

Every row in this dossier is at best **B** and is marked `needs_review`.

---

## 4. Main-session baseline

### 4.1 What the main build is

The BioGlow main build is a custom nature-park scene, not a single retail set. The 277-element inventory is the brick bill of materials. The build text also references a small hub, a small motor, and a colour sensor for the lift-research device and the hub/sensor frame; those electronics are **not** in the 277-element manifest, so the manifest is a brick BOM, not a complete powered BOM. This is a real evidence gap, not a claim that the main build is unpowered.

The lift-research device is a scissor lift. The text describes:

- a white 1×4 **rack gear** running on a rail, moved by a circular gear;
- a black **12-tooth** gear on the motor;
- a tan **20-tooth** gear transferring rotation;
- a dark-gray **8-tooth** gear on a 3L axle in a 1×3 Technic brick with three pin holes;
- a white **3L axle/pin combo** (2L axle side) through the 12t gear;
- green **1L pins with anti-stud** mounting the motor to studs;
- a small motor, small hub, and colour sensor in the powered steps.

This is the strongest main↔supplement bridge in the whole corpus: the same gear/pin/axle vocabulary drives the BricQ Weightlifter and the SPIKE Quirky Creations models.

### 4.2 Main inventory by category

| Category | Pieces |
|---|---:|
| Bricks | 172 |
| Plates | 91 |
| Bricks Curved | 64 |
| Plates Special | 64 |
| Plants & Trees | 63 |
| Plates Round Curved and Dishes | 47 |
| Technic Pins | 44 |
| Tiles Round and Curved | 29 |
| Bricks Round and Cones | 22 |
| Bricks Sloped | 22 |
| Tiles | 21 |
| Bricks Wedged | 19 |
| Bricks Special | 19 |
| Technic Gears | 9 |
| Technic Beams | 9 |
| Technic Bricks | 7 |
| Technic Axles | 7 |
| Minifig Lower Body | 6 |
| Minifig Upper Body | 6 |
| Minifig Heads | 6 |
| Minifig Headwear | 6 |
| Panels | 6 |
| Tiles Special | 4 |
| Bars, Ladders and Fences | 4 |
| Minifig Accessories | 4 |
| Animals / Creatures | 3 |
| Technic Bushes | 2 |
| Plates Wedged | 2 |
| Technic Connectors | 2 |
| Technic Beams Special | 1 |

The build is structure-heavy and organic-form-heavy. Technic is a small but function-critical minority.

### 4.3 Main top designs

| Qty | Part | Name | Main colours |
|---:|---|---|---|
| 50 | 3001 | Brick 2 × 4 | Tan, Green, Dark Orange, Lime, Dark Green, Reddish Brown, Light Bluish Gray |
| 28 | 3010 | Brick 1 × 4 | Tan, Green, Dark Green, Reddish Brown |
| 27 | 3004 | Brick 1 × 2 | Blue, Green, Reddish Brown, Light Bluish Gray, Dark Brown |
| 22 | 3003 | Brick 2 × 2 | Tan, Red, Green, Lime, Reddish Brown, Light Bluish Gray |
| 20 | 61332 | Technic Pin with Friction Ridges, Lengthwise with Stop | Black |
| 19 | 2417 | Plant, Leaves 6 × 5 | Bright Green, Lime |
| 18 | 35480 | Plate Special 1 × 2 Rounded with 2 Open Studs | White, Red, Yellow, Black, Green |
| 16 | 3062 | Brick Round 1 × 1 Open Stud | various |
| 14 | 3004 | Brick 1 × 2 (second colour group) | Dark Brown |
| 13 | 14704 | Plate Special 1 × 2 5.9 mm Centre Side Towball Socket | Light Bluish Gray |
| 13 | 3020 | Plate 2 × 4 | White, Tan, Blue, Black, Green, Reddish Brown |
| 13 | 3023 | Plate 1 × 2 | Red, Blue, Yellow, Bright Green, Dark Pink |
| 12 | 32803 | Brick Curved Inverted 2 × 2 × 2/3 | Tan, Blue, Black, Green |
| 11 | 22890 | Plate Special 1 × 2 with End Towball | Dark Bluish Gray |
| 10 | 3623 | Plate 1 × 3 | Yellow, Bright Green, Lime |
| 10 | 3022 | Plate 2 × 2 | White, Yellow, Black, Bright Light Orange, Reddish Brown |
| 9 | 3069b | Tile 1 × 2 with Groove | White, Red, Black, Green |
| 8 | 65826 | Technic Pin 1/2 with Anti-Stud | Bright Green |
| 8 | 33183 | Plant, Carrot Top | Bright Green |
| 8 | 93273 | Brick Curved 4 × 1 Double, No Studs | White, Red, Dark Pink |
| 8 | 3001 | Brick 2 × 4 (second colour group) | Reddish Brown |
| 8 | 4294 | Brick Curved 1 × 5 × 4 Inverted | Reddish Brown |
| 8 | 14395 | Brick Arch 1 × 5 × 4 Continuous Bow | Reddish Brown |
| 7 | 3010 | Brick 1 × 4 (second colour group) | Tan |
| 7 | 35480 | Plate Special 1 × 2 Rounded (second colour group) | Red |
| 7 | 3001 | Brick 2 × 4 (third colour group) | Tan |

---

## 5. Build-to-set mapping

### 5.1 Why the counts differ (and why the earlier five-row table was too narrow)

There are several different populations in this corpus, and they should not be conflated:

| Level | Lessons | Distinct BI files | What it covers |
|---|---:|---:|---|
| **Full enumeration** (research report, Table B) | 68 | 56 | Every grades 2–5 lesson with a directly downloadable BI PDF, including two product-page-only downloads (`U1L4`, `U1L6`). |
| **Local official BI** | 63 | 51 | Official BI files present locally: 49 distinct files in `building-instructions/` plus the two BricQ books in `data/cache/corpus/`. |
| **Local BI-like** | 64 | 52 | The 51 official files plus one local written guide for Literary Randomizer. |
| **Owner-excluded official PDFs** | 5 lessons | 5 files | `U1L4`, `U1L6`, `U5L4`, `U5L5`, `U5L6` — URLs verified in Table B, deliberately not downloaded. |
| **No fixed BI at all** | 2 lessons | 0 | Your School Creation (open-ended) and Habitats (app-led). |
| **Priority subset** (this dossier) | 5 builds | 4 page-image sets + 1 book range | High-Tech Playground, Literary Randomizer, Trash Monster Machine, Winning Goal, Weightlifter. |

The arithmetic is now: 56 official files − 5 owner-excluded = **51 local official files**; plus the written guide = **52 local BI-like files**. The 70-lesson working set is 63 local official + 5 excluded + 2 no-BI = 70; adding the written guide gives 64 lessons with local BI-like evidence.

Totals that are easy to confuse:

| What you count | Total | Why |
|---|---:|---|
| Every PDF in the local grades 2–5 folder | 116 | 61 teacher-lesson prints + 55 PDFs in `building-instructions/` (2 of those 55 are also teacher prints) |
| Local BI filenames, including duplicates | 56 | 53 in `building-instructions/` + 3 in `data/cache/corpus/` |
| Distinct official BI files local | 51 | 56 official − 5 owner-excluded |
| Distinct BI-like files local | 52 | 51 official + 1 written guide |
| Distinct official BI files, full enumeration | 56 | 68 lessons; several share one BricQ book |

The "more than 50" observation is correct: the full enumeration has 56 distinct official BI files, the local folder holds 116 PDFs, and the local BI-like corpus is now 52 files. The old figure of 50 was correct before the two new P1 files were added.

The five owner-excluded files still missing:

| BI file | Lesson | Pages | Parent set/unit | Local evidence used here |
|---|---|---:|---|---|
| `U5L4.pdf` | Trash Monster Machine | 25 | SPIKE Essential / Quirky Creations | 25 page images in `ELR-064/` |
| `U5L5.pdf` | Winning Goal | 24 | SPIKE Essential / Quirky Creations | 24 page images in `ELR-066/` |
| `U5L6.pdf` | Literary Randomizer | 18 | SPIKE Essential / Quirky Creations | 18-page written guide + 18 page images in `ELR-062/` |
| `U1L4.pdf` | Animal Alarm | 28 | SPIKE Essential / Great Adventures | teacher print only |
| `U1L6.pdf` | Treehouse Camp | 21 | SPIKE Essential / Great Adventures | teacher print only |

Two P1 builds now have local BI evidence that arrived after the first pass:

| Local file | What it is | Pages | Relationship to the official BI |
|---|---|---:|---|
| `Quirky-creation-building-instructions.pdf` | Official U5L3 BI, renamed | 25 | Page-for-page match to the 25 `ELR-060/` page images; this is the High-Tech Playground BI. |
| `Literary-Randomizer-written-building-guide.pdf` | Text-labelled written guide | 18 | Covers the U5L6 Literary Randomizer build step by step; not the official PDF, but every step names its pieces. |

Five other new PDFs are duplicates or teacher prints, not new BI content:

| Local file | What it is | Pages | Duplicate of |
|---|---|---:|---|
| `happy-traveller-building-instruction.pdf` | BI copy | 43 | `U3L6.pdf` |
| `junior-pingball-building-instructions.pdf` | BI copy | 26 | `U4L6.pdf` |
| `spinning-ferrywheel-building-instruction.pdf` | BI copy | 29 | `U2L6.pdf` |
| `Spinning-Ferris-Wheel-lesson.pdf` | Teacher lesson print | 8 | not BI |
| `Junior-Pinball-lesson.pdf` | Teacher lesson print | 9 | not BI |

One more counting trap: `data/cache/corpus/weight-lifter-buidling-instructions.pdf` is byte-identical to `45401_BI_BK2_V143_6324972.pdf` (same MD5, same 104 pages). It is a duplicate copy, not a separate Weightlifter BI.

The five supplemental builds are a small, high-relevance subset of that larger corpus. The rest of this section maps the whole local corpus so the five are not mistaken for the whole set.

### 5.2 The five supplemental builds (priority subset)

| Build | Source id | Parent set | BI evidence | Pages | Core mechanism | Main parts that matter |
|---|---|---|---|---:|---|---|
| High-Tech Playground | ELR-060 | SPIKE Essential 45345 | Official `U5L3` BI saved as `Quirky-creation-building-instructions.pdf` (25 pages); also 25 page images in `data/media/supplement-builds/ELR-060/` | 25 pages | Playground/seesaw driven by hub + motor; Technic frame on a baseplate | 3010, 3004, 3069b, 61332, 65826, 3705/3706/3707, 4519, 32270, 18575, 3743 |
| Literary Randomizer | ELR-062 | SPIKE Essential 45345 | `Literary-Randomizer-written-building-guide.pdf` (18 pages, text-labelled); official `U5L6.pdf` owner-excluded; page images in `ELR-062/` | 18 pages | Hub + motor spinning a randomizer/pointer on a baseplate | 3020, 3023, 3069b, 2431, 61332, 65826, 32270, 18575, 3743 |
| Trash Monster Machine | ELR-064 | SPIKE Essential 45345 | `U5L4.pdf` (25 pages) owner-excluded; page images in `ELR-064/` | 25 page images | Hub + motor + colour sensor; opening monster jaw | 3004, 3010, 3023, 3069b, 61332, 65826, 3705/3706/3707, 4519, 3743 |
| Winning Goal | ELR-066 | SPIKE Essential 45345 | `U5L5.pdf` (24 pages) owner-excluded; page images in `ELR-066/` | 24 page images | Technic goal frame and keeper mechanism | 3010, 3020, 3023, 3069b, 61332, 65826, 3705/3706/3707, 4519, 18575, 32270 |
| Weightlifter | ELR-068 | BricQ Motion Essential 45401 | BricQ book B, pages 68–86 (104-page book) | 19 book pages | Unpowered barbell/rack with counterweights, long beams, pins, axles | 3010, 3020, 3023, 32803, 3623, 3022, 3069b, 93273, 3673, 3749, 3713, 4519, 3705/3706/3707, 3743, 32270, 18575, 27448, 61485, 73843 |

**Per-build usage caveat.** The page annotations record callout counts but not part labels. The mapping above is inferred from the parent set inventory plus the visible montage. Exact per-build BOMs remain `needs_review`.

### 5.3 Full local BI corpus by product and unit (52 BI-like files, 64 lessons)

Page counts are file page counts (covers, credits, and blank pages included), not step counts. The Weightlifter figure is the lesson's stated page range 68–86 inside the 104-page BricQ book B. Duplicate copies and the two misplaced teacher prints are excluded from this table; they are listed in 5.1.

Legend for the two right-hand columns:

- **Main-build overlap:** *High* = shares the main lift's Technic motion vocabulary (`61332`, `65826`, `3673`, `3749`, `4519`, `3705/3706/3707`, `3743`, `32270`, `18575`) and/or the main structural core (`3001`, `3004`, `3010`, `3020`, `3023`, `3069b`, `93273`). *Medium* = shares plates/tiles/bricks and some Technic, but a different mechanism or electronics family. *Low* = different set/electronics; mostly basic bricks, wheels, or representation.
- **T-041 use:** **P1** = one of the five supplemental builds; **P2** = same unit/book as a P1 build; **P3** = same product family, mechanism-relevant; **P4** = lower overlap, representation/substitute value only.

#### SPIKE Essential — Quirky Creations (U5)

| BI file | Pages | Lessons | Main-build overlap | T-041 use |
|---|---:|---|---|---|
| `U5L1.pdf` | 12 | Good Morning Machine | High — same unit, hub/motor, beams/pins/axles | P2 — same unit as the four SPIKE supplement builds |
| `U5L2.pdf` | 31 | Big Little Helper | High — same unit, hub/motor, beams/pins/axles | P2 — same unit as the four SPIKE supplement builds |
| `Quirky-creation-building-instructions.pdf` | 25 | High-Tech Playground | High — same unit, hub/motor, beams/pins/axles | **P1** — official U5L3 BI, renamed |
| `Literary-Randomizer-written-building-guide.pdf` | 18 | Literary Randomizer | High — same unit, hub/motor/light matrix, beams/pins/axles | **P1** — written guide for U5L6 |

Two Quirky Creations P1 builds still have **no local official BI PDF**: Trash Monster Machine (`U5L4`) and Winning Goal (`U5L5`). They are covered locally by page images only. High-Tech Playground now has the official U5L3 BI, and Literary Randomizer has a text-labelled written guide. The official U5L6 PDF remains owner-excluded.

#### SPIKE Essential — Amazing Amusement Park (U2)

| BI file | Pages | Lessons | Main-build overlap | T-041 use |
|---|---:|---|---|---|
| `U2L1.pdf` | 22 | The Fast Lane | High — hub/motor, beams/pins, ramp/structure | P3 — ride mechanism, same part family |
| `U2L2.pdf` | 12 | Classic Carousel | High — hub/motor, turntable/gear, beams/pins | P3 — rotation/turntable mechanism |
| `U2L3.pdf` | 24 | The Perfect Swing | High — hub/motor, pendulum/axle, beams/pins | P3 — pivot/axle mechanism |
| `U2L4.pdf` | 35 | Snack Stand | Medium — hub/motor, structure, plates/tiles | P3 — structure and motor mount |
| `U2L5.pdf` | 22 | Twirling Teacups | High — hub/motor, turntable/gear, beams/pins | P3 — rotation/turntable mechanism |
| `U2L6.pdf` | 29 | The Spinning Ferris Wheel | High — hub/motor, large wheel/axle, beams/pins | P3 — wheel/axle and gear mechanism |

#### SPIKE Essential — Crazy Carnival Games (U4)

| BI file | Pages | Lessons | Main-build overlap | T-041 use |
|---|---:|---|---|---|
| `U4L1.pdf` | 20 | Mini Mini-Golf | Medium — hub/motor/sensor, ramps, plates/tiles | P3 — sensor/trigger and ramp |
| `U4L2.pdf` | 29 | Bowling Fun | Medium — hub/motor/sensor, structure, ramps | P3 — sensor/trigger and structure |
| `U4L3.pdf` | 24 | High Stick Hockey | High — hub/motor, beams/pins, axle/pivot | P3 — axle/pivot mechanism |
| `U4L4.pdf` | 24 | A-Maze-Ing | Medium — hub/motor/sensor, structure, plates | P3 — sensor/trigger and structure |
| `U4L5.pdf` | 20 | Avoid the Edge | Medium — hub/motor/sensor, wheels/axles | P3 — sensor/trigger and wheels |
| `U4L6.pdf` | 26 | Junior Pinball | High — hub/motor, beams/pins, ramps/levers | P3 — lever/ramp mechanism |

#### SPIKE Essential — Great Adventures (U1)

| BI file | Pages | Lessons | Main-build overlap | T-041 use |
|---|---:|---|---|---|
| `U1L1.pdf` | 22 | Boat Trip | Medium — hub/motor, beams/pins, structure | P4 — vehicle/structure; lower mechanism overlap |
| `U1L2.pdf` | 26 | Arctic Ride | Medium — hub/motor, wheels/axles, beams/pins | P4 — vehicle/wheel mechanism |
| `U1L3.pdf` | 17 | Cave Car | Medium — hub/motor, wheels/axles, beams/pins | P4 — vehicle/wheel mechanism |
| `U1L5.pdf` | 23 | Underwater Quest | Medium — hub/motor, beams/pins, structure | P4 — vehicle/structure |

`U1L4` (Animal Alarm) and `U1L6` (Treehouse Camp) exist in the full enumeration as product-page downloads but were not downloaded locally; the local Markdown uses the FLL Explore duplicate pages. See 5.4.

#### SPIKE Essential — Happy Traveler (U3)

| BI file | Pages | Lessons | Main-build overlap | T-041 use |
|---|---:|---|---|---|
| `U3L1.pdf` | 25 | River Ferry | Medium — hub/motor, beams/pins, structure | P3 — vehicle/structure |
| `U3L2.pdf` | 29 | Taxi! Taxi! | Medium — hub/motor, wheels/axles, beams/pins | P3 — vehicle/wheel mechanism |
| `U3L3.pdf` | 29 | Hovering Helicopter | High — hub/motor, rotor/axle, beams/pins | P3 — rotor/axle mechanism |
| `U3L4.pdf` | 31 | Swamp Boat | Medium — hub/motor, beams/pins, structure | P3 — vehicle/structure |
| `U3L5.pdf` | 29 | Cable Car | High — hub/motor, pulley/string, beams/pins | P3 — pulley/string mechanism |
| `U3L6.pdf` | 43 | Big Bus | Medium — hub/motor, wheels/axles, structure | P3 — vehicle/wheel mechanism |

#### BricQ Motion Essential — Train to Win (book A)

| BI file | Pages | Lessons | Main-build overlap | T-041 use |
|---|---:|---|---|---|
| `45401_BI_BK1_V143_6324969.pdf` | 72 | Dog Obstacle Course; Get Up and Dance; Hockey Practice; Push Car Derby; Tightrope Walker; Sail Car; Relay Race | High — unpowered beams/pins/axles/gears; same Technic vocabulary, simpler than book B | P3 — K-2 mechanism progression; good for substitute practice |

#### BricQ Motion Essential — Winning with Science (book B)

| BI file | Pages | Lessons | Main-build overlap | T-041 use |
|---|---:|---|---|---|
| `45401_BI_BK2_V143_6324972.pdf` | 104 | Track and Field; Race Car; Free Throw; Bobsled; **Weightlifter**; Gravity Car Derby; Cheering Crowd | High — same book as Weightlifter; rack, gears, turntable, counterweight, long beams | P1 for Weightlifter pages 68–86; P2 for the other six lessons in the same book |

#### Simple Machines Set

| BI file | Pages | Lessons | Main-build overlap | T-041 use |
|---|---:|---|---|---|
| `gears-principle-bi.pdf` | 31 | Simple Machines – Principle Models: Gears | High — gear train vocabulary, no electronics | P3 — mechanism vocabulary; closest unpowered analogue to the lift gear train |
| `levers-principle-bi.pdf` | 13 | Simple Machines – Principle Models: Levers | Medium — lever/pivot vocabulary | P3 — lever/pivot |
| `pulleys-principle-bi.pdf` | 31 | Simple Machines – Principle Models: Pulleys | High — pulley/string vocabulary | P3 — pulley/string |
| `wheel-and-axles-principle-bi.pdf` | 19 | Simple Machines – Principle Models: Wheels and Axles | High — axle/wheel vocabulary | P3 — axle/wheel |
| `catapult-building-instructions.pdf` | 18 | Catapult | Medium — lever/pivot, structure | P3 — lever/pivot |
| `crazy-floors-building-instructions.pdf` | 24 | Crazy Floors | Medium — structure, plates/tiles | P3 — structure |
| `go-cart-building-instructions.pdf` | 20 | Go-Cart | Medium — wheels/axles, structure | P3 — wheel/axle |
| `merry-go-round-building-instructions.pdf` | 20 | Merry-Go-Round | High — turntable/gear, structure | P3 — rotation/turntable |

#### Early Simple Machines Set

| BI file | Pages | Lessons | Main-build overlap | T-041 use |
|---|---:|---|---|---|
| `pinwheel-building-instructions.pdf` | 2 | Pinwheel | Low — basic bricks, axle | P4 — representation/substitute |
| `spinning-tops-building-instructions.pdf` | 2 | Spinning Tops | Low — basic bricks, axle | P4 — representation/substitute |
| `seesaw-building-instructions.pdf` | 2 | Seesaw | Low — basic bricks, pivot | P4 — representation/substitute |
| `raft-building-instructions.pdf` | 2 | Raft | Low — basic bricks | P4 — representation/substitute |
| `car-launcher-building-instructions.pdf` | 2 | Car Launcher | Low — basic bricks, wheels | P4 — representation/substitute |
| `measuring-car-building-instructions.pdf` | 2 | Measuring Car | Low — basic bricks, wheels | P4 — representation/substitute |
| `ice-hockey-building-instructions.pdf` | 2 | Ice Hockey Player | Low — basic bricks, pivot | P4 — representation/substitute |
| `sams-new-dog-building-instructions.pdf` | 2 | Sam's New Dog | Low — basic bricks, animal form | P4 — representation/substitute |

#### WeDo 2.0 Core Set

| BI file | Pages | Lessons | Main-build overlap | T-041 use |
|---|---:|---|---|---|
| `grabber.pdf` | 83 | Grabbing Objects | Medium — motor/hub, beams/pins, gripper | P4 — different electronics; gripper mechanism only |
| `joystick.pdf` | 21 | Send Messages | Medium — motor/hub/sensor, beams/pins | P4 — different electronics |
| `lunar-bi.pdf` | 74 | Moonbase | Medium — motor/hub, beams/pins, structure | P4 — different electronics |
| `volcano-alarm.pdf` | 70 | Volcano Alert | Medium — motor/hub/sensor, structure | P4 — different electronics |
| `cooling-fan-instructions.pdf` | 10 | Cooling Fan | Medium — motor, axle, blades | P4 — different electronics |
| `detecting-motion-instructions.pdf` | 19 | Spy Robot | Medium — motor/hub/sensor, wheels | P4 — different electronics |
| `flashing-snail-instructions.pdf` | 7 | Glowing Snail | Low — motor/light, basic bricks | P4 — different electronics |
| `moving-satellite-instructions.pdf` | 18 | Moving Satellite | Medium — motor, axle, structure | P4 — different electronics |

### 5.4 The six lessons with no local BI PDF

These are the lessons in the 70-lesson working set that do **not** have a downloaded official BI PDF. Four are owner-excluded PDFs that exist in the full enumeration; two have no fixed BI at all. None is a download failure.

| Lesson | Product / unit | Why no local BI PDF | What evidence exists | T-041 use |
|---|---|---|---|---|
| Animal Alarm | SPIKE Essential / Great Adventures (local page: FLL Explore) | Owner-excluded `U1L4.pdf` (28 pages, product-page download) | Markdown + local teacher PDF `animal-alarm-lesson-session3.pdf` | P4 — teacher-only; no local BI pages |
| Treehouse Camp | SPIKE Essential / Great Adventures (local page: FLL Explore) | Owner-excluded `U1L6.pdf` (21 pages, product-page download) | Markdown + local teacher PDF `treehouse-camphouse-lesson-session4.pdf` | P4 — teacher-only; no local BI pages |
| Trash Monster Machine | SPIKE Essential / Quirky Creations | Owner-excluded `U5L4.pdf` (25 pages) | 25 page images in `ELR-064/` | **P1** — supplemental build; use page images |
| Winning Goal | SPIKE Essential / Quirky Creations | Owner-excluded `U5L5.pdf` (24 pages) | 24 page images in `ELR-066/` | **P1** — supplemental build; use page images |
| Your School Creation | SPIKE Essential / Quirky Creations | Open-ended design task; no fixed BI in Table B | Markdown + local teacher PDF `Your-School-Creation-lesson.pdf` | P4 — teacher-only; no fixed model |
| Habitats | SPIKE Essential / Science in Nature and Our Daily Life | No downloadable BI PDF in Table B; the model is app-led | Markdown + local teacher PDF `Habitats _ LEGO-education-lesson.pdf` | P4 — teacher-only; no BI pages |

### 5.5 How to use this map for T-041

The map is not a curriculum sequence. It is an evidence ladder for the inventory/eligibility gate:

1. **Main build first.** The 277-element BioGlow inventory is the only baseline the child actually plays. Every substitute decision starts there.
2. **Five supplemental builds next.** They are the closest models: same part families, same lift/gear/pin vocabulary, and (for four of them) the same SPIKE Essential hub/motor/sensor.
3. **Same-unit siblings.** `U5L1` / `U5L2` share the Quirky Creations unit and the same electronics; BricQ book B siblings share the Weightlifter's book and parts. These are the safest places to borrow a missing part or an alternate mechanism.
4. **Same-product mechanism units.** Amazing Amusement Park, Crazy Carnival Games, Happy Traveler, Train to Win, and Simple Machines give the gear/lever/pulley/wheel vocabulary without adding new electronics.
5. **Lower-overlap units.** Great Adventures, Early Simple Machines, and WeDo 2.0 are useful for representation, wheels, and basic structure, but they introduce different sets/electronics and should not drive the inventory gate.
6. **No-local-BI lessons need care.** High-Tech Playground now has the official BI, and Literary Randomizer has a text-labelled written guide, so both can supply a page-by-page build map. Trash Monster Machine and Winning Goal have page images only. Animal Alarm and Treehouse Camp have owner-excluded PDFs but no local BI pages, so they are teacher-only here. Your School Creation and Habitats have no fixed BI and cannot supply a part-by-part map at all.
7. **Never infer a part from a PDF page alone.** The page images and PDFs are visual evidence. Part identity still needs the catalogue resolution and coach confirmation described in sections 3 and 11.

### 5.6 Worked example — Literary Randomizer written-guide BOM

This is the only local BI with text-labelled pieces. It shows what a per-build BOM looks like, and why the other image-only PDFs need a different method.

| Qty | Piece as named in the guide | Candidate part number | Confidence |
|---:|---|---|---|
| 1 | Yellow-and-white programmable hub | 67351 (or 100885) | B |
| 4 | Green connector pin | 61332 | B |
| 1 | White 16 × 16 stud plate | 91405 | A |
| 2 | Long green tile (1 × 8) | 4162 | A |
| 2 | Red curved slope | 93273 or 11477 | C |
| 2 | Orange 1 × 2 tile | 3069b | A |
| 2 | White 8 × 16 stud plate | 92438 | A |
| 2 | Magenta 2 × 4 brick | 3001 | A |
| 4 | Magenta slope | 3040b | C |
| 2 | Blue 1 × 4 tile | 2431 | A |
| 2 | White mounting plate with peg | 49153 | A |
| 4 | Magenta 1 × 4 Technic brick | 3701 | A |
| 3 | Red 1 × 1 brick with side hole | 6541 | C |
| 1 | Pink star wand | not resolved | C |
| 1 | White pole | not resolved | C |
| 1 | Red clip-on flag | not resolved | C |
| 1 | Yellow-orange splat | not resolved | C |
| 1 | Magnifying glass | 38648 | A |
| 1 | Wired 3 × 3 light matrix | 47592 | A |
| 1 | Grey wheelchair body | 65353 | A |
| 2 | Large wheelchair wheel | 92402 / 92409 | B |
| 1 | Small double-wheel axle assembly | 56898 | B |
| 1 each | Red torso, blue legs, yellow head, grey hair | minifig parts, print-dependent | C |

**Total:** 45 pieces across 18 steps, including the hub, light matrix, wheelchair, and minifigure. Quantities are exact from the guide text; part numbers are candidate matches from the 45345 inventory and are `needs_review`. The decorative accessories (wand, pole, flag, splat) are not resolved from the text alone.

**Why this matters for the user's question.** This BOM took a text-labelled guide to produce. The other 51 local BI files are image-only callout pages; extracting their BOMs means reading every step image, identifying each callout, and matching it to the catalogue. That is a different, much larger job than the part-family research in sections 6–9.

### 5.7 Core thirty-build shortlist for main-course comparison

This is the answer to "choose 30 that are comparable and complement our main course." The selection rule is:

1. Include all five P1 builds.
2. Include the same-unit and same-book siblings that reuse the P1 parts.
3. Include the mechanism units that exercise the main lift vocabulary: `61332`, `65826`, `4519`, `3705`/`3706`/`3707`, `3743`, `32270`, `18575`, `10928`, `3700`/`3701`, `3713`.
4. Include the structural core: `3001`, `3004`, `3010`, `3020`, `3023`, `3069b`, `93273`.
5. Exclude duplicates, teacher prints, reference-only pages, and low-overlap K-2/WeDo builds.

#### P1 — the five supplemental builds (5)

| # | Build | BI evidence | Unit | Mechanism | Main part families exercised |
|---:|---|---|---|---|---|
| 1 | High-Tech Playground | `Quirky-creation-building-instructions.pdf`, 25 pp | Quirky Creations | Hub/motor frame on a Technic base | 61332, 65826, 3705/6/7, 4519, 32270, 18575, 3743 |
| 2 | Literary Randomizer | `Literary-Randomizer-written-building-guide.pdf`, 18 pp | Quirky Creations | Hub/motor/light-matrix display | 61332, 65826, 32270, 18575, 3743, 47592, 65353 |
| 3 | Trash Monster Machine | Page images, 25 pp | Quirky Creations | Hub/motor/colour sensor; opening jaw | 61332, 65826, 3705/6/7, 4519, 3743, 37308 |
| 4 | Winning Goal | Page images, 24 pp | Quirky Creations | Technic goal frame and keeper | 61332, 65826, 3705/6/7, 4519, 18575, 32270 |
| 5 | Weightlifter | BricQ book B, pp. 68–86 | Winning with Science | Unpowered rack, barbell, counterweight | 3743, 32270, 18575, 10928, 4519, 3700/1, 3713, 73843 |

#### P2 — same unit or same book (6)

| # | Build | BI evidence | Unit | Mechanism | Main part families exercised |
|---:|---|---|---|---|---|
| 6 | Good Morning Machine | `U5L1.pdf`, 12 pp | Quirky Creations | Simple motorized mechanism | 61332, 65826, 32270, 18575 |
| 7 | Big Little Helper | `U5L2.pdf`, 31 pp | Quirky Creations | Larger hub/motor build | 61332, 65826, 3705/6/7, 4519 |
| 8 | Race Car | BricQ book B, pp. 4–18 | Winning with Science | Wheels, axles, gears | 32270, 18575, 4519, 3713 |
| 9 | Free Throw | BricQ book B, pp. 20–38 | Winning with Science | Lever, pivot, axle | 4519, 3705/6/7, 3713 |
| 10 | Bobsled | BricQ book B, pp. 40–66 | Winning with Science | Structure, axle, ramp | 3705/6/7, 4519, 3700/1 |
| 11 | Gravity Car Derby | BricQ book B, pp. 88–102 | Winning with Science | Wheels, axles, ramp | 4519, 3713, 3705/6/7 |

#### P3 — mechanism units (19)

| # | Build | BI evidence | Unit | Mechanism | Main part families exercised |
|---:|---|---|---|---|---|
| 12 | The Fast Lane | `U2L1.pdf`, 22 pp | Amazing Amusement Park | Ramp and structure | 3705/6/7, 4519, 3700/1 |
| 13 | Classic Carousel | `U2L2.pdf`, 12 pp | Amazing Amusement Park | Turntable and gear | 32270, 18575, 3713 |
| 14 | The Perfect Swing | `U2L3.pdf`, 24 pp | Amazing Amusement Park | Pendulum, pivot, axle | 4519, 3705/6/7, 3713 |
| 15 | Twirling Teacups | `U2L5.pdf`, 22 pp | Amazing Amusement Park | Turntable and gear | 32270, 18575, 3713 |
| 16 | The Spinning Ferris Wheel | `U2L6.pdf`, 29 pp | Amazing Amusement Park | Large wheel, axle, gear | 32270, 18575, 4519, 3713 |
| 17 | Mini Mini-Golf | `U4L1.pdf`, 20 pp | Crazy Carnival Games | Ramp and sensor trigger | 3705/6/7, 4519, 37308 |
| 18 | Bowling Fun | `U4L2.pdf`, 29 pp | Crazy Carnival Games | Ramp, sensor, structure | 3705/6/7, 4519, 37308 |
| 19 | High Stick Hockey | `U4L3.pdf`, 24 pp | Crazy Carnival Games | Axle and pivot | 4519, 3713, 3705/6/7 |
| 20 | A-Maze-Ing | `U4L4.pdf`, 24 pp | Crazy Carnival Games | Structure and sensor | 3700/1, 37308 |
| 21 | Avoid the Edge | `U4L5.pdf`, 20 pp | Crazy Carnival Games | Wheels, axles, sensor | 4519, 3713, 37308 |
| 22 | Junior Pinball | `U4L6.pdf`, 26 pp | Crazy Carnival Games | Lever and ramp | 4519, 3713, 3705/6/7 |
| 23 | Hovering Helicopter | `U3L3.pdf`, 29 pp | Happy Traveler | Rotor, axle, gear | 32270, 18575, 4519 |
| 24 | Cable Car | `U3L5.pdf`, 29 pp | Happy Traveler | Pulley and string | 4519, 3713 |
| 25 | Big Bus | `U3L6.pdf`, 43 pp | Happy Traveler | Long structure, wheels, axles | 3705/6/7, 4519, 3713 |
| 26 | Gears | `gears-principle-bi.pdf`, 31 pp | Simple Machines | Pure gear train | 32270, 18575, 10928, 3713 |
| 27 | Levers | `levers-principle-bi.pdf`, 13 pp | Simple Machines | Lever and pivot | 4519, 3713 |
| 28 | Pulleys | `pulleys-principle-bi.pdf`, 31 pp | Simple Machines | Pulley and string | 4519, 3713 |
| 29 | Wheels and Axles | `wheel-and-axles-principle-bi.pdf`, 19 pp | Simple Machines | Axle and wheel | 4519, 3713 |
| 30 | Merry-Go-Round | `merry-go-round-building-instructions.pdf`, 20 pp | Simple Machines | Turntable and gear | 32270, 18575, 3713 |

#### What is left out, and why

| Excluded group | Why it is not in the 30 |
|---|---|
| Duplicate BI copies and teacher prints | Not distinct builds: `happy-traveller...`, `junior-pingball...`, `spinning-ferrywheel...`, `Spinning-Ferris-Wheel-lesson.pdf`, `Junior-Pinball-lesson.pdf`, duplicate BricQ book B. |
| BricQ book A (7 lessons) | K-2 versions of the same unpowered vocabulary; book B is the closer grade 3–5 match. |
| Track and Field, Cheering Crowd | Book B gives only reference pages 2–3, not a full build. |
| River Ferry, Taxi! Taxi!, Swamp Boat | Vehicle/structure builds; Big Bus covers the same vocabulary with more pages. |
| Great Adventures (U1) | Vehicle/structure models with lower mechanism overlap; two are owner-excluded anyway. |
| Early Simple Machines (8) | Basic bricks and simple pivots; low overlap with the Technic lift. |
| WeDo 2.0 (8) | Different electronics family; useful for comparison but not part reuse. |
| Catapult, Crazy Floors, Go-Cart | Applied Simple Machines builds; the four principle models plus Merry-Go-Round cover the mechanisms more directly. |
| Snack Stand | Structure and motor mount; the next alternate if a sixth Amazing Amusement Park build is wanted. |

**Next five alternates:** Snack Stand, Catapult, River Ferry, Taxi! Taxi!, and Early Simple Machines Seesaw.

**How to use the list.** These 30 are the core extraction target. They cover every mechanism family in the main build and every P1 part family. Section 5.8 adds eight owner-requested builds for a total of **38**. The remaining 14 local BI-like files are lower priority and can wait until the 38 have per-build BOMs.

### 5.8 Requested additions — eight builds (total 38)

The owner asked to include these ten builds if they were not already in the shortlist. Two are already in the core 30; the other eight are now part of the target, bringing it to **38 builds**. The Literary Randomizer already had a written guide; on 2026-12-06 written companions were generated for the other eight and recorded in the file-level registry.

| Requested name | Actual local file | Pages | Unit | Status |
|---|---|---:|---|---|
| Literary-Randomizer-building-guide | `Literary-Randomizer-written-building-guide.pdf` + `.md` | 18 | Quirky Creations | **Already in 30** (#2) |
| gears-principle-building-guide | `gears-principle-bi.pdf` | 31 | Simple Machines | **Already in 30** (#26) |
| car-launcher-building-guide | `car-launcher-building-instructions.pdf` | 2 | Early Simple Machines | In the 38; guide generated |
| catapult-building-guide | `catapult-building-instructions.pdf` | 18 | Simple Machines | In the 38; guide generated |
| cooling-fan-building-guide | `cooling-fan-instructions.pdf` | 10 | WeDo 2.0 | In the 38; guide generated |
| crazy-floors-building-guide | `crazy-floors-building-instructions.pdf` | 24 | Simple Machines | In the 38; guide generated |
| detecting-motion-building-guide | `detecting-motion-instructions.pdf` | 19 | WeDo 2.0 | In the 38; guide generated |
| flashing-snail-building-guide | `flashing-snail-instructions.pdf` | 7 | WeDo 2.0 | In the 38; guide generated |
| go-cart-building-guide | `go-cart-building-instructions.pdf` | 20 | Simple Machines | In the 38; guide generated |
| grabber-building-guide | `grabber.pdf` | 83 | WeDo 2.0 | In the 38; guide generated |

**Target:** 30 core builds + 8 additions = **38 builds**. The remaining 14 local BI-like files are outside this target for now.

**Companions:** all eight additions now have a `*-building-guide.md` companion in `building-instructions/`. The file-level registry `building-instruction-registry.json` / `.csv` beside the lesson manifests lists all 67 local files, including the 10 written-guide files (the 8 new Markdown companions plus the Literary guide in `.md` and `.pdf`). Each companion is inferred from the original page images; the original BI remains authoritative for exact stud positions and element numbers. The guides are local, non-commercial home/personal-use material and are not part of the governed 57-source extended-learning register.

**Set map used for BOM extraction.** The five-build pilot corrected the set numbers used for part matching:

| Build family | Set | Typical builds |
|---|---|---|
| Early Simple Machines (DUPLO) | **9656-1** | Car Launcher |
| Simple Machines | **9689-1** | Catapult, Crazy Floors, Go-Cart, Gears, Levers, Pulleys, Wheels and Axles, Merry-Go-Round |
| WeDo 2.0 | **45300-1** | Cooling Fan, Detecting Motion, Flashing Snail, Grabber |
| SPIKE Essential | **45345-1** | U2–U5 builds, Literary Randomizer, High-Tech Playground, Trash Monster Machine, Winning Goal |
| BricQ Motion Essential | **45401-1** | Weightlifter and the BricQ book A/B builds |

The pilot report is [`docs/research/2026-12-07-parts-extraction-pilot.md`](2026-12-07-parts-extraction-pilot.md), with row-level data in [`2026-12-07-parts-extraction-pilot.csv`](2026-12-07-parts-extraction-pilot.csv). It covers 88 candidate rows across five builds: 48 `exact`, 30 `probable`, 4 `uncertain`, 5 `unresolved`, and 1 `n/a`. The key corrections are: Simple Machines is **9689**, the Cooling Fan blades are **3738 2 × 8 Technic plates**, and several Literary Randomizer candidates were wrong (`3001`→`3701`, `6541`→`87087`, `65353`→`24312`, `56898`→`2496`/`65834pat0002`).

**Batch 2 — remaining P1/P2 builds.** The next eight builds are in [`2026-12-07-parts-extraction-batch2.md`](2026-12-07-parts-extraction-batch2.md) and [`2026-12-07-parts-extraction-batch2.csv`](2026-12-07-parts-extraction-batch2.csv): High-Tech Playground, Trash Monster Machine, Winning Goal, Gears, Levers, Pulleys, Wheels and Axles, and Merry-Go-Round. It adds **111 build-level candidate rows**. A further set correction: **45345 SPIKE Essential has no gears and no gear racks** — the gear/rack families `32270`, `18575`, `3743`, `3648b`, `3650c`, `3649` and `3647` belong to 45401/9689, not to the Quirky Creations set. This batch is build-level: the opening pages and model overviews were checked, but every remaining page still needs a page-by-page pass.

**Batch 3 — all remaining builds.** The remaining 25 builds are in [`2026-12-07-parts-extraction-batch3.md`](2026-12-07-parts-extraction-batch3.md) and [`2026-12-07-parts-extraction-batch3.csv`](2026-12-07-parts-extraction-batch3.csv): 6 P2 builds, 14 P3 builds, and 5 requested additions (Crazy Floors, Go-Cart, Detecting Motion, Flashing Snail, Grabber). It adds **455 build-level part-family rows**. This is deliberately coarser than the pilot: each row says the set contains the design/colour, not that the model uses that quantity. Fourteen rows are flagged `unresolved` because the Rebrickable design ID differs from the family-list ID; the report lists the likely substitutes. With batch 3, all **38 builds** now have a candidate row set: 13 page-checked in the pilot/batch 2 and 25 at part-family level here.

**Page-level pass — first three builds.** The page-level pass has started with the highest-overlap builds: [Good Morning Machine](2026-12-07-parts-extraction-pagelevel.md) (45345, 12 pp), [Race Car](2026-12-07-parts-extraction-pagelevel.md) (45401, book B pp. 4–18) and [Free Throw](2026-12-07-parts-extraction-pagelevel.md) (45401, book B pp. 20–38). The report is [`2026-12-07-parts-extraction-pagelevel.md`](2026-12-07-parts-extraction-pagelevel.md) with row data in [`2026-12-07-parts-extraction-pagelevel.csv`](2026-12-07-parts-extraction-pagelevel.csv): **57 page-level rows**. Ten new part images were added by this pass.

**Page-level pass 2 — Big Little Helper and Gears.** [Big Little Helper](2026-12-07-parts-extraction-pagelevel-2.md) (45345, 31 pp) is page-level; [Gears](2026-12-07-parts-extraction-pagelevel-2.md) (9689, 31 pp) is model-level because the booklet contains five near-identical models A1–A5. The report is [`2026-12-07-parts-extraction-pagelevel-2.md`](2026-12-07-parts-extraction-pagelevel-2.md) with row data in [`2026-12-07-parts-extraction-pagelevel-2.csv`](2026-12-07-parts-extraction-pagelevel-2.csv): **51 candidate rows**. Seven new part images were added by this pass.

**Page-level pass 3 — Bobsled and Gravity Car Derby.** The two remaining BricQ P2 builds are in [`2026-12-07-parts-extraction-pagelevel-3.md`](2026-12-07-parts-extraction-pagelevel-3.md) and [`2026-12-07-parts-extraction-pagelevel-3.csv`](2026-12-07-parts-extraction-pagelevel-3.csv): Bobsled (book B pp. 40–66) and Gravity Car Derby (book B pp. 88–102). **39 page-level rows.** Five new part images were added by this pass.

**Page-level pass 4 — The Fast Lane, Classic Carousel, The Perfect Swing.** Three 45345 P3 builds are in [`2026-12-07-parts-extraction-pagelevel-4.md`](2026-12-07-parts-extraction-pagelevel-4.md) and [`2026-12-07-parts-extraction-pagelevel-4.csv`](2026-12-07-parts-extraction-pagelevel-4.csv): The Fast Lane (U2L1, 22 pp), Classic Carousel (U2L2, 12 pp) and The Perfect Swing (U2L3, 24 pp). **54 page-level rows.** Three new part images were added by this pass. The pass also exposed a real inventory gap: the white pole and red flag are not in the Rebrickable 45345 inventory, and The Perfect Swing uses `91176`, `6636` and `3035`, which are in 45401 but not in the 45345 inventory.

**Page-level pass 5 — Twirling Teacups and The Spinning Ferris Wheel.** Two more 45345 P3 builds are in [`2026-12-07-parts-extraction-pagelevel-5.md`](2026-12-07-parts-extraction-pagelevel-5.md) and [`2026-12-07-parts-extraction-pagelevel-5.csv`](2026-12-07-parts-extraction-pagelevel-5.csv): Twirling Teacups (U2L5, 22 pp) and The Spinning Ferris Wheel (U2L6, 29 pp). **52 page-level rows.** No new part images were needed; the designs were already cached. The same 45345 inventory gaps recur: white pole, orange round plate, white bricks, and `91176` supports.

**Page-level pass 6 — Mini Mini-Golf, Bowling Fun, High Stick Hockey.** Three Crazy Carnival Games builds are in [`2026-12-07-parts-extraction-pagelevel-6.md`](2026-12-07-parts-extraction-pagelevel-6.md) and [`2026-12-07-parts-extraction-pagelevel-6.csv`](2026-12-07-parts-extraction-pagelevel-6.csv): Mini Mini-Golf (U4L1, 20 pp), Bowling Fun (U4L2, 29 pp) and High Stick Hockey (U4L3, 24 pp). **61 page-level rows.** Two new part images were added. Bowling Fun's pin/ball assembly on pages 28–29 still needs a closer crop.

**Page-level pass 7 — A-Maze-Ing, Avoid the Edge, Junior Pinball.** Three more Crazy Carnival Games builds are in [`2026-12-07-parts-extraction-pagelevel-7.md`](2026-12-07-parts-extraction-pagelevel-7.md) and [`2026-12-07-parts-extraction-pagelevel-7.csv`](2026-12-07-parts-extraction-pagelevel-7.csv): A-Maze-Ing (U4L4, 24 pp), Avoid the Edge (U4L5, 20 pp) and Junior Pinball (U4L6, 26 pp). **63 page-level rows.** No new part images were needed. Avoid the Edge pages 13–20 and Junior Pinball page 22 still need closer crops.

**Page-level pass 8 — Hovering Helicopter and Cable Car.** Two Happy Traveler builds are in [`2026-12-07-parts-extraction-pagelevel-8.md`](2026-12-07-parts-extraction-pagelevel-8.md) and [`2026-12-07-parts-extraction-pagelevel-8.csv`](2026-12-07-parts-extraction-pagelevel-8.csv): Hovering Helicopter (U3L3, 29 pp) and Cable Car (U3L5, 29 pp). **46 page-level rows.** No new part images were needed. The `91176` support and orange round plate gaps recur.

**Page-level pass 9 — Big Bus.** The largest 45345 build is in [`2026-12-07-parts-extraction-pagelevel-9.md`](2026-12-07-parts-extraction-pagelevel-9.md) and [`2026-12-07-parts-extraction-pagelevel-9.csv`](2026-12-07-parts-extraction-pagelevel-9.csv): Big Bus (U3L6, 43 pp), **35 page-level rows**. No new part images were needed. White round plates remain unresolved.

**Page-level pass 10 — the five requested additions.** The last family-level builds are now page/assembly-level: Crazy Floors (9689, D6/D7), Go-Cart (9689, B5/B6), Detecting Motion (45300, 19 pp), Flashing Snail (45300, 7 pp) and Grabber (45300, 83 pp). The report is [`2026-12-07-parts-extraction-additions-pagelevel.md`](2026-12-07-parts-extraction-additions-pagelevel.md) with row data in [`2026-12-07-parts-extraction-additions-pagelevel.csv`](2026-12-07-parts-extraction-additions-pagelevel.csv): **73 candidate rows**. Ten new part images were added. The Grabber rows are at assembly level because the book contains three models across 83 pages.

**Part images.** Candidate part images for all batches are saved locally under `data/media/supplement-parts/<set>/<element_id>.jpg` (**195 unique images** across 9656, 9689, 45300, 45345 and 45401). The index is [`_image_index.csv`](../../../boboalego/data/media/supplement-parts/_image_index.csv) and the per-build manifest is `_manifest.csv`. These are catalogue images for research; do not commit them.

---

## 6. Priority matrix (main-first)

### 6.1 Main↔supplement part families, ordered by main quantity

`45345` and `45401` columns show the parent-set quantity. A blank cell means the part is not in that set. Rows 1 and 4 (3001, 3003) are main-only anchors: they are not in either parent set, but they are the highest-quantity main bricks and therefore the first substitute anchors.

| Order | Part | Name | Main qty | 45345 | 45401 | Priority |
|---:|---|---|---:|---:|---:|---|
| 1 | 3001 | Brick 2 × 4 | 50 | — | — | P1 (main-only baseline; substitute anchor) |
| 2 | 3010 | Brick 1 × 4 | 28 | 5 | 2 | P1 |
| 3 | 3004 | Brick 1 × 2 | 27 | 6 | — | P1 |
| 4 | 3003 | Brick 2 × 2 | 22 | — | — | P1 (main-only baseline) |
| 5 | 61332 | Technic Pin with Friction Ridges, with Stop | 20 | 28 | — | P1-mech |
| 6 | 14704 | Plate Special 1 × 2 Centre Side Towball Socket | 13 | 5 | — | P1 |
| 7 | 3020 | Plate 2 × 4 | 13 | — | 2 | P1 |
| 8 | 3023 | Plate 1 × 2 | 13 | — | 6 | P1 |
| 9 | 32803 | Brick Curved Inverted 2 × 2 × 2/3 | 12 | — | 4 | P1 |
| 10 | 3623 | Plate 1 × 3 | 10 | — | 6 | P1 |
| 11 | 3022 | Plate 2 × 2 | 10 | — | 2 | P1 |
| 12 | 3069b | Tile 1 × 2 with Groove | 9 | 6 | 4 | P1 |
| 13 | 65826 | Technic Pin 1/2 with Anti-Stud | 8 | 28 | — | P1-mech |
| 14 | 93273 | Brick Curved 4 × 1 Double, No Studs | 8 | 3 | 2 | P1 |
| 15 | 87087 | Brick Special 1 × 1 with Stud on 1 Side | 7 | 6 | — | P1 |
| 16 | 2456 | Brick 2 × 6 | 6 | — | 2 | P1 |
| 17 | 3245c | Brick 1 × 2 × 2 with Inside Stud Holder | 6 | — | 2 | P1 |
| 18 | 3673 | Technic Pin without Friction Ridges | 6 | — | 24 | P1-mech |
| 19 | 15573 | Plate Special 1 × 2 with 1 Stud (Jumper) | 6 | — | 6 | P1 |
| 20 | 3749 | Technic Axle Pin without Friction Ridges | 6 | — | 8 | P1-mech |
| 21 | 6141 | Plate Round 1 × 1 with Solid Stud | 5 | — | 6 | P1 |
| 22 | 18653 | Brick Curved 1 × 3 × 2 Inverted [Inside Bow] | 5 | 5 | — | P1 |
| 23 | 60474 | Plate Round 4 × 4 with Pin Hole | 5 | 3 | — | P1 |
| 24 | 4162 | Tile 1 × 8 with Groove | 4 | 5 | — | P1 |
| 25 | 4286 | Brick Sloped 33° 3 × 1 | 4 | 6 | — | P1 |
| 26 | 3040b | Brick Sloped 45° 2 × 1 with Bottom Pin | 4 | 6 | — | P1 |
| 27 | 3021 | Plate 2 × 3 | 4 | — | 4 | P1 |
| 28 | 91405 | Plate 16 × 16 | 3 | 2 | — | P1 |
| 29 | 41539 | Plate 8 × 8 | 3 | 2 | — | P1 |
| 30 | 3941 | Brick Round 2 × 2 with Axle Hole | 3 | 15 | 4 | P1 |
| 31 | 18575 | Technic Gear 20 Tooth Double Bevel | 3 | — | 3 | P1-mech |
| 32 | 32270 | Technic Gear 12 Tooth Double Bevel | 3 | — | 3 | P1-mech |
| 33 | 3701 | Technic Brick 1 × 4 [3 Pin Holes] | 2 | 5 | 4 | P1-mech |
| 34 | 2431 | Tile 1 × 4 with Groove | 2 | 5 | 2 | P1 |
| 35 | 3706 | Technic Axle 6 | 2 | 3 | — | P1-mech |
| 36 | 15535 | Tile Special Round 2 × 2 with Hole | 2 | 6 | 4 | P1 |
| 37 | 3705 | Technic Axle 4 | 2 | 3 | — | P1-mech |
| 38 | 3700 | Technic Brick 1 × 2 [1 Pin Hole] | 2 | 6 | 4 | P1-mech |
| 39 | 3707 | Technic Axle 8 | 2 | 3 | 5 | P1-mech |
| 40 | 49153 | Tile Special 2 × 2 with Top Pin | 2 | 6 | 8 | P1 |
| 41 | 39793 | Technic Connector Beam 3 × 3 | 2 | 2 | — | P1-mech |
| 42 | 59443 | Technic Axle Connector Smooth | 2 | 4 | 4 | P1-mech |
| 43 | 14417 | Plate Special 1 × 2 Centre Side Towball | 2 | 5 | — | P1 |
| 44 | 3713 | Technic Bush | 2 | 8 | 12 | P1-mech |
| 45 | 92438 | Plate 8 × 16 | 2 | 2 | 2 | P1 |
| 46 | 3743 | Technic Gear Rack 1 × 4 | 2 | — | 10 | P1-mech |
| 47 | 3894 | Technic Brick 1 × 6 [5 Pin Holes] | 2 | — | 4 | P1-mech |
| 48 | 3035 | Plate 4 × 8 | 2 | — | 4 | P1 |
| 49 | 3678b | Brick Sloped 65° 2 × 2 × 2 | 2 | — | 4 | P1 |
| 50 | 4519 | Technic Axle 3 | 1 | 4 | 8 | P1-mech |
| 51 | 65249 | Technic Axle Pin 3L (2L axle side) | 1 | 12 | — | P1-mech |
| 52 | 30162 | Equipment Binoculars | 1 | 1 | — | P1 (representational) |
| 53 | 33320 | Animal, Frog | 1 | 2 | — | P1 (representational) |
| 54 | 3626cpr0752 | Minifig Head, freckles | 1 | 1 | — | P1 (representational) |
| 55 | 30089b | Equipment Camera Handheld | 1 | 1 | — | P1 (representational) |
| 56 | 41879a | Legs Short | 3 | 1 | — | P1 (representational) |
| 57 | 87990 | Hair Ponytail and Swept Sideways Fringe | 1 | — | 1 | P1 (representational) |

The detailed cards below cover the highest-risk shared parts first.

### 6.2 Supplement-only essentials

| Part | Name | Set | Qty | Priority |
|---|---|---|---:|---|
| 100885 | Hub, No. 12 (BricQ/SPIKE hub housing) | 45401 | 1 | P2 |
| 67351 | Hub, Programmable, SPIKE 2-Port (Small) | 45345 | 1 | P2 |
| 68488 | Motor, Small Angular, SPIKE | 45345 / 45401 | 2 | P2 |
| 37308 | Sensor, Colour, SPIKE | 45345 / 45401 | 1 | P2 |
| 47592 | Light, Colour Matrix Display, 3 × 3, SPIKE | 45401 | 2 | P2 |
| 66757 | Battery Pack, Rechargeable, for Small SPIKE Hub | 45401 | 1 | P2 |
| 39881 | Cable, USB, SPIKE / Mindstorms Robot Inventor | 45401 | 1 | P2 |
| 27448 | Turntable 2 × 2 Female | 45401 | 10 | P2 |
| 61485 | Turntable 4 × 4 Square Base, Locking | 45401 | 5 | P2 |
| 56898 | Tyre 43.2 × 14 Offset Tread | 45401 | 5 | P2 |
| 92402 | Tyre 30.4 × 14 Offset Tread | 45401 | 5 | P2 |
| 92409 | Tyre 17.5 × 6 Shallow Staggered Treads | 45401 | 5 | P2 |
| 13971 | Wheel 18 × 8 with Fake Bolts and Deep Spokes | 45401 | 5 | P2 |
| 55981 | Wheel 18 × 14 with Pin Hole, Fake Bolts | 45401 | 5 | P2 |
| 42610 | Wheel 11 × 8 with Center Groove | 45401 | 5 | P2 |
| 56904 | Wheel 30 × 14 | 45401 | 5 | P2 |
| 14226c41 | String with End Studs 41L | 45401 | 3 | P2 |
| 73843 | Brick Special 2 × 6 × 2 Weight (counterweight) | 45401 | 2 | P2 |
| 65353 | Equipment Medical Wheelchair with Clips | 45401 | 1 | P2 |
| 38648 | Equipment Magnifying Glass | 45401 | 2 | P2 |
| 32606 | Plant, Flower, 7 Thick Petals | 45401 | 4 | P3 |
| 2417 | Plant, Leaves 6 × 5 | main / 45401 | 19 / — | P1 (already main) |
| 85546 | Technic Rubber Belt Large (33 mm ID) | 45401 | 4 | P2 |
| 4185 | Technic Wedge Belt Wheel (Pulley) | 45401 | 4 | P2 |
| 2815 | Technic Wedge Belt Wheel Tyre | 45401 | 4 | P2 |
| 32498 | Technic Gear 36 Tooth Double Bevel | 45401 | 3 | P2-mech |
| 46372 | Technic Gear 28 Tooth Double Bevel | 45401 | 3 | P2-mech |
| 35443 | Plate Special 4 × 4 Splat Gear, 10 Teeth | 45401 | 5 | P2-mech |
| 35442 | Plate Special 2 × 2 Splat Gear, 6 Teeth | 45401 | 3 | P2-mech |
| 35446 | Plate Special 6 × 6 Splat Gear, 14 Teeth | 45401 | 2 | P2-mech |
| 39789 | Brick Special 2 × 4 with 3 Axle Holes | 45345 / 45401 | 15 / 10 | P2 |
| 87079 | Tile 2 × 4 with Groove | 45345 | 14 | P2 |
| 3942c | Cone 2 × 2 × 2, Open Stud | 45345 | 8 | P2 |
| 32062 | Technic Axle 2 Notched | 45345 / 45401 | 8 / 8 | P2-mech |
| 15068 | Brick Curved 2 × 2 × 2/3 | 45345 | 6 | P2 |
| 32530 | Technic Pin Connector Plate 1 × 2 × 1 2/3 | 45345 / 45401 | 6 / 2 | P2 |
| 59900 | Cone 1 × 1 [Top Groove] | 45345 | 6 | P3 |
| 2654 | Plate Round 2 × 2 with Rounded Bottom (Boat Stud) | 45345 | 6 | P2 |
| 32064a | Technic Brick 1 × 2 with Axle Hole | 45345 / 45401 | 6 / 4 | P2-mech |
| 44865 | Brick Special 1 × 2 with Pin | 45345 | 6 | P2 |
| 45590 | Technic Axle Connector Double Flexible (Rubber) | 45345 | 5 | P2-mech |
| 3738 | Technic Plate 2 × 8 [7 Holes] | 45345 / 45401 | 5 / 8 | P2 |
| 42022 | Brick Curved 6 × 1 | 45345 | 5 | P2 |
| 30145 | Brick 2 × 2 × 3 | 45345 | 5 | P2 |
| 54821 | Projectile, Zamor Sphere / Ball | 45345 | 5 | P3 |
| 3039 | Brick Sloped 45° 2 × 2 | 45345 | 5 | P2 |
| 3298 | Brick Sloped 33° 3 × 2 | 45345 | 5 | P2 |
| 32001 | Technic Plate 2 × 6 [5 Holes] | 45345 / 45401 | 5 / 4 | P2 |
| 3702 | Technic Brick 1 × 8 [7 Pin Holes] | 45345 / 45401 | 5 / 6 | P2-mech |
| 3709 | Technic Plate 2 × 4 [3 Holes] | 45345 / 45401 | 5 / 8 | P2 |
| 15279 | Plant, Grass Stem with Bar Hole | 45345 | 4 | P3 |
| 4079b | Seat / Chair 2 × 2 | 45345 | 4 | P3 |
| 95347 | Support 2 × 2 × 10 Girder Triangular | 45345 | 4 | P2 |
| 48092 | Brick Round Corner 4 × 4 Macaroni | 45345 | 4 | P2 |
| 24314c01 | Wheel Wheelchair with Fixed Black Tyre | 45345 | 4 | P3 |
| 30385 | Rock 1 × 1 Crystal 5 Point | 45345 | 4 | P3 |
| 35394 | Dish 4 × 4 Inverted with Open Stud (Radar) | 45345 | 4 | P2 |
| 14769pr1116 | Tile Round 2 × 2 with Eye Print | 45345 / 45401 | 4 / 3 | P3 |
| 98138pr0008 | Tile Round 1 × 1 with Offset Black Eye | 45345 / 45401 | 4 / 3 | P3 |
| 65834pat0002 | Wheel 43 × 14 with 4 Spokes | 45345 / 45401 | 4 / 5 | P2 |
| 32013 | Technic Axle and Pin Connector Angled #1 | 45345 / 45401 | 4 / 5 | P2-mech |
| 32524 | Technic Beam 1 × 7 Thick | 45345 / 45401 | 3 / 4 | P2-mech |
| 32526 | Technic Beam 3 × 5 L-Shape Thick | 45345 / 45401 | 3 / 2 | P2-mech |
| 6629 | Technic Beam 1 × 9 Bent (6–4) | 45345 | 3 | P2-mech |
| 44294 | Technic Axle 7 | 45345 | 3 | P2-mech |
| 39888 | Technic Pin Long without Friction Ridges | 45401 | 6 | P2-mech |
| 65304 | Technic Pin Long with Friction Ridges and Stop | 45401 | 6 | P2-mech |
| 3703 | Technic Brick 1 × 16 [15 Pin Holes] | 45401 | 6 | P2-mech |
| 3708 | Technic Axle 12 | 45401 | 5 | P2-mech |
| 60485 | Technic Axle 9 | 45401 | 5 | P2-mech |
| 32073 | Technic Axle 5 | 45401 | 5 | P2-mech |
| 50451 | Technic Axle 16 | 45401 | 4 | P2-mech |
| 32014 | Technic Axle and Pin Connector Angled #6 – 90° | 45401 | 5 | P2-mech |
| 32034 | Technic Axle and Pin Connector Angled #2 – 180° | 45401 | 3 | P2-mech |
| 32184 | Technic Axle and Pin Connector Perpendicular 3L | 45401 | 2 | P2-mech |
| 6232 | Brick Special 2 × 2 with Pin and Axle Hole | 45401 | 5 | P2 |
| 6249 | Brick Special 2 × 4 with Pins | 45401 | 2 | P2 |
| 30000 | Brick Special 2 × 2 with 2 Pins and Axle Hole | 45401 | 2 | P2 |
| 32531 | Technic Brick 4 × 6 with 2 × 4 Opening | 45401 | 3 | P2-mech |
| 91176 | Support 2 × 2 × 13 with 5 Pin Holes | 45401 | 2 | P2 |
| 32316 | Technic Beam 1 × 5 Thick | 45401 | 2 | P2-mech |
| 60484 | Technic Beam 3 × 3 T-Shape Thick | 45401 | 2 | P2-mech |
| 89953c01 | Technic Shock Absorber 6.5L | 45401 | 3 | P2-mech |
| 20953 | Brick Round 2 × 2 Sphere with Stud | 45401 | 2 | P3 |
| 3464 | Wheel Centre Small with Stub Axles (Pulley) | 45401 | 2 | P2 |
| 2655 | Wheel Holder, Plate, Round 2 × 2 Thin with Clips | 45401 | 2 | P2 |
| 48267 | Technic Tooth 1 × 3 with Axle Hole | 45401 | 2 | P2-mech |
| 61408 | Technic Beam 3 × 0.5 Liftarm with Boss | 45401 | 3 | P2-mech |
| 29685pr0001 | Animal, Rabbit / Bunny | 45401 | 2 | P3 |
| 24087 | Minifig Hipwear Ruffled Ballerina Tutu | 45401 | 2 | P3 |

---

## 7. Detailed part cards — priority 1

Each card uses the same fields. `Main role` is grounded in the build text or the part's documented use; `Supplement role` is grounded in the page montage plus the parent-set inventory. Where the exact step is unverified, the card says so.

### 7.1 3001 — Brick 2 × 4

- **What it is:** The canonical 2 × 4 stud brick, 8 studs on top, tube underside. The main structural unit of the whole build.
- **Main role:** Highest-quantity part (50 pieces) across seven colours. Builds terrain masses, creature bodies, park structures, and the heavy base of the lift-research device. Its 2 × 4 footprint is the standard "one module" that most other bricks align to.
- **Supplement role:** Not in either parent set inventory. This is a main-only baseline part, but it is the first substitute anchor: a missing 2 × 4 can often be rebuilt from two 2 × 2s or a 1 × 4 plus a 1 × 4.
- **Other uses:** Colour blocking, height adjustment, hollow walls, furniture, bridge piers, letter/shape mosaics.
- **Comparable LEGO parts:** 3001a/3001old (older moulds), 3002 (2 × 3), 3003 (2 × 2), 2456 (2 × 6), 3009 (1 × 6), 3010 (1 × 4), 3004 (1 × 2), 3008 (1 × 8).
- **Substitutes:**
  - *Function-preserving:* two 3003 2 × 2s; one 3010 1 × 4 plus one 3010; one 2456 2 × 6 trimmed by a 2 × 2 gap (only if the overhang is supported).
  - *Function-approximating:* 3002 2 × 3 plus a 1 × 2 filler; 3009 1 × 6 plus two 1 × 1s.
  - *Representation-only:* cardboard block, wooden block, foam block — no clutch, not for load-bearing steps.
- **Confidence:** A for quantity; B for identity; `needs_review`.

### 7.2 3010 — Brick 1 × 4

- **What it is:** 1 × 4 stud brick, 4 studs, tube underside. A linear span brick.
- **Main role:** 28 pieces in four colours. Long walls, rails, creature limbs, roof edges, and the long sides of the lift base. It is the main "reach" brick where a 2 × 4 would be too wide.
- **Supplement role:** 5 in SPIKE Essential (orange), 2 in BricQ (medium azure). Appears in the playground frame and the Weightlifter's long beam/rack base.
- **Other uses:** Fences, ladders, table edges, bridge decks, colour stripes, letter strokes.
- **Comparable LEGO parts:** 3009 (1 × 6), 3008 (1 × 8), 3004 (1 × 2), 3622 (1 × 3), 3003 (2 × 2), 3001 (2 × 4).
- **Substitutes:**
  - *Function-preserving:* two 3004 1 × 2s; one 3622 1 × 3 plus a 1 × 1; one 3009 1 × 6 with two studs overhanging only if supported.
  - *Function-approximating:* 3003 2 × 2 rotated (changes width); 3002 2 × 3.
  - *Representation-only:* wooden strip, card strip.
- **Confidence:** A for quantity; B for identity; `needs_review`.

### 7.3 3004 — Brick 1 × 2

- **What it is:** 1 × 2 stud brick. The smallest common rectangular brick.
- **Main role:** 27 pieces across five colours, including 14 dark brown. Fills gaps, offsets courses, makes thin walls, and builds small creature details and plant stems.
- **Supplement role:** 6 in SPIKE Essential (blue). Used in the playground and monster body as a filler/offset brick.
- **Other uses:** Mosaics, lettering, small furniture, minifig-scale walls, colour accents.
- **Comparable LEGO parts:** 3005 (1 × 1), 3622 (1 × 3), 3010 (1 × 4), 3003 (2 × 2), 3002 (2 × 3), 3001 (2 × 4).
- **Substitutes:**
  - *Function-preserving:* two 3005 1 × 1s; one 3622 1 × 3 with one stud overhang only if supported.
  - *Function-approximating:* 3003 2 × 2 (changes width); 3010 1 × 4 cut by a 1 × 2 gap.
  - *Representation-only:* card/wood offcut.
- **Confidence:** A; B; `needs_review`.

### 7.4 3003 — Brick 2 × 2

- **What it is:** 2 × 2 stud brick. The square structural unit.
- **Main role:** 22 pieces across six colours. Corners, pillars, creature joints, planters, and the transition between 2 × 4 masses and 1 × 2 details.
- **Supplement role:** Not in the parent-set overlap table (the 45345/45401 inventories use 2 × 4 and 1 × 2 more than 2 × 2), but it is the most common "make a 2 × 4 from two squares" substitute.
- **Other uses:** Towers, table legs, pixel art, chess pieces, corner posts.
- **Comparable LEGO parts:** 3001 (2 × 4), 3002 (2 × 3), 3004 (1 × 2), 3005 (1 × 1), 2456 (2 × 6).
- **Substitutes:**
  - *Function-preserving:* two 3004 1 × 2s; four 3005 1 × 1s.
  - *Function-approximating:* 3002 2 × 3 with one stud overhang; 3010 1 × 4 rotated (changes footprint).
  - *Representation-only:* square wooden block.
- **Confidence:** A; B; `needs_review`.

### 7.5 61332 — Technic Pin with Friction Ridges, Lengthwise with Stop

- **What it is:** A 2L Technic pin with friction ridges and a stop ring. The workhorse pin for load-bearing Technic joints.
- **Main role:** 20 black pins. Holds the lift-research frame, the scissor arms, the motor mount, and the hub/sensor frame. This is the highest-quantity Technic part in the main build and the one most likely to be lost.
- **Supplement role:** 28 in SPIKE Essential. Used in the playground, randomizer, monster, and goal frames. The supplement builds are pin-heavy, so this is the strongest shared mechanical part.
- **Other uses:** Any pinned joint, removable axle bearing, frame corner, motor mount, wheel holder.
- **Comparable LEGO parts:** 2780 (2L friction pin, older), 6558 (3L friction pin), 3673 (2L frictionless — **not** a load-bearing substitute), 3749 (axle pin), 43093 (axle pin with friction), 11214 (axle pin 3L).
- **Substitutes:**
  - *Function-preserving:* 2780 (same function, older mould); 6558 3L only if the extra length does not collide.
  - *Function-approximating:* 3673 frictionless pin plus a bush to add friction — changes the joint behaviour, so coach must confirm.
  - *Representation-only:* wooden dowel, paper clip — not for moving joints.
- **Confidence:** A for quantity; B for identity; `needs_review`.

### 7.6 14704 — Plate Special 1 × 2 5.9 mm Centre Side Towball Socket

- **What it is:** A 1 × 2 plate with a towball socket on the long side, centred.
- **Main role:** 13 light bluish gray pieces. The main articulation joint for creature limbs, tails, and the organic parts of the park. Pairs with 22890 / 14417 / 14419 towball plates.
- **Supplement role:** 5 in SPIKE Essential. Used for clip-on limbs and moving parts in the playground and monster.
- **Other uses:** Poseable limbs, trailer hitches, robot joints, removable tool mounts.
- **Comparable LEGO parts:** 14418 (socket, older), 14417 (towball, not socket), 22890 (end towball), 14419 (socket and towball), 3730 (2 × 2 plate with ball), 15456 (1 × 2 with ball).
- **Substitutes:**
  - *Function-preserving:* 14418 socket; 14419 combination socket/ball.
  - *Function-approximating:* 22890 ball plus a clip/bar; 3730 plate with ball plus a socket.
  - *Representation-only:* wire, string, or a fixed glue joint — loses poseability.
- **Confidence:** A; B; `needs_review`.

### 7.7 3020 — Plate 2 × 4

- **What it is:** 2 × 4 plate, one-third the height of a brick.
- **Main role:** 13 pieces across six colours. Layers, offsets, rooflines, creature undersides, and the thin top surface of the lift base.
- **Supplement role:** 2 in BricQ (lime). Used as a layer/offset in the Weightlifter base.
- **Other uses:** Flooring, tile underlay, SNOT backing, thin shelves, colour bands.
- **Comparable LEGO parts:** 3021 (2 × 3), 3022 (2 × 2), 3795 (2 × 6), 3034 (2 × 8), 3035 (4 × 8), 3023 (1 × 2).
- **Substitutes:**
  - *Function-preserving:* two 3022 2 × 2s; one 3021 2 × 3 plus a 1 × 2; two 3023 1 × 2s side by side (changes seam pattern).
  - *Function-approximating:* 3795 2 × 6 with overhang only if supported; 3034 2 × 8 cut by a 2 × 4 gap.
  - *Representation-only:* card plate.
- **Confidence:** A; B; `needs_review`.

### 7.8 3023 — Plate 1 × 2

- **What it is:** 1 × 2 plate.
- **Main role:** 13 pieces across five colours. Fine offsets, clip backing, thin trim, and the small steps around the lift and the creatures.
- **Supplement role:** 6 in BricQ (yellow). Used in the Weightlifter base and as a spacer.
- **Other uses:** Mosaics, lettering, tile underlay, small shelves.
- **Comparable LEGO parts:** 3024 (1 × 1), 3623 (1 × 3), 3710 (1 × 4), 3022 (2 × 2), 3020 (2 × 4).
- **Substitutes:**
  - *Function-preserving:* two 3024 1 × 1s; one 3623 1 × 3 with one stud overhang if supported.
  - *Function-approximating:* 3022 2 × 2 (changes width).
  - *Representation-only:* card strip.
- **Confidence:** A; B; `needs_review`.

### 7.9 32803 — Brick Curved Inverted 2 × 2 × 2/3

- **What it is:** A 2 × 2 inverted curved brick, two-thirds height, with a concave underside curve.
- **Main role:** 12 pieces across four colours. Makes the undersides of creature bodies, root arches, and the "lifted" edges of terrain. It is the main inverted-curve vocabulary piece.
- **Supplement role:** 4 in BricQ (black). Used in the Weightlifter base and as an inverted transition.
- **Other uses:** Arches, caves, vehicle fenders, roof eaves, organic body shells.
- **Comparable LEGO parts:** 24201 (inverted 2 × 1), 13547 (inverted 4 × 1), 3665 (inverted 45° slope), 18653 (inside bow), 42022 (curved 6 × 1).
- **Substitutes:**
  - *Function-preserving:* two 24201 inverted 2 × 1s; 13547 inverted 4 × 1 for a longer span.
  - *Function-approximating:* 3665 inverted slope (changes the curve profile).
  - *Representation-only:* card/foam curved shell.
- **Confidence:** A; B; `needs_review`.

### 7.10 3623 — Plate 1 × 3

- **What it is:** 1 × 3 plate.
- **Main role:** 10 pieces across three colours. Bridges a 1 × 2 gap, offsets a course by one stud, and makes thin ledges.
- **Supplement role:** 6 in BricQ (white). Used in the Weightlifter base and as a spacer.
- **Other uses:** Letter strokes, thin shelves, tile underlay, SNOT backing.
- **Comparable LEGO parts:** 3023 (1 × 2), 3710 (1 × 4), 3024 (1 × 1), 3020 (2 × 4).
- **Substitutes:**
  - *Function-preserving:* one 3023 1 × 2 plus one 3024 1 × 1; one 3710 1 × 4 with one stud overhang if supported.
  - *Function-approximating:* 3022 2 × 2 (changes width).
  - *Representation-only:* card strip.
- **Confidence:** A; B; `needs_review`.

### 7.11 3069b — Tile 1 × 2 with Groove

- **What it is:** A 1 × 2 smooth tile with a groove along the side, no studs on top.
- **Main role:** 9 pieces across four colours. Finishes surfaces, makes the smooth track for the rack gear, and gives the clean "top layer" to creature and park surfaces.
- **Supplement role:** 6 in SPIKE Essential, 4 in BricQ. Used as the smooth running surface for sliding/rack mechanisms and as a finish tile.
- **Other uses:** Floors, roads, water, table tops, smooth running tracks, mosaic fields.
- **Comparable LEGO parts:** 3069a (older), 3070b (1 × 1 tile), 2431 (1 × 4), 6636 (1 × 6), 4162 (1 × 8), 87079 (2 × 4).
- **Substitutes:**
  - *Function-preserving:* two 3070b 1 × 1 tiles; one 2431 1 × 4 with overhang only if supported.
  - *Function-approximating:* a 1 × 2 plate (adds studs, changes the sliding surface).
  - *Representation-only:* smooth card/plastic strip.
- **Confidence:** A; B; `needs_review`.

### 7.12 2431 — Tile 1 × 4 with Groove

- **What it is:** A 1 × 4 smooth tile with a side groove.
- **Main role:** 2 pieces (light bluish gray). Long smooth runs, the rack track, and the top of the lift base.
- **Supplement role:** 5 in SPIKE Essential, 2 in BricQ. Long finish runs and sliding surfaces.
- **Other uses:** Roads, rails, smooth shelves, water strips, mosaic lines.
- **Comparable LEGO parts:** 3069b (1 × 2), 6636 (1 × 6), 4162 (1 × 8), 87079 (2 × 4).
- **Substitutes:**
  - *Function-preserving:* two 3069b 1 × 2 tiles; one 6636 1 × 6 with overhang only if supported.
  - *Function-approximating:* 1 × 4 plate (adds studs).
  - *Representation-only:* card strip.
- **Confidence:** A; B; `needs_review`.

### 7.13 4162 — Tile 1 × 8 with Groove

- **What it is:** A 1 × 8 smooth tile with a side groove.
- **Main role:** 4 pieces (white, green). Long smooth runs on the lift and the park surfaces.
- **Supplement role:** 5 in SPIKE Essential (green). Long finish runs on the playground.
- **Other uses:** Roads, rails, long shelves, water, mosaic lines.
- **Comparable LEGO parts:** 6636 (1 × 6), 2431 (1 × 4), 3069b (1 × 2), 87079 (2 × 4).
- **Substitutes:**
  - *Function-preserving:* two 2431 1 × 4 tiles; one 6636 1 × 6 plus a 3069b 1 × 2.
  - *Function-approximating:* 1 × 8 plate (adds studs).
  - *Representation-only:* card strip.
- **Confidence:** A; B; `needs_review`.

### 7.14 93273 — Brick Curved 4 × 1 Double, No Studs

- **What it is:** A 4 × 1 curved brick with a double curve (S-curve) and no studs on the curved top.
- **Main role:** 8 pieces (white, red, dark pink). Organic body curves, tails, plant stems, and the soft edges of the park.
- **Supplement role:** 3 in SPIKE Essential, 2 in BricQ. Curved body/vehicle forms.
- **Other uses:** Vehicle fenders, animal bodies, arch tops, decorative waves.
- **Comparable LEGO parts:** 61678 (curved 4 × 1), 11477 (curved 2 × 1), 50950 (curved 3 × 1), 15068 (curved 2 × 2 × 2/3), 42022 (curved 6 × 1).
- **Substitutes:**
  - *Function-preserving:* two 11477 curved 2 × 1s; one 61678 curved 4 × 1 (single curve).
  - *Function-approximating:* 15068 curved 2 × 2 × 2/3 (changes footprint).
  - *Representation-only:* card/foam curve.
- **Confidence:** A; B; `needs_review`.

### 7.15 3040b — Brick Sloped 45° 2 × 1 with Bottom Pin

- **What it is:** A 2 × 1 slope at 45°, with a bottom pin for clipping into a hollow stud or a Technic hole.
- **Main role:** 4 pieces (dark green). Roof edges, root slopes, and the angled parts of the terrain.
- **Supplement role:** 6 in SPIKE Essential (bright green). Angled playground and creature forms.
- **Other uses:** Roofs, ramps, wedges, plant leaves, vehicle hoods.
- **Comparable LEGO parts:** 3040a (no bottom pin), 60477 (2 × 2 slope), 3039 (2 × 2 slope), 4286 (3 × 1 slope), 3665 (inverted).
- **Substitutes:**
  - *Function-preserving:* 3040a (same shape, no pin) only if the pin is not used.
  - *Function-approximating:* 4286 3 × 1 slope (longer); 60477 2 × 2 slope (wider).
  - *Representation-only:* card wedge.
- **Confidence:** A; B; `needs_review`.

### 7.16 4286 — Brick Sloped 33° 3 × 1

- **What it is:** A 3 × 1 slope at 33°.
- **Main role:** 4 pieces (green, dark orange). Gentle roof/terrain slopes and plant forms.
- **Supplement role:** 6 in SPIKE Essential (bright light orange). Gentle slopes on the playground.
- **Other uses:** Roofs, ramps, wedges, leaf shapes, vehicle hoods.
- **Comparable LEGO parts:** 4287 (inverted), 3298 (3 × 2 slope), 3038 (2 × 3 slope), 3040b (2 × 1 slope).
- **Substitutes:**
  - *Function-preserving:* two 3040b 2 × 1 slopes if the seam is acceptable; 3298 3 × 2 for a wider slope.
  - *Function-approximating:* 3038 2 × 3 (changes width).
  - *Representation-only:* card wedge.
- **Confidence:** A; B; `needs_review`.

### 7.17 91405 — Plate 16 × 16

- **What it is:** A 16 × 16 plate.
- **Main role:** 3 pieces (tan, green). The large ground planes of the park and the base of the lift.
- **Supplement role:** 2 in SPIKE Essential (white). Large base for the playground/randomizer.
- **Other uses:** Ground planes, diorama bases, large floors, table tops.
- **Comparable LEGO parts:** 92438 (8 × 16), 41539 (8 × 8), 3035 (4 × 8), 3811 (16 × 16 baseplate, thicker).
- **Substitutes:**
  - *Function-preserving:* two 92438 8 × 16 plates; four 41539 8 × 8 plates.
  - *Function-approximating:* 3811 baseplate (different thickness and clutch); 4 × 8 plates tiled together (visible seams).
  - *Representation-only:* cardboard base.
- **Confidence:** A; B; `needs_review`.

### 7.18 41539 — Plate 8 × 8

- **What it is:** An 8 × 8 plate.
- **Main role:** 3 pieces (tan, lime). Mid-size ground and platform modules.
- **Supplement role:** 2 in SPIKE Essential (white). Platform modules.
- **Other uses:** Platforms, floors, diorama tiles, modular bases.
- **Comparable LEGO parts:** 91405 (16 × 16), 92438 (8 × 16), 3035 (4 × 8), 3036 (6 × 8).
- **Substitutes:**
  - *Function-preserving:* two 3035 4 × 8 plates; one 92438 8 × 16 cut by an 8 × 8 gap.
  - *Function-approximating:* four 4 × 4 plates (visible seams).
  - *Representation-only:* card square.
- **Confidence:** A; B; `needs_review`.

### 7.19 92438 — Plate 8 × 16

- **What it is:** An 8 × 16 plate.
- **Main role:** 2 pieces (green). Long ground/platform modules.
- **Supplement role:** 2 in SPIKE Essential, 2 in BricQ. Long base modules.
- **Other uses:** Runways, floors, long platforms, diorama bases.
- **Comparable LEGO parts:** 91405 (16 × 16), 41539 (8 × 8), 3035 (4 × 8).
- **Substitutes:**
  - *Function-preserving:* two 41539 8 × 8 plates; one 91405 16 × 16 cut by an 8 × 8 gap.
  - *Function-approximating:* four 4 × 8 plates (visible seams).
  - *Representation-only:* card rectangle.
- **Confidence:** A; B; `needs_review`.

### 7.20 65826 — Technic Pin 1/2 with Anti-Stud

- **What it is:** A half-length (1L) Technic pin with an anti-stud on one side, used to attach a Technic beam to a studded brick.
- **Main role:** 8 bright-green pieces. The bridge between the studded System shell and the Technic lift frame. The build text explicitly uses four of these to mount the motor to studs.
- **Supplement role:** 28 in SPIKE Essential. The most-used supplement Technic pin; mounts motors and frames to studded bodies.
- **Other uses:** Motor mounts, beam-to-brick adapters, removable panels, sensor mounts.
- **Comparable LEGO parts:** 4274 (1/2 pin, no anti-stud), 3713 (bush, not a pin), 32062 (2L axle, not a pin), 3673 (2L pin), 11214 (axle pin).
- **Substitutes:**
  - *Function-preserving:* 4274 1/2 pin plus a 1 × 1 plate with hole only if the anti-stud is not needed.
  - *Function-approximating:* 3673 2L pin through a 1 × 2 brick with pin hole — changes the standoff.
  - *Representation-only:* glued/pinned dowel — not removable.
- **Confidence:** A; B; `needs_review`.

### 7.21 3743 — Technic Gear Rack 1 × 4

- **What it is:** A 1 × 4 gear rack (straight tooth bar). Commonly called `4296` in BrickLink-style catalogues.
- **Main role:** 2 white pieces. The heart of the lift-research device: the rack slides on a rail and is driven by the 12t/20t/8t gear train to raise and lower the scissor.
- **Supplement role:** 10 in BricQ (light bluish gray). Used in the Weightlifter and other BricQ mechanisms for linear motion.
- **Other uses:** Linear actuators, sliding doors, steering racks, plotter carriages, zipline trolleys.
- **Comparable LEGO parts:** 18942 (1 × 2 rack, shorter), 64781 (rack housing), 32270/18575/10928 (circular gears that mesh with it).
- **Substitutes:**
  - *Function-preserving:* two 18942 1 × 2 racks end-to-end if the pitch aligns; a longer rack from another set.
  - *Function-approximating:* a worm gear or a string-and-pulley linear drive — changes the mechanism.
  - *Representation-only:* a grooved card strip — no reliable mesh.
- **Confidence:** A for quantity; B for identity (`3743` vs `4296`); `needs_review`.

### 7.22 32270 — Technic Gear 12 Tooth Double Bevel

- **What it is:** A 12-tooth double-bevel gear with an axle hole.
- **Main role:** 3 black gears. The motor-side gear in the lift gear train; the build text calls it the "middle-sized gear".
- **Supplement role:** 3 in BricQ (black). Used in the Weightlifter and other BricQ gear trains.
- **Other uses:** Gearboxes, angle drives, clocks, robot joints, differentials.
- **Comparable LEGO parts:** 18575 (20t), 10928 (8t), 32498 (36t), 46372 (28t), 3647 (8t older), 4019 (16t).
- **Substitutes:**
  - *Function-preserving:* another 12t gear of the same mould; 18575 20t only if the spacing is adjusted.
  - *Function-approximating:* 10928 8t or 32498 36t — changes the gear ratio and the learning outcome.
  - *Representation-only:* printed card gear — no torque.
- **Confidence:** A; B; `needs_review`.

### 7.23 18575 — Technic Gear 20 Tooth Double Bevel

- **What it is:** A 20-tooth double-bevel gear with an axle hole (type 1).
- **Main role:** 3 tan gears. The large transfer gear between the motor gear and the 8t/rack; the build text calls it the "largest gear in this group".
- **Supplement role:** 3 in BricQ (tan). Same gear train role in the Weightlifter.
- **Other uses:** Gearboxes, torque transfer, clocks, robot joints.
- **Comparable LEGO parts:** 32270 (12t), 10928 (8t), 32498 (36t), 46372 (28t), 4019 (16t).
- **Substitutes:**
  - *Function-preserving:* another 20t of the same mould; 32270 12t only with spacing/ratio changes.
  - *Function-approximating:* 46372 28t or 32498 36t — changes ratio.
  - *Representation-only:* card gear.
- **Confidence:** A; B; `needs_review`.

### 7.24 10928 — Technic Gear 8 Tooth (Reinforced)

- **What it is:** An 8-tooth reinforced gear. Commonly called `8169` in BrickLink-style catalogues.
- **Main role:** 1 dark-gray gear. The small gear on the 3L axle in the 1 × 3 Technic brick; it meshes with the 20t and completes the motor→rack train.
- **Supplement role:** Not in the parent-set overlap table, but the same 8t gear family is common in BricQ/SPIKE mechanisms.
- **Other uses:** Small gearboxes, encoder wheels, clock movements, fine ratio adjustments.
- **Comparable LEGO parts:** 3647 (8t older), 32270 (12t), 18575 (20t), 32498 (36t).
- **Substitutes:**
  - *Function-preserving:* 3647 8t if the axle/clutch fits.
  - *Function-approximating:* 32270 12t — changes ratio and spacing.
  - *Representation-only:* card gear.
- **Confidence:** A; B; `needs_review`.

### 7.25 65249 — Technic Axle Pin 3L (2L Axle Side)

- **What it is:** A 3L connector with a 2L axle on one side and a pin on the other.
- **Main role:** 1 white piece. Connects the 12t motor gear to the motor's axle hole; the build text uses it as the "white 3L axle/pin combo with a 2L axle side".
- **Supplement role:** 12 in SPIKE Essential. Motor/gear connections in the Quirky Creations builds.
- **Other uses:** Motor-to-gear coupling, axle-to-pin transitions, removable drive shafts.
- **Comparable LEGO parts:** 11214 (axle pin 3L), 6628 (axle pin with friction), 43093 (axle pin with friction), 3749 (axle pin 3L).
- **Substitutes:**
  - *Function-preserving:* 11214 if the pin/axle lengths match; 3749 if the friction is acceptable.
  - *Function-approximating:* 6628/43093 with friction — changes slip behaviour.
  - *Representation-only:* dowel — no clutch.
- **Confidence:** A; B; `needs_review`.

### 7.26 3705 / 3706 / 3707 — Technic Axles 4 / 6 / 8

- **What they are:** Cross-section Technic axles in 4L, 6L, and 8L.
- **Main role:** 2 each (black/red/black). The lift gear train and scissor pivots; the 3L axle (`4519`) is the short one, and these are the longer spans.
- **Supplement role:** 3/3/3 in SPIKE Essential and —/—/5 in BricQ. Beam frames, wheels, and gear positions.
- **Other uses:** Wheel axles, pivot shafts, gear shafts, steering columns, crane booms.
- **Comparable LEGO parts:** 4519 (3L), 32062 (2L notched), 60485 (9L), 3708 (12L), 50451 (16L), 44294 (7L), 32073 (5L).
- **Substitutes:**
  - *Function-preserving:* the next length up with a bush to take up the extra length; 32062 2L plus a connector.
  - *Function-approximating:* a shorter axle plus an axle connector — changes stiffness and length.
  - *Representation-only:* wooden dowel — no cross-section clutch.
- **Confidence:** A; B; `needs_review`.

### 7.27 3713 — Technic Bush

- **What it is:** A small round bush that fits on an axle and holds it in place.
- **Main role:** 2 red bushes. Axle retention in the lift gear train and scissor pivots.
- **Supplement role:** 8 in SPIKE Essential, 12 in BricQ. Axle retention in the beam frames.
- **Other uses:** Wheel spacers, axle end-stops, gear spacing, pivot retention.
- **Comparable LEGO parts:** 42798 (newer bush), 32123 (half bush), 6590 (older bush), 4265c (bush with teeth).
- **Substitutes:**
  - *Function-preserving:* 42798 (same function, newer mould); two 32123 half bushes.
  - *Function-approximating:* a 1L axle connector as a spacer — changes the profile.
  - *Representation-only:* tape/putty — not reusable.
- **Confidence:** A; B; `needs_review`.

### 7.28 3700 / 3701 / 3894 — Technic Bricks 1 × 2 / 1 × 4 / 1 × 6

- **What they are:** Studded Technic bricks with pin holes (1, 3, and 5 holes).
- **Main role:** 2 + 2 + 2 pieces. The studded-to-Technic transition: they hold the gear-train axles, the motor mount, and the scissor frame while still connecting to System bricks.
- **Supplement role:** 6/5/— in SPIKE Essential and 4/4/4 in BricQ. Frame building and motor mounts.
- **Other uses:** Gearbox walls, motor mounts, hinge mounts, structural adapters.
- **Comparable LEGO parts:** 3702 (1 × 8), 3895 (1 × 12), 3703 (1 × 16), 6541 (1 × 1 with hole), 5565 (1 × 3 with 3 holes), 31493 (1 × 2 with axle hole).
- **Substitutes:**
  - *Function-preserving:* a longer Technic brick with unused holes; 5565 for the 1 × 3 case.
  - *Function-approximating:* a standard brick plus a separate pin hole plate — changes rigidity.
  - *Representation-only:* card frame — no pin clutch.
- **Confidence:** A; B; `needs_review`.

### 7.29 15535 — Tile Special Round 2 × 2 with Hole

- **What it is:** A round 2 × 2 tile with a central hole.
- **Main role:** 2 white pieces. A smooth pivot/axle pass-through on the lift and the creature joints.
- **Supplement role:** 6 in SPIKE Essential, 4 in BricQ. Pivot caps and axle pass-throughs.
- **Other uses:** Turntable caps, axle covers, pivot washers, decorative portholes.
- **Comparable LEGO parts:** 14769 (round 2 × 2 tile, no hole), 4032 (round 2 × 2 plate with axle hole), 60474 (round 4 × 4 plate with pin hole), 15535 itself in other colours.
- **Substitutes:**
  - *Function-preserving:* 4032 if a plate height is acceptable; 60474 for a larger pivot.
  - *Function-approximating:* 14769 plus a drilled/axle hole — not standard.
  - *Representation-only:* card disc.
- **Confidence:** A; B; `needs_review`.

### 7.30 49153 — Tile Special 2 × 2 with Top Pin

- **What it is:** A 2 × 2 tile with a pin/stud on top for stacking a Technic connection.
- **Main role:** 2 light bluish gray pieces. The lift's stacked pivot/connection points.
- **Supplement role:** 6 in SPIKE Essential, 8 in BricQ. Stacked connections in the beam frames.
- **Other uses:** Stacked pivots, removable modules, SNOT transitions, display stands.
- **Comparable LEGO parts:** 2460 (2 × 2 plate with pin), 18674 (2 × 2 tile with pin hole), 11203 (inverted 2 × 2 tile), 15535 (round tile with hole).
- **Substitutes:**
  - *Function-preserving:* 2460 if a plate height is acceptable.
  - *Function-approximating:* 11203 inverted tile plus a pin — changes the stack height.
  - *Representation-only:* card square.
- **Confidence:** A; B; `needs_review`.

---

## 8. Priority 1 quick reference — remaining shared parts

These are shared with the main build but are lower quantity or more specialised. They still matter because a missing one can block a specific step.

| Part | What it is | Main role | Supplement role | Other uses | Comparable LEGO parts | Substitutes |
|---|---|---|---|---|---|---|
| 87087 | Brick 1 × 1 with stud on one side | Sideways SNOT detail on creatures/plants | 6 in 45345 (red): side detail | SNOT, eyes, small clips | 4070, 11211, 52107, 99206 | 4070 if side stud is enough; 1 × 1 brick + clip |
| 18653 | Curved 1 × 3 × 2 inverted inside bow | Inside-curve arch for roots/bodies | 5 in 45345 (orange): body curve | Arches, caves, fenders | 18654, 30099, 3659, 14395 | 14395 arch if the inside curve is not visible |
| 60474 | Round 4 × 4 plate with pin hole | Large pivot/turntable base | 3 in 45345 (magenta): pivot | Turntables, robot waists, clock faces | 4032, 11833, 87081 | 4032 2 × 2 for a smaller pivot; 27448 turntable |
| 14417 | Plate 1 × 2 centre side towball | Ball half of the articulation pair | 5 in 45345: limb joint | Poseable limbs, hitches | 14419, 22890, 3730, 15456 | 22890 end ball; 3730 2 × 2 ball plate |
| 39793 | Technic connector beam 3 × 3 | Triangular frame connector | 2 in 45345: frame corner | Frame corners, braces | 60484 T-beam, 32526 L-beam, 64179 frame | 32526 L-beam if the angle matches |
| 59443 | Technic axle connector smooth | Smooth axle joiner | 4 in 45345, 4 in 45401: axle extension | Axle extensions, steering | 6538, 32184, 42003 | 6538 axle connector; 32184 perpendicular if the angle is acceptable |
| 3673 | Technic pin without friction | Free-spinning pivot pin | 24 in 45401: free pivots | Hinges, idler gears, free wheels | 2780 (friction), 3673, 32556 | 2780 only if friction is acceptable; otherwise no substitute |
| 3749 | Technic axle pin without friction | Axle-to-pin transition | 8 in 45401: axle/pin joint | Drive shafts, pivots | 6562, 11214, 6628, 43093 | 6562 older; 11214 if lengths match |
| 6141 | Round plate 1 × 1 with solid stud | Small round detail | 6 in 45401: detail | Eyes, studs, dots | 4073, 85861, 98138 | 4073 older; 98138 tile if smooth |
| 3021 | Plate 2 × 3 | Mid-size plate | 4 in 45401: layer | Floors, offsets | 3020, 3022, 3623 | 3020 2 × 4 cut by a 1 × 2 gap; 3022 + 3023 |
| 3941 | Round brick 2 × 2 with axle hole | Round axle housing | 15 in 45345, 4 in 45401: axle housing | Turntables, wheels, pivots | 6143, 3062b, 87081 | 6143 if the axle hole matches; 3062b 1 × 1 |
| 2456 | Brick 2 × 6 | Long brick | 2 in 45401: long wall | Walls, beams, benches | 44237, 3001 ×? , 3009 | two 3001 2 × 4s + 3003 2 × 2; 44237 older |
| 3245c | Brick 1 × 2 × 2 with inside stud holder | Tall 1 × 2 brick | 2 in 45401: tall support | Pillars, walls, tall frames | 3245a/b, 2454, 2357 | 2454 1 × 2 × 5 only if height allows; two 3004s stacked |
| 15573 | Jumper plate 1 × 2 with 1 stud | Offset stud plate | 6 in 45401: offset | SNOT, mosaics, offsets | 3794a/b, 87580 2 × 2 | 3794 older; 3023 + 1 × 1 plate |
| 3035 | Plate 4 × 8 | Large plate | 4 in 45401: base | Floors, platforms | 3036 6 × 8, 3020 ×4, 41539 | two 3020 2 × 4s; 41539 8 × 8 |
| 3678b | Slope 65° 2 × 2 × 2 with bottom tube | Steep slope | 4 in 45401: steep roof | Roofs, ramps, wedges | 3678a, 60477, 3039 | 60477 45° if the steepness is not critical |
| 4519 | Technic axle 3 | Short axle | 4 in 45345, 8 in 45401: gear shaft | Gear shafts, pivots | 3705 4L, 32062 2L, 3706 6L | 3705 4L with a bush to take up length |
| 30162 | Binoculars | Minifig accessory | 1 in 45345: role-play | Role-play, decoration | 30089b camera, 4360 | any small handheld accessory |
| 33320 | Frog | Animal | 2 in 45345: role-play | Story, decoration | 28841, 49584 | toy frog, printed card |
| 3626cpr0752 | Minifig head, freckles | Minifig head | 1 in 45345: character | Role-play | other 3626 heads | any compatible head |
| 30089b | Camera handheld | Minifig accessory | 1 in 45345: role-play | Role-play, decoration | 30089, 4360 | card camera |
| 41879a | Legs short | Minifig lower body | 1 in 45345: character | Role-play | 41879, 73200 | any minifig legs |
| 87990 | Hair ponytail and swept fringe | Minifig headwear | 1 in 45401: character | Role-play | other hair pieces | any compatible hair/hat |

---

## 9. Supplement-only essentials

These are the parts the supplements need that the main build does not have (or has only as a different variant). They are the real risk for supplemental flows.

### 9.1 Electronics

| Part | Name | What it is | Role in the builds | Other uses | Comparable | Substitutes |
|---|---|---|---|---|---|---|
| 67351 | SPIKE 2-port small hub | Programmable hub, 2 ports, Bluetooth | Brain of the SPIKE Quirky Creations builds (High-Tech Playground, Literary Randomizer, Trash Monster Machine, Winning Goal). Runs the motor/sensor programs. | Robot control, data logging, classroom coding | 100885 (BricQ hub housing), 88012 (older hub) | No third-party equivalent. Unpowered alternative: hand-crank the mechanism; coach-led manual demo. |
| 100885 | Hub, No. 12 (BricQ/SPIKE hub housing) | Hub housing used in BricQ Motion Essential | BricQ hub for the Weightlifter/other BricQ builds | Same | 67351 | No equivalent; BricQ builds can run unpowered. |
| 68488 | Small angular SPIKE motor | Motor with white housing and wire | Drives the seesaw, randomizer, monster jaw, goal keeper, and the main lift | Any geared mechanism | 88008 (medium motor), 45303 (older) | Hand crank; a geared hand wheel; a rubber-band store. |
| 37308 | SPIKE colour sensor | Colour/light sensor | Trash Monster Machine sorting/trigger; main hub/sensor frame | Line following, colour sorting, trigger | 88007 (older colour sensor) | A human "sensor" role; coloured paper + flashlight; no automatic sensing. |
| 47592 | SPIKE 3 × 3 colour matrix light | 3 × 3 LED display | Feedback/expression in BricQ/SPIKE builds | Status display, pixel art, mood | 88005 (older light) | Printed card face; coloured paper; no powered display. |
| 66757 | Rechargeable battery for small SPIKE hub | Battery pack | Powers the hub | Same | 88011 | USB power bank only with the correct cable; otherwise unpowered. |
| 39881 | SPIKE USB cable | Data/power cable | Connects hub to device/charger | Same | standard USB-C/USB-A cable if compatible | Any compatible USB cable; check connector. |

**T-041 rule for electronics.** The main 277-element manifest does **not** include these. The build text references a small hub, motor, and colour sensor. So the brick BOM and the powered BOM are different. The inventory gate must ask the coach separately whether the powered parts are present. If not, the flow must fall back to the unpowered version or not be offered. Do not assume a hub because the bricks are present.

### 9.2 Motion and structure

| Part | Name | What it is | Role | Other uses | Comparable | Substitutes |
|---|---|---|---|---|---|---|
| 27448 | Turntable 2 × 2 female | Small turntable | Rotating base for randomizer/playground/weightlifter | Robot waists, lazy Susans, steering | 3679/3680, 61485 | 61485 4 × 4 if space allows; 60474 + 4032 pivot |
| 61485 | Turntable 4 × 4 square base, locking | Large locking turntable | Heavy rotating base | Cranes, vehicle chassis, displays | 27448, 3679 | 27448 for light loads; 60474 + 4032 |
| 56898 | Tyre 43.2 × 14 offset tread | Large tyre | Wheels for vehicles/weightlifter | Cars, carts, robots | 92402, 92409, 2815 | 92402/92409 if diameter is not critical; toy wheel |
| 92402 | Tyre 30.4 × 14 offset tread | Medium tyre | Wheels | Cars, carts | 56898, 92409 | 92409; toy wheel |
| 92409 | Tyre 17.5 × 6 shallow staggered | Small tyre | Small wheels | Carts, robots | 92402, 56898 | 92402; toy wheel |
| 13971 | Wheel 18 × 8 with fake bolts | Small wheel | Wheel/rim | Carts, robots | 55981, 42610, 56904 | 42610; bottle cap + dowel |
| 55981 | Wheel 18 × 14 with pin hole | Medium wheel | Wheel/rim | Carts, robots | 13971, 56904 | 56904; 3D-printed wheel |
| 42610 | Wheel 11 × 8 with centre groove | Small wheel | Wheel/rim | Carts, robots | 13971, 55981 | 13971; bottle cap |
| 56904 | Wheel 30 × 14 | Large wheel | Wheel/rim | Carts, robots | 55981, 65834 | 65834; toy wheel |
| 65834pat0002 | Wheel 43 × 14 with 4 spokes | Large spoked wheel | Wheel/rim | Carts, robots | 56904, 55981 | 56904; toy wheel |
| 14226c41 | String with end studs 41L | String with LEGO stud ends | Hanging/pulling in the Weightlifter and pulley builds | Cranes, ziplines, curtains | 14224 (older), 85546 belt | Cotton string + tape; shoelace |
| 73843 | Brick 2 × 6 × 2 weight (counterweight) | Heavy weight brick | Counterweight/balance in the Weightlifter | Cranes, scales, ballast | 73043? / any dense brick stack | Coins/washers in a bag; metal nut; small sandbag |
| 85546 | Rubber belt large (33 mm ID) | Round rubber belt | Belt drive in BricQ mechanisms | Pulleys, conveyors, band drives | 85545, 85544, 85547 | Rubber band; hair tie; O-ring |
| 4185 | Technic wedge belt wheel (pulley) | Pulley wheel | Belt drive | Conveyors, winches | 49750, 3464 | 3464 pulley; 3D-printed pulley |
| 2815 | Technic wedge belt wheel tyre | Rubber tyre for 4185 | Belt/pulley grip | Belt drive | 85546 belt | Rubber band |
| 32498 | Technic gear 36 tooth double bevel | Large gear | Gear ratio in BricQ mechanisms | Gearboxes, clocks | 46372, 18575, 32270 | 46372 28t with spacing change |
| 46372 | Technic gear 28 tooth double bevel | Medium-large gear | Gear ratio | Gearboxes | 32498, 18575 | 18575 20t with spacing change |
| 35443 | 4 × 4 splat gear, 10 teeth | Flat gear plate | Turntable/gear interaction | Rotating displays, gear art | 35442, 35446 | 27448 turntable; 18575 gear |
| 35442 | 2 × 2 splat gear, 6 teeth | Small flat gear | Small rotation | Gear art, turntables | 35443, 35446 | 27448; 4032 + 18575 |
| 35446 | 6 × 6 splat gear, 14 teeth | Large flat gear | Large rotation | Gear art, turntables | 35443, 35442 | 27448; 61485 |
| 39789 | Brick 2 × 4 with 3 axle holes | Technic brick with axle holes | Axle frame | Gearbox walls, frames | 3701, 6249, 32000 | 3701 + separate plates |
| 87079 | Tile 2 × 4 with groove | Large smooth tile | Finish/sliding surface | Floors, roads, mosaics | 2431, 4162, 3069b | two 2431 1 × 4 tiles |
| 3942c | Cone 2 × 2 × 2 open stud | Large cone | Decorative/structural cone | Trees, rockets, roofs | 59900, 4589b | 59900 1 × 1 cone; card cone |
| 32062 | Technic axle 2 notched | Short notched axle | Short gear/pivot shaft | Gear shafts, wheels | 4519, 3705, 60485 | 4519 3L with a bush |
| 15068 | Curved 2 × 2 × 2/3 | Small curved brick | Organic curve | Fenders, bodies, arches | 50950, 11477, 93273 | 11477; 93273 |
| 32530 | Technic pin connector plate 1 × 2 × 1 2/3 | Pin connector plate | Frame joint | Frames, braces | 32529, 39793, 32184 | 39793 if the angle matches |
| 59900 | Cone 1 × 1 top groove | Small cone | Decorative | Trees, hats, details | 4589b, 3942c | 4589b; card cone |
| 2654 | Round 2 × 2 plate with rounded bottom (boat stud) | Rounded plate | Smooth underside/slide | Boats, slides, curved bases | 4073, 6141, 98138 | 6141; 98138 tile |
| 32064a | Technic brick 1 × 2 with axle hole | Axle-hole brick | Axle frame | Gearbox walls, wheels | 31493, 3700, 32064b | 31493; 3700 + separate axle hole |
| 44865 | Brick 1 × 2 with pin, bottom stud holder | Pin brick | Frame joint | Frames, hinges | 6232, 6541, 30000 | 6232; 6541 + pin |
| 45590 | Technic axle connector double flexible (rubber) | Flexible axle connector | Flexible drive | Steering, flexible shafts | 59443, 32184 | 59443 if a rigid angle is acceptable; rubber tube |
| 3738 | Technic plate 2 × 8 [7 holes] | Technic plate | Frame/gear mount | Gearbox walls, frames | 32001, 3709 | 32001 2 × 6; 3709 2 × 4 |
| 42022 | Curved 6 × 1 | Long curved brick | Organic curve | Bodies, fenders, arches | 50950, 11477, 93273 | 93273; 11477 ×3 |
| 30145 | Brick 2 × 2 × 3 | Tall 2 × 2 brick | Tall support | Pillars, walls | 3245c, 2357, 2454 | 3245c; stacked 3003s |
| 54821 | Zamor sphere / ball | Spherical projectile | Ball/rolling element | Ball runs, decoration | 37837, 20953 | Marble; ping-pong ball (size check) |
| 3039 | Slope 45° 2 × 2 | Medium slope | Roof/ramp | Roofs, ramps | 3038, 3040b, 3298 | 3040b ×2; 3038 |
| 3298 | Slope 33° 3 × 2 | Wide slope | Roof/ramp | Roofs, ramps | 3038, 3039, 4286 | 3038; 4286 + 3040b |
| 32001 | Technic plate 2 × 6 [5 holes] | Technic plate | Frame/gear mount | Gearbox walls | 3738, 3709 | 3738 2 × 8; 3709 2 × 4 |
| 3702 | Technic brick 1 × 8 [7 holes] | Long Technic brick | Long frame | Frames, gearbox walls | 3894, 3703, 3701 | 3894 1 × 6 + 3701 1 × 4 |
| 3709 | Technic plate 2 × 4 [3 holes] | Small Technic plate | Frame/gear mount | Gearbox walls | 3738, 32001 | 32001 2 × 6 cut by a 2 × 2 gap |
| 15279 | Plant, grass stem with bar hole | Grass stem | Foliage | Plants, decoration | 2417, 6064, 32606 | Craft grass; green paper |
| 4079b | Seat / chair 2 × 2 | Minifig seat | Role-play | Furniture, vehicles | 4079, 3475 | Any 2 × 2 brick + back |
| 95347 | Support 2 × 2 × 10 girder triangular | Tall support | Tall frame/leg | Towers, cranes, bridges | 91176, 32531 | 91176 2 × 2 × 13; stacked bricks |
| 48092 | Brick round corner 4 × 4 macaroni | Large curved corner | Organic corner | Buildings, arches, bodies | 3063, 85080, 27925 | 27925 tile macaroni; curved slopes |
| 24314c01 | Wheelchair wheel with fixed tyre | Small wheel | Wheelchair/vehicle | Carts, props | 24314, 3464 | 3464 pulley; toy wheel |
| 30385 | Rock 1 × 1 crystal 5 point | Crystal | Decoration | Treasure, magic, terrain | 30153, 30385 | Craft gem; coloured paper |
| 35394 | Dish 4 × 4 inverted (radar) | Dish | Decoration/reflector | Radar, bowls, roofs | 3960, 4740 | 3960 dish; card disc |
| 14769pr1116 / 98138pr0008 | Eye-print round tiles | Printed eyes | Character eyes | Faces, decoration | 44690, 113420 | Sticker eyes; marker on a plain tile |
| 32013 | Technic axle and pin connector angled #1 | Angled connector | Frame angle | Frames, steering | 32014, 32034, 32184 | 32014 #6 if the angle matches |
| 32524 | Technic beam 1 × 7 thick | Beam | Frame | Frames, arms | 32523, 40490, 32316 | 40490 1 × 9 with overhang; 32316 1 × 5 |
| 32526 | Technic beam 3 × 5 L-shape thick | L-beam | Frame corner | Frames, braces | 60484, 39793, 64179 | 39793 3 × 3; 60484 T-beam |
| 6629 | Technic beam 1 × 9 bent (6–4) | Bent beam | Angled frame | Frames, arms | 42149, 32526 | 42149 if the angle matches; 32524 + 32526 |
| 44294 | Technic axle 7 | Axle | Shaft | Gear shafts, wheels | 3706, 3707, 60485 | 3707 8L with a bush; 3706 6L + connector |
| 39888 | Technic pin long without friction, anti-roll | Long pin | Frame joint | Frames, pivots | 65304, 6558 | 65304 with friction if acceptable |
| 65304 | Technic pin long with friction and stop | Long friction pin | Load-bearing frame joint | Frames, pivots | 39888, 6558 | 6558 3L; 39888 if friction is not needed |
| 3703 | Technic brick 1 × 16 [15 holes] | Very long Technic brick | Long frame | Frames, cranes | 3895, 3702, 3894 | 3895 1 × 12 + 3702 1 × 8 |
| 3708 | Technic axle 12 | Long axle | Long shaft | Cranes, vehicles | 60485, 50451, 3707 | 60485 9L + connector; 50451 16L with a bush |
| 60485 | Technic axle 9 | Axle | Shaft | Gear shafts, wheels | 3708, 3707, 32073 | 3708 12L with a bush; 3707 8L + connector |
| 32073 | Technic axle 5 | Axle | Shaft | Gear shafts | 3705, 3706, 44294 | 3706 6L with a bush; 3705 4L + connector |
| 50451 | Technic axle 16 | Very long axle | Long shaft | Cranes, vehicles | 3708, 60485 | 3708 12L + connector |
| 32014 | Angled connector #6 – 90° | Angled frame connector | Frame angle | Frames, steering | 32013, 32034, 32184 | 32013 #1 if the angle matches |
| 32034 | Angled connector #2 – 180° | Angled frame connector | Frame angle | Frames | 32013, 32014, 32184 | 32013/32014 pair |
| 32184 | Perpendicular connector 3L | Perpendicular frame connector | Frame joint | Frames, steering | 32013, 32014, 59443 | 59443 + 32013 |
| 6232 | Brick 2 × 2 with pin and axle hole | Pin/axle brick | Frame joint | Gearbox walls, wheels | 39789, 30000, 42929 | 39789 + pin; 30000 |
| 6249 | Brick 2 × 4 with pins | Pin brick | Frame joint | Frames, hinges | 65155, 65514, 30000 | 30000 ×2; 39789 + pins |
| 30000 | Brick 2 × 2 with 2 pins and axle hole | Pin/axle brick | Frame joint | Frames, wheels | 6232, 6249, 42929 | 6232 + pin |
| 32531 | Technic brick 4 × 6 with 2 × 4 opening | Large frame brick | Frame | Frames, gearboxes | 1680, 91176 | 1680 6 × 8 with opening; 3703 + 3702 |
| 91176 | Support 2 × 2 × 13 with 5 holes | Tall support | Tall frame/leg | Towers, cranes | 95347, 32531 | 95347 2 × 2 × 10; stacked bricks |
| 32316 | Technic beam 1 × 5 thick | Beam | Frame | Frames, arms | 32524, 40490, 32523 | 32524 1 × 7 with overhang; 32523 1 × 3 + 1 × 2 |
| 60484 | Technic beam 3 × 3 T-shape thick | T-beam | Frame corner | Frames, braces | 32526, 39793, 64179 | 32526 L-beam; 39793 3 × 3 |
| 89953c01 | Technic shock absorber 6.5L | Spring shock | Suspension/bounce | Vehicles, robots | 76138, 731c | 76138; rubber band + pivot |
| 20953 | Round 2 × 2 sphere with stud | Sphere | Ball/rolling element | Ball runs, decoration | 37837, 54821 | Marble; ping-pong ball |
| 3464 | Wheel centre small with stub axles (pulley) | Small pulley wheel | Belt/pulley | Conveyors, winches | 4185, 49750 | 4185 pulley; 3D-printed pulley |
| 2655 | Wheel holder plate round 2 × 2 with clips | Wheel mount | Wheel/axle mount | Carts, robots | 26716, 3464 | 26716; 2 × 2 plate + axle |
| 48267 | Technic tooth 1 × 3 with axle hole | Tooth/claw | Gripper/ratchet | Robots, claws | 32072, 3647 | 32072; clip/bar claw |
| 61408 | Technic beam 3 × 0.5 liftarm with boss | Thin liftarm | Frame/arm | Linkages, arms | 32523, 32524 | 32523 1 × 3; 32524 1 × 7 |
| 29685pr0001 | Rabbit/bunny | Animal | Role-play | Story, decoration | 28841, 49584 | Toy rabbit; printed card |
| 24087 | Ruffled ballerina tutu | Minifig hipwear | Role-play | Costume, decoration | other hipwear | Fabric scrap; card skirt |

---

## 10. Non-LEGO alternatives

Use these only when the coach has confirmed that the LEGO part is unavailable and that the substitute preserves the learning. None of these have LEGO clutch, so they are **representation-only** unless noted.

| Need | Non-LEGO option | Notes |
|---|---|---|
| Baseplate / large ground plane | Corrugated cardboard, foam board, MDF offcut | Cut to the same footprint; tape the model down. No studs, so bricks will not clutch. |
| Brick mass / terrain | Wooden blocks, foam blocks, air-dry clay | Good for scenery; not for structural steps that carry a mechanism. |
| Plate / tile surface | Card, plastic sheet, laminated paper | Use for sliding surfaces; check friction. |
| Technic axle | Wooden dowel, brass rod, skewer | Sand to fit; no cross-section clutch, so gears will slip. |
| Technic pin | Wooden dowel, paper clip, split pin | Not for load-bearing joints; can be a temporary pivot. |
| Rack gear | Grooved card strip, 3D-printed rack | Hand-driven only; no reliable mesh with LEGO gears. |
| Gear | 3D-printed gear, card gear | Hand-driven demonstration; do not mix with LEGO gears under load. |
| Pulley | Thread spool, cotton reel, 3D-printed pulley | Pair with string. |
| Belt | Rubber band, hair tie, O-ring | Check tension; can slip. |
| String | Cotton string, shoelace, yarn | Tape or tie the ends. |
| Counterweight | Coins/washers in a bag, metal nut, small sandbag | Weigh it; keep small parts away from young children. |
| Wheel / tyre | Bottle cap, CD, toy wheel, 3D print | Pair with a dowel axle. |
| Turntable | Lazy Susan bearing, paper fastener, CD spindle | Paper fastener is good for a light cardboard model. |
| Colour sensor | Human "sensor" role, coloured paper, flashlight | No automatic sensing; the child or coach acts as the sensor. |
| Hub / motor | Hand crank, rubber-band store, geared hand wheel | The mechanism becomes manual; the learning shifts from programming to mechanism. |
| Magnifier | Real magnifying glass, jeweller's loupe | Supervision required. |
| Wheelchair | Toy wheelchair, card cutout | Representation only. |
| Flowers / leaves | Craft flowers, tissue paper, felt, real leaves | Check allergies; avoid small parts for under-3s. |
| Eyes | Stickers, marker on a plain tile, googly eyes | Googly eyes are a choking hazard for young children. |
| Ball / sphere | Marble, ping-pong ball, wooden bead | Size check; marbles are a choking hazard. |

---

## 11. Substitution rules for T-041

These rules keep the inventory gate honest and keep the child game inside the T-041 constraints.

1. **Hard gate first.** If a required part is absent and the coach has not approved a substitute, the activity is not offered. Do not generate a "make do" flow silently.
2. **Coach confirms, child chooses.** The coach confirms physical availability. The child still chooses among 2–3 offered options. The engine never tells the child that a part is "missing" or that they are "behind".
3. **Classify the substitute.**
   - **Function-preserving:** same connection and same motion. Safe for the build step.
   - **Function-approximating:** same broad motion but different ratio, friction, or geometry. Offer only with a coach note and a adjusted expectation.
   - **Representation-only:** scenery or role-play. Never use for a load-bearing or moving step.
4. **No score, no ranking, no progress judgement.** A substitution is logistics, not assessment. Do not record "used substitute" as a deficit, a score, or a progress signal.
5. **Label optional ideas.** If a substitute opens an extra challenge, label it `Extra` or `Extra idea`, keep it optional, and keep it inside the 3–5 turn / ≤20 minute envelope.
6. **Keep the session/Core Value tie.** A substitution must not break the session's Core Value link. If the substitute changes the mechanism enough that the link no longer holds, do not offer it.
7. **Age-adjust.** For grade 2–5, prefer larger parts and avoid small loose items (marbles, googly eyes, coins) unless supervised. For younger siblings, use the representation-only column.
8. **Save/WIP.** If a child stops mid-build, save the WIP state with the parts actually used and the substitutes actually approved. Do not "correct" the record later.
9. **Coach-only sources stay coach-only.** Complementary/XLR material and extended-learning notes are coach-facing. `supplemental_registry_refs` are metadata only; they do not become child-facing text.
10. **No runtime vision.** Do not add a model call to identify a part from a photo. Use the cached catalogue identity or the coach's confirmation.

---

## 12. Gaps and `needs_review`

| Gap | Impact | Next check |
|---|---|---|
| Per-build BOMs are not extracted; only parent-set inventories and page callouts exist. | Supplement quantities are upper bounds, not build usage. | Parse the callout images per page, or transcribe the part callouts for the five builds. |
| 0 / 277 main inventory elements reviewed against images. | Element→part identity is catalogue-only. | Spot-check the top 30 parts against `data/media/build/parts/*.png` and the printed inventory. |
| Variant suffixes (`3069b`, `3040b`, `41879a`, `2456`, `3245c`, `3749`, `3678b`, `3941`, `33320`, `30089b`, `3713`, `3626cpr0752`) are not resolved to a single design family. | Counts differ by 171 vs 177; substitutes may use the wrong variant. | Decide a variant policy; record it in the part ontology. |
| BrickLink vs Rebrickable IDs diverge (`4296` vs `3743`, `64289` vs `40490`, `8169` vs `10928`). | A search for one ID misses the other. | Store both IDs in the part record. |
| Electronics are absent from the 277-element manifest but present in the build text. | The brick BOM is incomplete for powered steps. | Add a separate powered-BOM record for hub, motor, sensor, cable, battery. |
| Supplement page annotations have no part labels. | Role evidence is visual, not textual. | Add part labels to the annotation schema, or transcribe the callouts. |
| Weightlifter is 104 pages; only the first 12 were inspected. | Later mechanism parts are unverified. | Review pages 13–104 in chunks; record the barbell/rack/counterweight assembly. |
| Brickset is rate-limited (HTTP 429). | No per-element page verification. | Retry later with a slower cadence, or use the Rebrickable catalogue only. |
| Colour names are Rebrickable names, not LEGO official names. | Colour matching can be off by one shade. | Map to LEGO colour IDs before child-facing use. |
| `data/ontology/part-image-candidates.json` has no substitutes field. | Substitutes are not machine-readable yet. | Add a `substitutes` relation with `function_preserving` / `approximating` / `representation_only`. |
| Rights: LEGO material is non-commercial home use only. | PDFs/page images cannot be redistributed. | Keep files local; do not commit PDFs; link to the source page instead. |
| T-041 / #41 and T-024 / #24 are still open; no runtime app exists. | This dossier is plan-only input. | Feed the priority matrix into #94 (inventory/eligibility gate) and #93 (evidence contract). |

---

## Appendix A — full main↔supplement table (55 shared + 2 main-only anchors)

Sorted by main quantity, then part number. `—` means not in that parent set.

| Part | Name | Main qty | 45345 | 45401 |
|---|---|---:|---:|---:|
| 3001 | Brick 2 × 4 | 50 | — | — |
| 3010 | Brick 1 × 4 | 28 | 5 | 2 |
| 3004 | Brick 1 × 2 | 27 | 6 | — |
| 3003 | Brick 2 × 2 | 22 | — | — |
| 61332 | Technic pin with friction, stop | 20 | 28 | — |
| 14704 | Plate 1 × 2 centre side towball socket | 13 | 5 | — |
| 3020 | Plate 2 × 4 | 13 | — | 2 |
| 3023 | Plate 1 × 2 | 13 | — | 6 |
| 32803 | Brick curved inverted 2 × 2 × 2/3 | 12 | — | 4 |
| 3623 | Plate 1 × 3 | 10 | — | 6 |
| 3022 | Plate 2 × 2 | 10 | — | 2 |
| 3069b | Tile 1 × 2 with groove | 9 | 6 | 4 |
| 65826 | Technic pin 1/2 with anti-stud | 8 | 28 | — |
| 93273 | Brick curved 4 × 1 double | 8 | 3 | 2 |
| 87087 | Brick 1 × 1 with side stud | 7 | 6 | — |
| 2456 | Brick 2 × 6 | 6 | — | 2 |
| 3245c | Brick 1 × 2 × 2 with inside stud | 6 | — | 2 |
| 3673 | Technic pin without friction | 6 | — | 24 |
| 15573 | Jumper plate 1 × 2 | 6 | — | 6 |
| 3749 | Technic axle pin without friction | 6 | — | 8 |
| 6141 | Round plate 1 × 1 | 5 | — | 6 |
| 18653 | Curved 1 × 3 × 2 inverted inside bow | 5 | 5 | — |
| 60474 | Round 4 × 4 plate with pin hole | 5 | 3 | — |
| 4162 | Tile 1 × 8 | 4 | 5 | — |
| 4286 | Slope 33° 3 × 1 | 4 | 6 | — |
| 3040b | Slope 45° 2 × 1 with bottom pin | 4 | 6 | — |
| 3021 | Plate 2 × 3 | 4 | — | 4 |
| 91405 | Plate 16 × 16 | 3 | 2 | — |
| 41539 | Plate 8 × 8 | 3 | 2 | — |
| 3941 | Round brick 2 × 2 with axle hole | 3 | 15 | 4 |
| 18575 | Gear 20 tooth double bevel | 3 | — | 3 |
| 32270 | Gear 12 tooth double bevel | 3 | — | 3 |
| 3701 | Technic brick 1 × 4 [3 holes] | 2 | 5 | 4 |
| 2431 | Tile 1 × 4 | 2 | 5 | 2 |
| 3706 | Technic axle 6 | 2 | 3 | — |
| 15535 | Round tile 2 × 2 with hole | 2 | 6 | 4 |
| 3705 | Technic axle 4 | 2 | 3 | — |
| 3700 | Technic brick 1 × 2 [1 hole] | 2 | 6 | 4 |
| 3707 | Technic axle 8 | 2 | 3 | 5 |
| 49153 | Tile 2 × 2 with top pin | 2 | 6 | 8 |
| 39793 | Technic connector beam 3 × 3 | 2 | 2 | — |
| 59443 | Technic axle connector smooth | 2 | 4 | 4 |
| 14417 | Plate 1 × 2 centre side towball | 2 | 5 | — |
| 3713 | Technic bush | 2 | 8 | 12 |
| 92438 | Plate 8 × 16 | 2 | 2 | 2 |
| 3743 | Technic gear rack 1 × 4 | 2 | — | 10 |
| 3894 | Technic brick 1 × 6 [5 holes] | 2 | — | 4 |
| 3035 | Plate 4 × 8 | 2 | — | 4 |
| 3678b | Slope 65° 2 × 2 × 2 | 2 | — | 4 |
| 4519 | Technic axle 3 | 1 | 4 | 8 |
| 65249 | Technic axle pin 3L (2L axle) | 1 | 12 | — |
| 30162 | Binoculars | 1 | 1 | — |
| 33320 | Frog | 1 | 2 | — |
| 3626cpr0752 | Minifig head, freckles | 1 | 1 | — |
| 30089b | Camera handheld | 1 | 1 | — |
| 41879a | Legs short | 3 | 1 | — |
| 87990 | Hair ponytail and swept fringe | 1 | — | 1 |

**Note:** 3001 and 3003 are in the main build but not in either parent set, so they have no supplement column. They are still P1 baseline parts and the most important substitute anchors. 3623 *is* in BricQ 45401 (qty 6) and is listed above.

---

## Appendix B — supplement-only inventory, grouped

### B.1 SPIKE Essential 45345 — supplement-only, quantity ≥ 3

| Qty | Part | Name | Category |
|---:|---|---|---|
| 15 | 39789 | Brick 2 × 4 with 3 axle holes | Bricks Special |
| 14 | 87079 | Tile 2 × 4 with groove | Tiles |
| 8 | 3942c | Cone 2 × 2 × 2 open stud | Bricks Round and Cones |
| 8 | 32062 | Technic axle 2 notched | Technic Axles |
| 6 | 15068 | Curved 2 × 2 × 2/3 | Bricks Curved |
| 6 | 32530 | Technic pin connector plate 1 × 2 × 1 2/3 | Technic Connectors |
| 6 | 59900 | Cone 1 × 1 top groove | Bricks Round and Cones |
| 6 | 2654 | Round 2 × 2 plate, boat stud | Plates Round Curved |
| 6 | 32064a | Technic brick 1 × 2 with axle hole | Technic Bricks |
| 6 | 44865 | Brick 1 × 2 with pin | Bricks Special |
| 5 | 45590 | Technic axle connector double flexible | Technic Connectors |
| 5 | 3738 | Technic plate 2 × 8 [7 holes] | Plates Special |
| 5 | 42022 | Curved 6 × 1 | Bricks Curved |
| 5 | 30145 | Brick 2 × 2 × 3 | Bricks |
| 5 | 54821 | Zamor sphere / ball | Projectiles |
| 5 | 3039 | Slope 45° 2 × 2 | Bricks Sloped |
| 5 | 3298 | Slope 33° 3 × 2 | Bricks Sloped |
| 5 | 32001 | Technic plate 2 × 6 [5 holes] | Plates Special |
| 5 | 3702 | Technic brick 1 × 8 [7 holes] | Technic Bricks |
| 5 | 3709 | Technic plate 2 × 4 [3 holes] | Plates Special |
| 4 | 15279 | Grass stem with bar hole | Plants & Trees |
| 4 | 32606 | Flower, 7 thick petals | Plants & Trees |
| 4 | 4079b | Seat / chair 2 × 2 | Transportation |
| 4 | 95347 | Support 2 × 2 × 10 girder | Supports |
| 4 | 85546 | Rubber belt large (33 mm) | String/Bands |
| 4 | 48092 | Round corner 4 × 4 macaroni | Bricks Round |
| 4 | 2815 | Wedge belt wheel tyre | Wheels and Tyres |
| 4 | 24314c01 | Wheelchair wheel | Wheels and Tyres |
| 4 | 30385 | Rock crystal 5 point | Rock |
| 4 | 35394 | Dish 4 × 4 inverted | Plates Round |
| 4 | 14769pr1116 | Eye-print round tile 2 × 2 | Tiles Round |
| 4 | 98138pr0008 | Eye-print round tile 1 × 1 | Tiles Round |
| 4 | 65834pat0002 | Wheel 43 × 14 | Wheels and Tyres |
| 4 | 4185 | Wedge belt wheel (pulley) | Wheels and Tyres |
| 4 | 32013 | Angled connector #1 | Technic Connectors |
| 3 | 32524 | Beam 1 × 7 thick | Technic Beams |
| 3 | 32526 | Beam 3 × 5 L-shape | Technic Beams |
| 3 | 6629 | Beam 1 × 9 bent (6–4) | Technic Beams |
| 3 | 44294 | Technic axle 7 | Technic Axles |

### B.2 BricQ Motion Essential 45401 — supplement-only, notable

| Qty | Part | Name | Category |
|---:|---|---|---|
| 10 | 39789 | Brick 2 × 4 with 3 axle holes | Bricks Special |
| 10 | 27448 | Turntable 2 × 2 female | Hinges/Arms |
| 8 | 3738 | Technic plate 2 × 8 [7 holes] | Plates Special |
| 8 | 3709 | Technic plate 2 × 4 [3 holes] | Plates Special |
| 8 | 32062 | Technic axle 2 notched | Technic Axles |
| 6 | 39888 | Technic pin long without friction | Technic Pins |
| 6 | 65304 | Technic pin long with friction and stop | Technic Pins |
| 6 | 3703 | Technic brick 1 × 16 [15 holes] | Technic Bricks |
| 6 | 3702 | Technic brick 1 × 8 [7 holes] | Technic Bricks |
| 5 | 56898 | Tyre 43.2 × 14 offset tread | Wheels and Tyres |
| 5 | 92409 | Tyre 17.5 × 6 staggered | Wheels and Tyres |
| 5 | 92402 | Tyre 30.4 × 14 offset tread | Wheels and Tyres |
| 5 | 13971 | Wheel 18 × 8 | Wheels and Tyres |
| 5 | 3708 | Technic axle 12 | Technic Axles |
| 5 | 55981 | Wheel 18 × 14 | Wheels and Tyres |
| 5 | 60485 | Technic axle 9 | Technic Axles |
| 5 | 35443 | 4 × 4 splat gear, 10 teeth | Plates Special |
| 5 | 32073 | Technic axle 5 | Technic Axles |
| 5 | 42610 | Wheel 11 × 8 | Wheels and Tyres |
| 5 | 32014 | Angled connector #6 – 90° | Technic Connectors |
| 5 | 6232 | Brick 2 × 2 with pin and axle hole | Bricks Special |
| 5 | 56904 | Wheel 30 × 14 | Wheels and Tyres |
| 5 | 61485 | Turntable 4 × 4 square, locking | Hinges/Arms |
| 4 | 50451 | Technic axle 16 | Technic Axles |
| 4 | 32524 | Beam 1 × 7 thick | Technic Beams |
| 4 | 62462 | Pin connector round (slotted) | Technic Connectors |
| 4 | 32064a | Technic brick 1 × 2 with axle hole | Technic Bricks |
| 4 | 32001 | Technic plate 2 × 6 [5 holes] | Plates Special |
| 4 | 4032a | Round plate 2 × 2 with axle hole | Plates Round |
| 3 | 14226c41 | String with end studs 41L | String/Bands |
| 3 | 32498 | Gear 36 tooth double bevel | Technic Gears |
| 3 | 32034 | Angled connector #2 – 180° | Technic Connectors |
| 3 | 32531 | Technic brick 4 × 6 with 2 × 4 opening | Technic Bricks |
| 3 | 35442 | 2 × 2 splat gear, 6 teeth | Plates Special |
| 3 | 46372 | Gear 28 tooth double bevel | Technic Gears |
| 3 | 61408 | Beam 3 × 0.5 liftarm with boss | Technic Beams Special |
| 3 | 89953c01 | Shock absorber 6.5L | Technic Suspension |
| 2 | 20953 | Round 2 × 2 sphere with stud | Bricks Round |
| 2 | 3895 | Technic brick 1 × 12 [11 holes] | Technic Bricks |
| 2 | 32530 | Pin connector plate 1 × 2 × 1 2/3 | Technic Connectors |
| 2 | 48267 | Technic tooth 1 × 3 with axle hole | Technic Special |
| 2 | 91176 | Support 2 × 2 × 13 with 5 holes | Supports |
| 2 | 32316 | Beam 1 × 5 thick | Technic Beams |
| 2 | 60484 | Beam 3 × 3 T-shape thick | Technic Beams |
| 2 | 35446 | 6 × 6 splat gear, 14 teeth | Plates Special |
| 2 | 32526 | Beam 3 × 5 L-shape thick | Technic Beams |
| 2 | 3464 | Wheel centre small with stub axles (pulley) | Wheels and Tyres |
| 2 | 2655 | Wheel holder plate round 2 × 2 with clips | Transportation |
| 2 | 6249 | Brick 2 × 4 with pins | Bricks Special |
| 2 | 30000 | Brick 2 × 2 with 2 pins and axle hole | Bricks Special |
| 2 | 29685pr0001 | Rabbit / bunny | Animals |
| 2 | 24087 | Ruffled ballerina tutu | Minifig Hipwear |
| 2 | 32184 | Perpendicular connector 3L | Technic Connectors |

### B.3 Electronics (both sets)

| Part | Name | 45345 | 45401 |
|---|---|---:|---:|
| 67351 | SPIKE 2-port small hub | 1 | — |
| 100885 | Hub, No. 12 | — | 1 |
| 68488 | Small angular SPIKE motor | 2 | 2 |
| 37308 | SPIKE colour sensor | 1 | 1 |
| 47592 | SPIKE 3 × 3 colour matrix light | — | 2 |
| 66757 | Rechargeable battery for small hub | — | 1 |
| 39881 | SPIKE USB cable | — | 1 |

---

## Appendix C — source-file pointers

These are local working files. Do not commit the PDFs or page images.

- Main inventory: `data/media/build/parts/_manifest.json`
- Main printed inventory: `docs/source/First-Inspires/First-Inspires/Session Material/LEGO-part-inventory.csv`
- Main vocabulary: `data/media/build/parts/_vocabulary.seed.json`
- Main part candidates: `data/ontology/part-image-candidates.json`
- Supplement annotations: `data/ontology/supplement-build-annotations.json`
- Build text (local, not committed): `docs/source/First-Inspires/First-Inspires/Session Material/bioglow-building-instrction-Text-2.pdf`
- Parent set inventories: `C:\Users\temi_\AppData\Local\Temp\opencode\t041-wayfinder\inv-45345-1.csv`, `inv-45401-1.csv`
- Rebrickable bulk data: `elements.csv.gz`, `parts.csv.gz`, `colors.csv.gz`, `part_categories.csv.gz`
- Page montages: `C:\Users\temi_\AppData\Local\Temp\opencode\t041-wayfinder\partsheets\ELR-060-pages1.png` … `ELR-068-pages1.png`
- Filtered lesson set: `docs/research/2026-12-06-lego-education-grades-2-5-filtered-set.md`
- Lesson research report: `docs/research/2026-12-06-lego-education-grades-2-5-instruction-materials.md`
