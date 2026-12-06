# Complementary Unit Image Coverage and Recovery Gaps

- **Date:** 2026-12-05
- **Status:** Research note only; does not change approvals, review evidence, rights, or source artifacts.
- **Scope:** All 63 complementary semantic units in families `XLR-001`–`XLR-006`, their nine registered snapshots, page/image annotation coverage, and existing local cache evidence.
- **Rights boundary:** T-081 authorizes retrieval indexing only. Rights remain `pending`, redistribution is `not_allowed`, and adaptation is `permission_required`. The 48 visual descriptions and 103 regions remain `needs_review`. No public, course, family, or child-facing image use is authorized.

## Method and limits

Read the committed complementary source register, semantic-unit registry, page-annotation artifact, T-078/T-081 closeout records, and the Session 7 spot-check manifest. Summarized the 141 page layers, 161 raster-asset records, 48 descriptions, and 103 regions by snapshot and page. In the existing private cache at `C:/Users/temi_/AppData/Local/Temp/opencode/boboalego-snapshots/`, the source response files `rainforest.bin`, `wwf-guide.bin`, `pbs.bin`, `exploratorium.bin`, `exploratorium-snacks.bin`, `btc.bin`, `btc-courses.bin`, `iop.bin`, and `iop-pdf.bin` hash-match their registered snapshot content hashes. Inspected cached HTML markup in that same directory for media-reference counts only; no network requests were made and no image/media bytes were extracted during the audit. A follow-up local-only reconciliation of XLR-005-S002 is recorded below.

At audit time the checkout had no `data/cache/complementary/` page-render or asset files. The prepared `btc-courses.pdf` SHA-256 (`898cc629…`) differed from the annotation-recorded prepared-PDF hash (`44603ab7…`). Follow-up reused the local, hash-verified `btc-courses.bin`, copied the already-prepared PDF into the ignored complementary cache, and rebuilt only XLR-005-S002 annotation records without network access. The annotation now records prepared-PDF hash `898cc629…`; the regenerated p002 page image hash `ffcf41fa…` matches the existing Session 7 U002 PNG exactly. Other snapshot records were preserved.

The unit registry generally records a title locator, not a page/slide locator. Therefore the matrix distinguishes directly verified page evidence from likely downstream needs inferred from the unit title/material or the matching titled locator in the first-batch source review. It does not claim that every image described on an index page belongs to a particular unit.

## Coverage baseline

| Family | Units | Registered snapshot format(s) | Snapshot page/image annotation coverage |
|---|---:|---|---|
| `XLR-001` Rainforest Alliance | 6 | `XLR-001-S001` HTML | 7 pages; 18 raster assets; 6 descriptions; 18 regions |
| `XLR-002` WWF Wild Classroom | 17 | `XLR-002-S001` PDF | 52 pages; 71 raster assets; 19 descriptions; 20 regions |
| `XLR-003` PBS Design Squad | 10 | `XLR-003-S001` HTML | 2 pages; 5 raster assets; 1 description; 5 regions |
| `XLR-004` Exploratorium | 12 | `XLR-004-S001` HTML; `XLR-004-S002` HTML | 5 + 6 pages; 12 + 17 raster assets; 3 + 3 descriptions; 13 + 16 regions |
| `XLR-005` LEGO Build the Change | 7 | `XLR-005-S001` HTML; `XLR-005-S002` HTML | 5 + 5 pages; **0 + 0 raster assets**; 1 + 2 descriptions; 1 + 3 regions |
| `XLR-006` Institute of Play | 11 | `XLR-006-S001` HTML; `XLR-006-S002` PDF | 7 + 52 pages; 22 + 16 raster assets; 5 + 8 descriptions; 11 + 16 regions |

These are snapshot/index-layer counts, not counts of all images on every linked activity page. The T-078 filter only indexes visible raster images at least 80×60 px and 0.5% of page area; vector art, CSS backgrounds, lazy-loaded media, and smaller images can remain visible only in the page render. Annotation metadata reports 140 native-text layers, no OCR layers, and one explicitly omitted blank print page (`XLR-004-S002#p006`).

