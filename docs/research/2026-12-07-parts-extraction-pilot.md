# Parts-extraction pilot — five builds

- **Date:** 2026-12-07
- **Status:** research pilot, `needs_review: true`; candidate BOMs only, not approved inventories.
- **Rights:** local, private, non-commercial research. Do not commit the source PDFs or page images. Catalogue data is cached locally outside git.

## 1. What this pilot tested

The image-only building instructions do not label parts. This pilot tested whether online set inventories, combined with the visible callout counts and piece shapes, can produce a usable **candidate BOM** for one build from each set family in the 38-build target.

The output is deliberately graded: `exact`, `probable`, `uncertain`, `unresolved`. It is not an official BOM.

## 2. Data fetched and cached

| Source | Use | Local cache |
|---|---|---|
| Rebrickable bulk downloads | Set inventories, parts, colours, categories, element IDs | `inventories.csv.gz`, `inventory_parts.csv.gz`, `parts.csv.gz`, `colors.csv.gz`, `part_categories.csv.gz`, `elements.csv.gz` |
| Rebrickable set inventories | 9656-1, 9689-1, 45300-1, 45345-1, 45401-1 | `inv-{set}-rebrickable.csv` |
| Brickset inventory page for 9689-1 | Cross-check of the Simple Machines set | Web page checked 2026-12-07 |
| Official 45300 parts list | Cross-check of the WeDo set | Web page checked 2026-12-07 |

All catalogue files stay in the local temp cache, not in the repository.

## 3. Method

1. Identify the set for the build from the BI branding and the model style.
2. Pull the set inventory and treat it as the closed candidate universe.
3. Read each page image and match the callout by shape, colour, stud count, holes and axles.
4. Cross-check against the official parts list where the render and the inventory disagree.
5. Record every match as `exact`, `probable`, `uncertain` or `unresolved`; never silently assert a part number.

## 4. Main findings

1. **The Simple Machines builds are 9689.** The Catapult, Crazy Floors and Go-Cart use red Technic bricks and green plates. 9689-1 is the 2009 Simple Machines Set (204 parts); 9686-1 is the blue/white Simple and Motorized Mechanisms Base Set (409 parts). The dossier names the Simple Machines family but does not pin the set number; the correct number is 9689.
2. **The Cooling Fan blades are 2 x 8 green Technic plates (3738), not 1 x 6 plates.** Zooming the page image shows two rows of studs. The official 45300 parts list confirms 2x 3738 Bright Green. The companion guide has been corrected.
3. **The Literary Randomizer BOM needs several corrections.** 45345 has no 3001 Magenta, no 6541, no 65353, no 56898. The correct candidates are 3701 Magenta, 87087 Red, 24312 wheelchair, and 2496/65834pat0002 wheels. The light matrix 47592 is confirmed in 45345, and the wand is 6124.
4. **The Weightlifter maps well to 45401 for structure and wheels, but not for every colour.** The base is 2x 92438 White 8 x 16; the barbell is 4x 56898 tyres on 4x 56904 white hubs. Several yellow/green pieces are Lime in the inventory, and the red sphere is unresolved.
5. **The Catapult still has genuine unresolved pieces.** 9689 has no black 2 x 4 brick, no yellow 1 x 2 slope and no white 2 x 3 plate. These are either from another set, misread at BI resolution, or missing from the inventory.

## 5. Candidate BOMs

### Car Launcher — 9656-1 Early Simple Machines Set (DUPLO)

Candidate rows: **15**. Confidence mix: `exact` 7, `probable` 8.

