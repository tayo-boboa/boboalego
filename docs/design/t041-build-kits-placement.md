# T-041 build kits, primitives, and placement

- **Status:** Accepted content contract. No code, data, or release state changed.
- **Date:** 2026-12-07
- **Ticket:** [#143 Define build kits, primitives, and the placement descriptor](https://github.com/tayo-boboa/boboalego/issues/143)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](https://github.com/tayo-boboa/boboalego/blob/main/docs/adr/0015-buildplan-object.md)

## 1. Scope

This document defines how a `BuildPlan` gets its parts and its instructions:

- the **kit record**, built from the existing human-verify artifacts;
- the **primitive record**, authored once and reused;
- the **placement descriptor**, and when a step has one;
- the **composition rules** that fill a pattern's build roles;
- the **validity check** and its rollback.

No 3D rendering, no runtime vision, no code.

## 2. Evidence baseline

Measured on the current artifacts before this decision:

| Fact | Value |
|---|---|
| Kits in the registry | 42 |
| Canonical guide files | 43 |
| Page-level step records | 978 |
| Part rows | 1,185 |
| Unique design IDs | 153 |
| Part rows whose name encodes a footprint | 651 |
| Pages with authored `spatial_action.instructions` | 978 |
| Pages with orientation narrative | 837 |
| Cleared page images | 782 |
| Pages with no step number | 146 |
| Pages titled with a step range | 37 |
| Substitute edges | 127 |
| Availability rows | 147 |

Two facts drive the placement decision:

1. **Every page has human instructions; none has stud coordinates.** The source
   text is relational — "along the same edge", "at right angles", "parallel,
   separated across the width and staggered along the length".
2. **Footprint is only partly recoverable.** 651 of 1,185 rows carry a name from
   which a size can be read, such as `Technic Brick 1 x 16`. Layer, orientation,
   and overlap are absent from every row.

An exact `x, y` for a kit step would therefore be invented, not derived. The
design below never invents one.

## 3. Kit record

A kit is a **read-only view** over the three existing artifacts. It adds no new
source file.

| Field | Source | Meaning |
|---|---|---|
| `kit_id` | registry `build_id` | Stable identifier. |
| `title` | registry `title` | Child-facing name. |
| `canonical_guide` | registry | Markdown guide file. |
| `source_pdf` | registry | Source PDF. |
| `page_start`, `page_end`, `page_count` | registry | Page range. |
| `family_id`, `group` | registry | Curriculum family and group. |
| `publication` | registry | Rights, clearance, child-facing flag. |
| `review_state`, `approval_state` | registry | Review status. |
| `pages[]` | pages artifact | Ordered source steps. |
| `parts[]` | parts artifact | Resolved part rows. |
| `constraints` | authored | Open prototyping, required bags, known conflicts. |

`constraints` is the only authored field. It is a small string list, for example
`["open prototyping: no guided build", "bag 8 required"]`. It comes from the
session map's activity relations, not from the page records.

### 3.1 Page record

Each `pages[]` entry keeps what the source actually provides:

| Field | Use in a plan |
|---|---|
| `step`, `title` | Step hint and short label. Not a unique key; see 3.2. |
| `spatial_action.instructions[]` | The child-facing instruction, split to one action per step. |
| `spatial_action.before_state`, `after_state` | What changes, used for the step's verification. |
| `spatial_action.actions[]` | Controlled verb (`place`, `attach`, `press`, `align`). |
| `orientation.raw_text` | Orientation prose, used only as provenance and coach detail. |
| `orientation.fixed_landmarks[]` | Reference points a child can see. |
| `pieces_needed[]` | Requirement rows for the step. |
| `part_candidates[]` | Resolved candidates with confidence and set counts. |
| `verification_checks[]` | The check the child runs. |
| `safety_checks[]` | Step-level safety. |
| `publication` | Per-record rights. |
| `page-N.png` | The cleared page image. Child-facing; see 3.3. |

A page is **not** a plan step, and a step is not a page. The two relate
many-to-many; see 3.2. A plan step is produced by splitting `instructions[]`
into atomic actions. When one page carries two steps, the split follows the
panel boundary named in the page title. When one step spans two pages, its
actions come from both pages.

### 3.2 Page and step are many-to-many

Measured on the corpus:

| Shape | Count | Example |
|---|---|---|
| One page, several steps | 37 pages | Race Car page 4: "Steps 1–2" |
| One step, several pages | 12 step numbers | Weightlifter step 25 |
| Page with no step number | 146 pages (14.9%) across 17 builds | Pulleys, 28 pages |
| Step numbering restarts | Gears A1–A5 | "step 5" appears three times |

Consequences:

- **The step key is `(build_id, sub_build, step)`.** `step` alone is not unique.
  `sub_build` comes from the section title, such as `A1` or "separate race car
  chassis".
- **`source_pages[]` is derived, not stored twice.** A step's pages are the
  distinct `page` values in its provenance locators, in source order.
  `Provenance.locator.page` in ADR-0015 already carries it, so the plan adds no
  new field.
- **A range page splits at its named boundary.** "Steps 5–7" yields three steps
  sharing one page image.
- **A continuation page joins its predecessor.** "Step 25, substeps 4–5 and
  joining" extends step 25; it does not start a new step.
- **The 146 unnumbered pages are a backlog, not a blocker.** They need an
  authored index before a build can compose from them automatically. Until then,
  composition uses the numbered pages and returns a diagnostic naming the gap.
  The affected builds can be listed from the pages artifact.

### 3.3 Step display

A child-facing step is four things:

```
[ 2× blue 1×8 ]  [ 1× white 16×16 ]      requirement strip: image + count + colour
[ page 10 ]      [ page 11 ]             assembly images, one per source page
"Lay the two beams end to end..."        instruction, one action
"Check: both walls sit flush."           verification
```

**Part tiles** carry identity and quantity. They tell a child what to collect
before building.

**Assembly images** carry position. A kit step shows the cleared page image for
each page in `source_pages[]`. This is the picture that answers *where a brick
goes*, including the part callouts and arrows printed in the guide.

**Image resolution is strict.** A part tile shows a picture only when both the
design ID **and** the colour resolve in
`data/media/supplement-parts/_image_index.csv`. Otherwise the tile is a text
chip: "2× blue 1×8 beam". A near-miss colour is never shown, because a red brick
pictured where the plan needs blue teaches the wrong thing.

**No per-step crops exist** for the 42 builds. A page image may therefore also
show the next step. That is how the paper guide reads, so it is acceptable.
Tight per-step crops are a later media job, roughly 978 crops.

**Household materials use the same tile slot**, with a `material_photo` or a
text chip, per [#144](https://github.com/tayo-boboa/boboalego/issues/144).

**This supersedes the earlier "the plan does not reproduce the page image"
line.** The 782 page images are cleared, child-facing, downloadable, and
redistributable, and they are the only visual that carries position.

### 3.4 Footprint recovery

A footprint is read from a candidate name only when the name ends in a size,
such as `Plate 16 x 16` or `Technic Brick 1 x 8`. The parse is marked `derived`
and carries the row's confidence. When the name has no size, footprint stays
null. No size is guessed from a photo, a page layout, or a sibling part.

## 4. Primitive record

A primitive is an authored module that fills one build role and can be reused
across patterns. Eight primitives cover the first tranche.

| `primitive_id` | Fills roles | Notes |
|---|---|---|
| `base_plate` | base surface | Square or rectangular studded plate. |
| `wall_run` | path wall, boundary | Straight run, 1 stud thick, any length. |
| `ramp` | launcher, approach | Fixed incline, no moving parts. |
| `tower` | support, tower | Stack of bricks, stable footprint. |
| `spinner` | target, turntable | Free-turning plate on a Technic pin. |
| `goal_marker` | goal | Distinct color block or flag. |
| `maze_wall` | path wall, obstacle | Short wall segments with gaps. |
| `seesaw` | balance test | Beam on a pivot, no motor. |

### 4.1 Record

| Field | Type | Meaning |
|---|---|---|
| `primitive_id` | string | Stable identifier. |
| `display_name` | string | Child-facing name. |
| `roles` | string[] | Build roles this module can fill. |
| `slots` | `Slot[]` | Named attachment points. |
| `steps` | `Step[]` | Authored, placed steps. |
| `requirements` | `Requirement[]` | Parts the module consumes. |
| `footprint` | object | `width`, `depth`, `height` in studs and layers. |
| `band_floor` | `sprout` \| `builder` \| `innovator` | Youngest band that can build it unaided. |
| `variant_of` | string \| null | Parent primitive when this is a variation. |

### 4.2 Slot

| Field | Type | Meaning |
|---|---|---|
| `slot_id` | string | Named point, such as `north_edge` or `centre`. |
| `role` | string | What attaches here. |
| `x`, `y`, `layer` | integer | Offset from the module origin. |
| `width`, `depth` | integer | Space reserved. |
| `facing` | integer | Expected orientation, 0/90/180/270. |

Slots make a primitive composable: a module snaps into a slot, and its origin
shifts by the slot offset. Slots are authored with the module, not derived.

### 4.3 Provenance

An authored primitive step is a **source step** for the primitive content pack.
Its provenance is `source_step` with `source_path` pointing at the pack and a
`chunk_id` for the step. This keeps the four provenance classes from ADR-0015
unchanged; no fifth class is added.

## 5. Placement descriptor

`Placement` is the exact stud-grid description from ADR-0015, unchanged.

| Field | Type | Meaning |
|---|---|---|
| `x`, `y` | integer | Stud-grid origin, in studs. |
| `width`, `depth` | integer | Footprint in studs. |
| `layer` | integer | Vertical layer. Layer 0 is the base surface. |
| `orientation` | integer | 0, 90, 180, or 270. |
| `connection` | `stud` \| `anti_stud` \| `pin` \| `axle` \| `none` | How the part connects. |
| `overlap_rule` | string \| null | Named rule when parts share a layer. |

### 5.1 When a step has a placement

`Step.placement` is nullable in ADR-0015, and that nullability is now load-bearing:

- **Primitive steps always have a placement.** The coordinates are authored with
  the module and do not change between plans.
- **Kit steps have `placement: null`.** Their instruction text and verification
  carry the build. No coordinates are synthesized.
- A step that is a pure rule, test, or share step has `placement: null`.

There is no `relative` placement mode. Relational language stays in the
instruction text and in provenance. A child reading "lay the two blue beams end
to end along the same edge" has what the source has; adding `x: 0, y: 0` would
add false precision.

### 5.2 Overlap rules

A named rule is required when two parts share a layer. The first tranche:

| Rule | Meaning |
|---|---|
| `butt_joint` | Ends meet, no shared studs. |
| `end_to_end` | Same axis, ends touching. |
| `bridge_over_seam` | A part spans two base surfaces. |
| `stack_channel` | A brick sits over a gap by design. |

An unrecognized overlap is a validity failure, not a warning.

## 6. Composition rules

A pattern names **build roles**, never parts. Composition resolves roles in this
order:

1. **Score the kits.** For each kit, `coverage = roles provided ÷ roles required`.
   Role provision is derived from part names and page text, and is authored in
   `constraints` when the source is ambiguous.
2. **Prefer a single kit** with full coverage, ranked by main-inventory coverage,
   then `kit_id` for determinism.
3. **Fill gaps with primitives.** Each unfilled role takes the smallest primitive
   that provides it, at its band floor.
4. **Refuse partial coverage.** If a role still has no provider, the plan returns
   `ask_coach_reason` rather than shipping an incomplete build.

### 6.1 Step assembly

- Kit steps are **reused in source order**. Their text is copied as the
  instruction, split to one action per step. Their `source_pages[]` supply the
  assembly image strip.
- The pattern adds its own rule, goal, and end-condition steps. These are
  content-pack steps with no placement.
- A **twist** adds at most one authored step per plan, and only when the twist
  changes the build rather than the rules.
- Primitive modules expand into their authored steps, with slot offsets applied
  to `x` and `y`.
- Steps group by `phase`: `base`, `walls`, `goal`, `test`.

### 6.2 When a new step is authored

Only three cases justify a new step:

1. A role has no kit or primitive provider.
2. The seed's twist changes the build.
3. A substitution needs a preparation step, such as cutting a tube to length.

Every authored step carries provenance and a verification. A step without a
verification is rejected.

### 6.3 The reference seed

`Rainforest Rescue Maze` on A-Maze-Ing exercises the whole path:

| Role | Provider |
|---|---|
| base surface | A-Maze-Ing pages 1 and 4 (two 16 × 16 plates) |
| path walls | A-Maze-Ing pages 1–3, 5, 6 |
| start marker | goal marker primitive, recolored |
| goal marker | goal marker primitive |
| token | one round part from inventory |

The kit covers all five roles, so no primitive module is inserted except the two
goal markers, and the twist adds one authored bridge step. That is the expected
shape: kit-first, primitives for roles the kit does not name.

## 7. Normalization

The engine normalizes before composing:

| Input | Output |
|---|---|
| `quantity: "2"` | `quantity: 2` |
| `candidate_colour: "Dark Azure"` | `color: "dark_azure"` |
| `candidate_design_id: null` with a page candidate | the page candidate's design ID, marked `probable` |
| `pieces_needed[]` and `part_candidates[]` for one page | one requirement per distinct role, candidates merged |

A row with `confidence_band: below_threshold` is kept as a candidate but never
chosen as the default. It renders only when the child opens alternatives.

## 8. Validity check and rollback

Run after composition, before render:

1. **Bounds.** Every placed part lies inside its base footprint.
2. **Overlap.** No two parts share a layer without a named `overlap_rule`.
3. **Support.** Every placed part has a connection path to layer 0.
4. **Resolution.** Every requirement has at least one candidate.
5. **Verification.** Every step has a verification.

On failure:

- The composer **backtracks** to the last valid assembly.
- It drops the optional module or step that caused the conflict.
- It records a `Diagnostic` with the symptom, cause, and the check to run.
- It re-renders.

If the failure is in a **core** step, the plan does not ship. It returns
`ask_coach_reason` with the failing step ID.

A plan never ships a placement that fails the check, and never hides a failure by
clearing a placement.

## 9. What this does not decide

- No primitive art, model, or 3D view.
- No automatic geometry extraction from images.
- No per-step image crops. A step shows its whole source page for now.
- No index for the 146 unnumbered pages; that is tracked backlog.
- No new seed catalogue; A-Maze-Ing remains the only authored seed.
- No household material binding; that is [#144](https://github.com/tayo-boboa/boboalego/issues/144).
- No age-band rendering rules; that is [#145](https://github.com/tayo-boboa/boboalego/issues/145).