## Actionable matrix by source family and unit

“Image need” is a downstream planning judgment, not a visual approval. Unit IDs and titles are verified in `data/ontology/complementary-semantic-units.json`; snapshot/page evidence is in `data/ontology/complementary-page-annotations.json`.

| Family / units | Verified page evidence | Likely image need and gap | Safe next step |
|---|---|---|---|
| **XLR-001 — U001–U006** (six rainforest lessons) | `XLR-001-S001#p001`–`#p006` each has a description. Page descriptions cover lesson-card photos of animals, fruit, rainforest/farming, people, planting, and protection; 18 raster records span pages 1–6. | **High** for U001/U004 animal and rainforest-layer explanation; **medium–high** for U002/U003/U005/U006 fruit, people, farming, and protection. These are visually rich lesson topics, but the captured source is a curriculum landing page, not the underlying lesson worksheets or full teaching materials. Exact unit-to-photo/page links are not encoded. | If a particular lesson image is needed, first add a precise source locator through a separate reviewed step. Do not treat landing-page photos as the lesson’s approved instructional visuals. |
| **XLR-002 — U001–U017** (WWF guide, activities, species cards) | `XLR-002-S001` is the 52-page PDF. There are 71 raster asset records; descriptions include a tiger-population chart (`#p021`), species/habitat photographs (`#p003`, `#p007`, `#p015`, `#p022`–`#p024`, `#p028`–`#p029`, etc.), and activity openers (`#p011`, `#p017`, `#p035`, `#p045`, `#p047`, `#p049`). | **High** for U008 (adaptation presentation/ID game), U017 (species cards), U011 (species data/graphing), U013 (biomimicry), U004 (escape-room clues), and U012/U015 (biodiversity observation/data). **Medium** for discussion/report units where the visual may be supportive rather than necessary. Although the PDF has substantial raster coverage, descriptions cover only 19 of 52 pages; current cache image files are not present in this checkout. Unit records do not map those titles to exact PDF pages. | Resolve the title-to-page mapping before selecting any specific image. For card/chart/worksheet-dependent units, use only a rights-cleared source locator and an owner-reviewed page-layer reference; do not copy the full PDF page into a retrieval chunk. |
| **XLR-003 — U001–U010** (PBS build challenges) | `XLR-003-S001` is a two-page HTML print snapshot. Page 1 has five raster assets and one description of the Design Squad banner/navigation tiles (`#p001`); page 2 has no recorded raster assets. | **High** across U001–U010: Watercraft, Paper Table, Zip Line, Paddle Power, Helping Hand, Kinetic Sculpture, High Rise, Rubber Band Car, Pop Fly, and Hidden Alarm are build challenges whose construction/result is likely easier to interpret with a diagram or example. **Verified gap:** the registered snapshot is a landing page, not the challenge sheets; its five images are navigation tiles, not verified challenge-step diagrams. | Treat the unit text as the current evidence. If a challenge illustration is necessary, the individual challenge sheet must be identified and reviewed as a new, rights-governed source; do not infer that the landing-page tile illustrates a build. |
| **XLR-004 — U001–U006** (Tinkering) | `XLR-004-S001#p001`–`#p003` describe the landing-page hero and project thumbnails; 12 raster records cover pages 2–3. | **High** for U001 Cardboard Automata, U002 Creature Construction, U004 Balancing Sculptures, U005 Chain Reaction, and U006 Circuit Boards; **medium–high** for U003 Shadow Skyline. The units are hands-on and mechanism/shape-based, but only the project index is snapshotted. | Use the annotated index page to locate candidate projects only. Any mechanism or instruction image needs a precise project-page locator and separate rights/review treatment. |
| **XLR-004 — U007–U012** (Science Snacks) | `XLR-004-S002#p001`–`#p003` describe the index tiles/grid and an activity page; 17 raster records cover pages 1–4. `#p006` is the blank page explicitly omitted. | **High** for U008 See Inside a Seed, U009 Secret Bells, U010 Rainstick, U011 Parachute Plummet, and U012 Balancing Ball; **medium–high** for U007 Outdoor Shadows. The source ideas are phenomenon-led and benefit from visual setup/results, but snapshot evidence is an index, not all six referenced Snack instructions. | Map each Snack title to its source page before visual selection. Keep the blank page omission; do not create an image for it. |
| **XLR-005 — U001–U007** (Build the Change) | `XLR-005-S001#p001` describes a hero image of children building. `XLR-005-S002#p001` describes a Playful Cities thumbnail; `#p002` describes circular thumbnails for Designing Places for People and Playful Schools. Both snapshots have five page layers each but **zero separately indexed raster assets**. | **High** for U001–U007 as design/build challenges; especially U002 (built-space cards, characters, accessibility) and U005/U006 (biodiversity/climate and dinosaur case studies). The index pages show images, while asset extraction found none: a clear example of page-visible content without separately addressable image assets. Cached HTML markup also contains many image references, but these counts include site-wide elements and do not establish which media belong to a unit. | The Session 7 report’s page-2 PNG at `data/media/spot-checks/session-7/xlr-005-s002-page-02-designing-places-for-people.png` (U002) is now hash-aligned with `XLR-005-S002#p002`. The prepared-PDF hash is `898cc629…`; the page-image hash is `ffcf41fa…`. The page layer and its descriptions/regions remain `needs_review`; rights and redistribution remain pending/not allowed. |
| **XLR-006 — U001–U010** (Institute of Play Q Design Pack) | `XLR-006-S002` is a 52-page PDF with 16 raster records and 8 descriptions on pages 3, 5, 6, 17, 18, 44, 45, and 48. Most recorded descriptions are classroom/game photographs. `XLR-006-S001` is a 7-page resource page with 22 assets, 5 descriptions, including the Q Design Pack cover (`#p007`). | **High** for U003 Six Parts of a Game, U004 Game Design Process, U005 Process Organizer, U006 Game Idea Generator, U007 Parts of a Game Template, U008 Playtest Guide, U009 Roll-Out Checklist, and U010 Reflection/Observation templates: diagrams and printable forms may be more useful than the photo assets currently described. Matching-title locators in the first-batch review point to pp.12, 19–21, 23–24, 27, 29–32, 34, and 36–46 respectively; the unit registry itself does not store those page numbers. **Lower** image dependency for U001–U002 and U011 (principles/framework text). | Create a reviewed title-to-page map, then compare the page render—not only the raster-asset list—to the diagram/template content. A vector/text-built diagram may be visible on a page layer but absent as an extracted raster asset. |