| Page | Qty | Visual piece | Candidate | Confidence | Note |
|---|---:|---|---|---|---|
| 2 | 1 | large green baseplate | 4196 Duplo Plate 6 x 12 (Bright Green) | exact | Only green baseplate in the set. |
| 2 | 2 | red 2 x 2 bricks | 3437 Duplo Brick 2 x 2 (Red) | exact | Step 1; more may be used in the towers. |
| 2 | 2 | yellow 2 x 2 bricks | 3437 Duplo Brick 2 x 2 (Yellow) | exact | Launcher towers. |
| 2 | 1 | green 2 x 2 brick | 3437 Duplo Brick 2 x 2 (Green) | exact | Left tower top. |
| 2 | 2 | red 2 x 4 bricks | 3011 Duplo Brick 2 x 4 (Red) | probable | Tower and car body; count is visual. |
| 2 | 2 | yellow 2 x 4 bricks | 3011 Duplo Brick 2 x 4 (Yellow) | probable | Tower and car body; count is visual. |
| 2 | 2 | green 2 x 4 bricks | 3011 Duplo Brick 2 x 4 (Green) | probable | Left tower; count is visual. |
| 2 | 2 | yellow pulley wheels | 6527 Duplo Technic Wedge Belt Wheel (Yellow) | exact | 15 in the set; the launcher wheels. |
| 2 | 1 | long green axle | 6521 Duplo Technic Axle 8 (Green) | probable | Left launcher tower. |
| 2 | 1 | gray axle | 6522 Duplo Technic Axle 6 (Light Bluish Gray) | probable | Right launcher tower. |
| 2 | 2 | red technic bricks with holes | 6517 Duplo Technic Brick 2 x 4 with 3 Holes (Red) | probable | Tower bases. |
| 2 | 1 | red car body | 4199 Duplo Brick 2 x 8 (Red) | probable | Car chassis; may combine 3011/2302. |
| 2 | 1 | yellow spoiler | 3011 Duplo Brick 2 x 4 (Yellow) | probable | Rear spoiler. |
| 2 | 4 | black tyres | 6292 Duplo Toolo Tyre / Tire (Black) | exact | Only black tyre in the set. |
| 2 | 2 | DUPLO figures | 47511pr0006 + 47510pr0002 Duplo child figures (multi) | exact | Two figures in the set. |

### Catapult — 9689-1 Simple Machines Set

Candidate rows: **20**. Confidence mix: `exact` 10, `probable` 8, `uncertain` 1, `unresolved` 1.

| Page | Qty | Visual piece | Candidate | Confidence | Note |
|---|---:|---|---|---|---|
| 2 | 2 | long red technic beam | 3702 or 3703 Technic Brick 1 x 8 or 1 x 16 (Bright Red) | probable | Length ambiguous; set has 4x 3702 and 6x 3703. |
| 3 | 2 | red 1 x 2 technic brick | 3700 Technic Brick 1 x 2 [1 Pin Hole] (Bright Red) | exact | Set has 4. |
| 3 | 2 | red 1 x 4 technic brick | 3701 Technic Brick 1 x 4 [3 Pin Holes] (Bright Red) | exact | Set has 4. |
| 5 | 2 | red 1 x 6 technic brick | 3894 Technic Brick 1 x 6 [5 Pin Holes] (Bright Red) | exact | Set has 4. |
| 3 | 2 | green 2 x 4 plate | 3020 Plate 2 x 4 (Dark Green) | exact | Set has 4. |
| 3 | 2 | green 2 x 2 plate | 3022 Plate 2 x 2 (Dark Green) | exact | Set has 4. |
| 3 | 1 | black 2 x 4 brick | No matching 3001 Black | unresolved | 9689 has 3001 Bright Red only; black brick may come from another set or be a render issue. |
| 4 | 2 | yellow 1 x 2 slope | 3069 or 2431 Tile 1 x 2 or Tile 1 x 4 (Bright Yellow) | uncertain | 9689 has no yellow 1 x 2 slope; the yellow caps may be tiles. |
| 5 | 4 | black friction pins | 2780 Connector Peg with Friction (Black) | exact | Set has 16. |
| 7 | 4 | light gray pins | 3673 Technic Pin without Friction (Light Bluish Gray) | probable | Set has 10. |
| 7 | 4 | yellow wheel centres | 31493 Brick 1 x 2 with Cross Hole (Bright Yellow) | probable | The yellow hub of each pulley wheel. |
| 7 | 4 | gray pulleys | 4185 Technic Wedge Belt Wheel (Light Bluish Gray) | probable | Set has 4; image rim reads yellow but inventory is light gray. |
| 7 | 4 | black tyres | 2815 Tyre for Wedge Belt Wheel (Black) | exact | Set has 4. |
| 7 | 2 | long black axles | 3707 or 3737 Technic Axle 8 or 10 (Black) | probable | Set has 2 of each. |
| 5 | 16 | light gray bushes | 3713 Technic Bush (Light Bluish Gray) | exact | Set has 16. |
| 9 | 16 | yellow half-bushes | 42136 or 32123b 1/2 Bush (Bright Yellow) | exact | Set has 16. |
| 4 | 2 | red 2 x 4 bricks | 3001 Brick 2 x 4 (Bright Red) | exact | Set has 2. |
| 13 | 2 | white plates | 3023 or 3710 Plate 1 x 2 or 1 x 4 (White) | probable | 9689 has no white 2 x 3 plate; the cup is built from 1-wide plates. |
| 16 | 1 | yellow rubber band | 85546 V-Belt 33 mm (Bright Yellow) | probable | Set has 2. |
| 16 | 1 | red rubber band | 85544 V-Belt 24 mm (Bright Red) | probable | Set has 2. |