## Embedded, linked, and page-only image cases

1. **Confirmed page-visible / no separate asset records:** both LEGO snapshots have visible image descriptions but zero image-asset records. The committed HTML print page is the available evidence layer; a missing raster asset does not mean the page was blank.
2. **Documented extraction limitation:** spec `docs/spec/0017a-complementary-source-visual-annotations.md` §6 says lazy HTML images and CSS backgrounds may render on the page without becoming separate raster assets. Its §3 filter also excludes small images. Thus page-render absence from the asset table is not proof of absent source media.
3. **Static cached markup confirms linked/embedded forms exist:** locally cached HTML for PBS and Exploratorium contains inline SVG; LEGO pages contain image references; Institute of Play includes data-URI placeholders and linked cover images. These are markup observations only. No target was fetched and no image bytes were extracted. The counts include site chrome/placeholders, so they cannot be equated with unique unit images.
4. **PDFs:** WWF and Institute of Play are the two PDF snapshots. Raster-asset counts do not guarantee coverage of vector illustrations, charts, or page-native shapes. The PDF page layer remains the visual source of truth as specified in 0017A.
5. **PPTX:** none of the nine registered XLR snapshots has `media_type=application/vnd.openxmlformats-officedocument.presentationml.presentation`; XLR sources here are HTML or PDF. Some HTML unit descriptions mention presentations/videos, but no linked unit PPTX is part of the nine-snapshot page-annotation set. The Session 7 embedded-SVG finding is therefore a useful warning, not a confirmed XLR PPTX defect.
6. **XLR-005 page-render reconciliation (resolved for the current private render):** the verified source response `btc-courses.bin` matches the registered HTML snapshot hash. The current local prepared PDF is now recorded by hash in the annotation artifact, and its p002 render hash matches the Session 7 U002 PNG. This refreshes only derived XLR-005-S002 annotation records; it does not approve their visual descriptions or authorize redistribution.

## Verified facts vs. inferences

**Verified from local artifacts**

- `XLR-001`–`XLR-006` contain 63 units, distributed 6/17/10/12/7/11; nine snapshots are registered.
- All nine snapshots are `metadata_only`; the source register keeps rights `pending`, `redistribution=not_allowed`, and adaptation `permission_required`.
- T-081 approved the explicit families/snapshots/units for retrieval only and left page layers, assets, descriptions, regions, inference review, and visual review untouched.
- The annotation artifact records 141 pages, 161 raster assets, 48 `needs_review` descriptions, 103 `needs_review` regions, and the blank-page omission.
- No XLR PPTX snapshot is registered. The XLR-005-S002 page-2 spot-check PNG now matches the refreshed annotation page-layer hash; that layer remains `needs_review`.

**Inferences requiring later review**

- The unit groups labelled high image need are likely to benefit from visuals because their titles describe species identification, visual cards, build geometry, mechanisms, diagrams, templates, or observed phenomena.
- Sparse raster asset coverage may reflect vector/page-native drawing, filtering thresholds, or source links outside the registered snapshot. Per-unit source-page review is needed to tell which.
- HTML `<img>`/SVG/CSS references show potential media locations, not confirmed image availability, stable licensing, suitability, or an approved unit relationship.

## Safe next steps

1. Keep all current rights and visual states unchanged. Retrieval approval is not visual approval or redistribution permission.
2. Resolve unit-to-page/slide locators for the high-need units before requesting any image, especially PBS challenges, Exploratorium project/snack instructions, and Institute of Play templates.
3. Keep the regenerated XLR-005-S002 page render private and `needs_review`. For other snapshots, regenerate private page layers only from hash-verified source snapshots and record the actual prepared-PDF/render hashes. Rights approval is still required before redistribution or release.
4. For authorized HTML pages, compare the rendered page against asset records; retain the page render as the authoritative private visual layer where lazy-loaded, background, or vector content lacks a separate raster record. Do not fetch linked media as part of this research note.
5. If a linked presentation or activity guide becomes necessary, treat it as a separate source/snapshot with its own rights and review evidence; do not infer that a landing-page snapshot covers its slides or embedded SVG.
6. Keep any recovered render/crop in the ignored private cache with stable source/snapshot/page locators and hashes. Do not commit additional source assets, place them in retrieval chunks, or redistribute them.

## Primary local citations

- `data/ontology/complementary-learning-source-register.json` — nine `snapshot_id` records and formats; six `source_families`, rights, redistribution, adaptation, and storage.
- `data/ontology/complementary-semantic-units.json` — `coverage` counts and all 63 `unit_id`/title/locator records.
- `data/ontology/complementary-page-annotations.json` — `snapshots`, `layers`, `assets`, `descriptions`, `regions`, `summary`; record selectors are cited inline above.
- `docs/tickets/T-078-complementary-page-text-image-and-visual-annotations.md` — annotation scope and closeout counts.
- `docs/spec/0017a-complementary-source-visual-annotations.md` — §3 asset criteria, §6 HTML limitation, §7 populated coverage.
- `docs/tickets/T-081-index-approved-supplemental-units.md` — retrieval-only approval and unchanged visual/release boundaries.
- `docs/research/2026-12-05-complementary-unit-retrieval-and-review-spec-input.md` — §§2–3 rights, review state, and retrieval/release separation.
- `docs/research/2026-12-05-first-batch-source-review.md` — §8.2 matching Institute of Play title locators and unit descriptions.
- `data/media/spot-checks/session-7/README.md` and `manifest.json` — local XLR-005-S002 page-2 spot-check provenance and Session 7 SVG precedent.