### Cooling Fan — 45300-1 WeDo 2.0 Core Set

Candidate rows: **7**. Confidence mix: `exact` 5, `n/a` 1, `probable` 1.

| Page | Qty | Visual piece | Candidate | Confidence | Note |
|---|---:|---|---|---|---|
| 2 | 1 | WeDo hub | 19071 Hub, WeDo (White) | exact | Only hub in the set. |
| 3 | 2 | blue 2 x 4 bricks | 3001 Brick 2 x 4 (Medium Azure) | exact | Set has 2. |
| 4 | 1 | orange 2 x 4 brick | 3001 Brick 2 x 4 (Bright Light Orange) | exact | Set has 4. |
| 5 | 1 | WeDo medium motor | 21980 Motor, Medium, WeDo 2.0 (White) | exact | Only motor in the set. |
| 6-7 | 2 | green 2 x 8 technic plate | 3738 Technic Plate 2 x 8 [7 Holes] (Bright Green) | exact | Corrected from the earlier 1 x 6 description after zooming the page image. |
| 8 | 1 | black axle | 3705 or 3706 Technic Axle 4 or 6 (Black) | probable | Set has 8x 3705 and 2x 3706. |
| 5-9 | 0 | motor cable | included with 21980 Motor cable (-) | n/a | No separate cable in the 45300 parts list. |

### Literary Randomizer — 45345-1 SPIKE Essential

Candidate rows: **23**. Confidence mix: `exact` 13, `probable` 6, `uncertain` 1, `unresolved` 3.

| Page | Qty | Visual piece | Candidate | Confidence | Note |
|---|---:|---|---|---|---|
| 1 | 1 | programmable hub | 67351 Hub, Programmable, SPIKE 2-Port (Small) (Yellow) | exact | Only SPIKE Essential hub in the set. |
| 1 | 4 | green connector pins | 65826 Technic Pin 1/2 with Anti-Stud (Bright Green) | exact | Corrected from 61332: the green pin is 65826, not the black 61332. |
| 2 | 1 | white 16 x 16 plate | 91405 Plate 16 x 16 (White) | exact | Set has 2. |
| 3 | 2 | long green tile | 4162 Tile 1 x 8 with Groove (Green) | exact | Set has 5. |
| 3 | 2 | red curved slope | 42022 Brick Curved 6 x 1 (Red) | probable | 93273 in 45345 is Bright Light Orange, not red. |
| 4 | 2 | orange 1 x 2 tile | 3069b Tile 1 x 2 with Groove (Orange) | exact | Set has 6. |
| 5 | 2 | white 8 x 16 plate | 92438 Plate 8 x 16 (White) | exact | Set has 2. |
| 5 | 2 | magenta 2 x 4 brick | 3701 Technic Brick 1 x 4 [3 Pin Holes] (Magenta) | probable | 45345 has no 3001 Magenta; the magenta brick in the guide is a 1 x 4 Technic brick. |
| 7-8 | 4 | magenta slope | 3039 Brick Sloped 45° 2 x 2 (Magenta) | probable | Corrected from 3040b, which is Bright Green in this set. |
| 7 | 2 | blue 1 x 4 tile | 2431 Tile 1 x 4 with Groove (Dark Azure) | exact | Set has 5. |
| 7 | 2 | white mounting plate with peg | 49153 Tile Special 2 x 2 with Top Pin (White) | exact | Set has 6. |
| 8 | 4 | magenta 1 x 4 technic brick | 3701 Technic Brick 1 x 4 [3 Pin Holes] (Magenta) | exact | Set has 5. |
| 9-11 | 3 | red 1 x 1 brick with side hole | 87087 Brick Special 1 x 1 with Stud on 1 Side (Red) | probable | 6541 is not in 45345; the accessories attach to a side stud. |
| 9 | 1 | pink star wand | 6124 Equipment Magic Wand (Trans-Dark Pink) | exact | Resolved from the 45345 inventory. |
| 10 | 1 | white pole | No bar or pole in the set | unresolved | The 45345 inventory has no bar/pole that matches. |
| 10 | 1 | red clip-on flag | No flag in the set | unresolved | Not present in the 45345 inventory. |
| 11 | 1 | yellow-orange splat | No splat gear in the set | unresolved | Splat gears are in 45401, not 45345. |
| 11 | 1 | magnifying glass | 38648pat0001 Equipment Magnifying Glass (Black) | exact | Set has 1. |
| 12 | 1 | 3 x 3 light matrix | 47592 Light, Color Matrix Display, 3 x 3, SPIKE (Medium Azure) | exact | Confirmed in the 45345 inventory. |
| 15 | 1 | gray wheelchair body | 24312 Equipment Medical Wheelchair (Light Bluish Gray) | exact | Corrected from 65353. |
| 15 | 2 | large wheelchair wheels | 65834pat0002 Wheel 43 x 14 (White) | probable | Corrected from 92402/92409; the set also has 2x 24314c01. |
| 16 | 1 | small double-wheel axle | 2496 Wheel Skateboard / Trolley (Black) | probable | Corrected from 56898; 56898 is not in 45345. |
| 15-17 | 1 each | minifigure parts | 45345 minifig parts Heads, torsos, legs, hair (multi) | uncertain | Print-dependent; exact figure needs the set's minifig inventory. |

### Weightlifter — 45401-1 BricQ Motion Essential

Candidate rows: **23**. Confidence mix: `exact` 13, `probable` 7, `uncertain` 2, `unresolved` 1.

| Page | Qty | Visual piece | Candidate | Confidence | Note |
|---|---:|---|---|---|---|
| 68 | 2 | white 8 x 16 plates | 92438 Plate 8 x 16 (White) | exact | Base; two plates side by side. |
| 68 | 2 | blue 2 x 4 bricks | 3010 Brick 1 x 4 (Medium Azure) | probable | 45401 has no 3001; likely two 1 x 4 bricks. |
| 69 | 2 | yellow 2 x 4 plates | 3020 Plate 2 x 4 (Lime) | uncertain | 45401 has Lime 3020, not Yellow; colour mismatch. |
| 69 | 2 | green 2 x 4 plates | 3020 Plate 2 x 4 (Lime) | probable | Lime reads as green in the render. |
| 69 | 4 | long black axles | 50451 Technic Axle 16 (Black) | exact | Set has 4. |
| 70 | 1 | black weight brick | 73090b Brick Special 2 x 6 x 2 Weight (Black) | exact | Set has 2. |
| 70 | 1 | string | 14226c41 String with End Studs 41L (Black) | exact | Set has 3. |
| 71 | 1 | yellow wheel | 55981 Wheel 18 x 14 (Yellow) | exact | Set has 5. |
| 71 | 1 | white wheel | 56904 Wheel 30 x 14 (White) | exact | Set has 5. |
| 72 | 2 | white 1 x 2 plates | 3023 Plate 1 x 2 (White) | exact | Set has 6. |
| 72 | 2 | yellow 1 x 2 plates | 3023 Plate 1 x 2 (Yellow) | exact | Set has 6. |
| 73 | 2 | red 1 x 2 plates | 3022 or 3023 Plate 2 x 2 or 1 x 2 (Red) | uncertain | 45401 has 3022 Red; no 3023 Red. |
| 73 | 2 | black 2 x 6 bricks | 2456 Brick 2 x 6 (Black) | exact | Set has 2. |
| 75 | 2 | green 1 x 16 technic bricks | 3703 Technic Brick 1 x 16 (Lime) | exact | Set has 6. |
| 75 | 2 | dark purple 2 x 2 slopes | 3298 Brick Sloped 33° 3 x 2 (Dark Purple) | probable | Set has 2. |
| 75 | 2 | red 2 x 2 plates | 3022 Plate 2 x 2 (Red) | exact | Set has 2. |
| 76 | 1 | lime 6 x 6 splat gear | 35446 Plate Special 6 x 6 Splat Gear (Lime) | probable | Set has 2. |
| 76 | 1 | white turntable | 61485 Turntable 4 x 4 Square Base (White) | probable | Set has 5. |
| 77 | 1 | yellow axle 9 | 60485 Technic Axle 9 (Yellow) | probable | Set has 5. |
| 77 | 1 | red ball or knob | No red sphere in the set | unresolved | The 45401 sphere 20953 is Black; the red ball may be a different part. |
| 84 | 1 | yellow 1 x 16 beam | 3703 Technic Brick 1 x 16 (Lime) | probable | Colour mismatch: set has Lime, image reads yellow. |
| 86 | 4 | black tyres | 56898 Tyre 43.2 x 14 (Black) | exact | Set has 5; the barbell uses 4. |
| 86 | 4 | white hubs | 56904 Wheel 30 x 14 (White) | exact | Set has 5; the barbell uses 4. |

## 6. Confidence summary

| Build | Rows | Exact | Probable | Uncertain | Unresolved | n/a |
|---|---:|---:|---:|---:|---:|---:|
| Car Launcher | 15 | 7 | 8 | 0 | 0 | 0 |
| Catapult | 20 | 10 | 8 | 1 | 1 | 0 |
| Cooling Fan | 7 | 5 | 1 | 0 | 0 | 1 |
| Literary Randomizer | 23 | 13 | 6 | 1 | 3 | 0 |
| Weightlifter | 23 | 13 | 7 | 2 | 1 | 0 |

## 7. What still needs work

- **Official parts-list cross-check for 9689.** The 9689 image has three pieces that the Rebrickable inventory does not list. Check the LEGO Customer Services inventory or the printed 9689 parts list before treating the Catapult BOM as complete.
- **Colour naming.** The BricQ and WeDo renders read yellow/green where the inventory says Lime/Medium Azure. Keep the inventory colour in the data and note the render colour in the evidence.
- **Minifigure parts.** Print-dependent heads and torsos need the set's minifigure inventory, not a visual match.
- **Unresolved accessories.** The Literary white pole, red flag and yellow-orange splat are not in 45345; they may be teacher-supplied or from another set.
- **Quantity is not the same as set quantity.** The `Qty` column is the callout or a visual count, not the number in the box. Final BOM aggregation needs to sum the pages and account for repeated sub-assemblies.

## 8. Recommendation

The method works: the online inventories resolve most structural parts and correct several wrong candidate IDs. It does not produce a guaranteed BOM. For the 38-build target, run the same pass in this order:

1. Correct the set map: 9689 for the Simple Machines builds; 9656 for Car Launcher; 45300 for WeDo; 45345 for SPIKE; 45401 for BricQ.
2. Extract page-level candidates for the P1/P2 builds first, using the existing guides as the page skeleton.
3. Keep every row `needs_review`; publish only the confidence-graded candidate BOM.
4. Cross-check ambiguous pieces against Brickset or the LEGO Customer Services inventory before promoting them.

Row-level data: [`2026-12-07-parts-extraction-pilot.csv`](2026-12-07-parts-extraction-pilot.csv).
