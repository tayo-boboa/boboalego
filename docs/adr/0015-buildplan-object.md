# ADR-0015: BuildPlan object and shared vocabulary

- **Status:** Accepted
- **Date:** 2026-12-07
- **Ticket:** [#141 Define the BuildPlan object and shared vocabulary](https://github.com/tayo-boboa/boboalego/issues/141)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)

## Context

The T-041 map now targets a single **Build Lab** surface. A child chooses a
suggested game or describes one, and the engine composes a plan whose materials
resolve from club inventory first, then supplement substitutes and household
recipes shown together. Games and experiments share the surface, so the plan
object must not assume a game-only shape.

This ADR fixes the object and its vocabulary so every later ticket writes
against one contract. It adds no code and changes no data.

## Decision

- One plan object: **`BuildPlan`**.
- `BuildPlan.purpose` is `game` or `experiment`. There is no separate lab type,
  lab object, or lab surface.
- The bounded shape is an **activity pattern**. The eight game patterns are the
  first tranche; experiment patterns join later.
- A plan is immutable and versioned. A mutable **draft** belongs to T-024 and
  points at one plan version.
- Material **requirements** and resolved **candidates** are separate
  collections.
- A step is atomic: one placement and one action. Steps group by `phase` and
  `sub_build`.
- Provenance attaches per factual claim, not once per plan. A step or candidate
  can mix classes.
- One canonical plan body renders at Sprout, Builder, and Innovator. It is not
  stored three times.
- The engine returns a stable plan and a view model. T-024 owns HTTP, auth,
  persistence, WIP, and UI.

## Object

### Top level

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | string | Object schema version. Starts at `1.0`. |
| `plan_id` | string | Deterministic hash of `session_number`, `activity_pattern_id`, `age_band`, `choice_path`, and `content_version`. |
| `plan_version` | integer | Monotonic revision of the same inputs. Starts at 1. A changed choice creates a new `plan_id`, not a new version. |
| `content_version` | string | Version of the content pack that authored the plan. |
| `purpose` | `game` \| `experiment` | What the activity ends in: a rule-bound game, or an investigation with an observation. |
| `activity_pattern_id` | string | The bounded pattern, such as `path_maze` or `target_aim`. |
| `age_band` | `sprout` \| `builder` \| `innovator` | The band the plan was generated for. The body stays band-neutral and `render(band)` can render any band. |
| `title` | string | Child-facing title. |
| `summary` | string | One or two child-facing sentences. |
| `session` | object | `session_number`, `title`, and `core_values[]`. |
| `goal` | string | What the child is trying to do. |
| `rules` | string[] \| null | Game rules. Null for an experiment. |
| `observation` | object \| null | Experiment question and the fields a child records. Null for a game. |
| `choice_path` | string[] | Ordered choice IDs that produced this plan. |
| `requirements` | `Requirement[]` | What the build needs, independent of availability. |
| `candidates` | `Candidate[]` | Resolved options, each keyed by `requirement_id`. |
| `steps` | `Step[]` | Ordered, atomic build steps. |
| `diagnostics` | `Diagnostic[]` | Recovery entries. |
| `extend` | `ExtendIdea[]` | Bounded variations, including child-authored `Extra` ideas. |
| `safety` | `SafetyProfile` | Plan-level safety. |
| `provenance_summary` | object | Derived counts and classes. Not the source of truth. |
| `review` | object | `review_state`, `rights_status`, and `approval_state`. |
| `source` | `SourceSnapshot` | Locator snapshot for the source build or kit. |

### `Requirement`

| Field | Type | Meaning |
|---|---|---|
| `requirement_id` | string | Stable within the plan. |
| `role` | string | Functional role, such as `base`, `maze_wall`, or `goal`. |
| `part_id` | string \| null | Exact design ID when known. |
| `part_name` | string \| null | Source or catalogue name. |
| `quantity` | integer | Required count. |
| `color` | string \| null | Required color when relevant. |
| `color_critical` | boolean | True only when the activity depends on the color. |
| `footprint` | object \| null | `width` and `depth` in studs. |
| `notes` | string \| null | Constraint or caveat. |

### `Candidate`

| Field | Type | Meaning |
|---|---|---|
| `candidate_id` | string | Stable within the plan. |
| `requirement_id` | string | The requirement this candidate resolves. |
| `tier` | `main_inventory` \| `set_45345` \| `set_45401` \| `set_45833` \| `supplement` \| `household` | Source tier. |
| `kind` | `part` \| `substitute` \| `recipe` | Candidate form. |
| `part_id` | string \| null | Design ID for a part or substitute. |
| `edge_id` | string \| null | Substitute edge ID, when `kind=substitute`. |
| `household_id` | string \| null | Household catalogue ID, when `kind=recipe`. |
| `label` | string | Child-facing label. |
| `quantity_available` | integer | Count at this tier. |
| `quantity_required` | integer | Count needed. |
| `shortfall` | object \| null | `available` and `missing` when stock is short. |
| `confidence` | string \| null | Source or substitution confidence. |
| `relation` | string \| null | `function_preserving`, `function_approximating`, or `representation_only`. |
| `safety` | `SafetyProfile` \| null | Candidate-specific safety. |
| `age_floor` | integer \| null | Youngest band that may use it. |
| `tools` | string[] | Tools needed. Empty when none. |
| `provenance` | `Provenance[]` | Evidence for this candidate. |
| `ask_coach_reason` | string \| null | Set only when no candidate exists. |

A household *recipe* has **no image, sketch, or diagram field**; build guidance
stays text only. A household *material* may carry one `material_photo` only. See
the amendment at the end of this ADR.

### `Step`

| Field | Type | Meaning |
|---|---|---|
| `step_id` | string | Stable within the plan. |
| `order` | integer | 1-based order. |
| `phase` | string | Such as `base`, `walls`, `goal`, or `test`. |
| `sub_build` | string \| null | Optional sub-assembly. |
| `instruction` | string | Child-facing instruction. One action. |
| `action` | string | Controlled verb, such as `place`, `attach`, or `press`. |
| `placement` | `Placement` \| null | Where the part goes. |
| `requirement_ids` | string[] | Requirements this step consumes. |
| `verification` | `Verification` | How the child checks the step. |
| `safety` | `SafetyProfile` \| null | Step-specific safety. |
| `provenance` | `Provenance[]` | Evidence for this step. |
| `extra` | boolean | True only for child-authored content. |

### `Placement`

| Field | Type | Meaning |
|---|---|---|
| `x` | integer | Stud-grid column. |
| `y` | integer | Stud-grid row. |
| `width` | integer | Footprint width in studs. |
| `depth` | integer | Footprint depth in studs. |
| `layer` | integer | Vertical layer, starting at 0. |
| `orientation` | integer | 0, 90, 180, or 270 degrees. |
| `connection` | `stud` \| `anti_stud` \| `pin` \| `axle` \| `none` | How the part connects. |
| `overlap_rule` | string \| null | Named rule when parts share a layer. |

### `Verification`

| Field | Type | Meaning |
|---|---|---|
| `check_id` | string | Stable within the plan. |
| `text` | string | Child-facing check. |
| `check_type` | `visual` \| `touch` \| `spatial` \| `function` | What the child checks. |
| `citation` | string \| null | Source check ID when one exists. |

### `Diagnostic`

| Field | Type | Meaning |
|---|---|---|
| `symptom` | string | What the child sees. |
| `cause` | string | The likely cause. |
| `check` | string | The specific check to run. |
| `step_ids` | string[] | Steps this entry can help with. |

### `ExtendIdea`

| Field | Type | Meaning |
|---|---|---|
| `idea_id` | string | Stable within the plan. |
| `text` | string | Child-facing idea. |
| `extra` | boolean | True for a child-authored `Extra` idea. |
| `provenance` | `Provenance[]` | `child_extra` or `source_step`. |

### `SafetyProfile`

| Field | Type | Meaning |
|---|---|---|
| `hazards` | string[] | Named hazards. |
| `supervision` | `none` \| `coach` \| `one_to_one` | Required supervision. |
| `mitigations` | string[] | What reduces the hazard. |
| `age_floor` | integer | Youngest band allowed. |
| `tools` | string[] | Tools involved. |
| `allergens` | string[] | Known allergens. |

### `Provenance`

| Field | Type | Meaning |
|---|---|---|
| `class` | `source_step` \| `substitution` \| `household_recipe` \| `child_extra` | Evidence class. |
| `locator` | object | `source_path`, `page`, `printed_page`, `step_id`, `chunk_id`, `hash`, `edge_id`, or `household_id` as applicable. |
| `review_state` | string | Review state of the underlying claim. |

### `SourceSnapshot`

| Field | Type | Meaning |
|---|---|---|
| `source_build_id` | string \| null | Canonical build ID. |
| `source_guide_path` | string \| null | Guide path. |
| `source_pdf_page` | integer \| null | PDF page. |
| `source_printed_page` | integer \| null | Printed page. |
| `source_step_id` | string \| null | Step ID. |
| `kit_id` | string \| null | Kit ID. |
| `primitive_id` | string \| null | Primitive ID. |
| `source_hash` | string \| null | Source hash at composition time. |

Locators are copied into the plan as an immutable snapshot. Full source text is
not copied.

## Ownership

| Owner | Fields |
|---|---|
| Engine | `plan_id`, `plan_version`, `requirements`, resolved `candidates`, resolved `steps`, `placement`, verification links, diagnostics mapping, provenance, merged safety, invariant checks, `render(band)` |
| Content pack | Activity patterns, step instruction text, verification text, diagnostic text, extend ideas, household recipes, safety copy |
| T-024 | Draft ID, plan reference, child choices, save/WIP state, UI state, persistence |

The engine returns a `BuildPlan` and a view model. T-024 renders every
child-facing and coach-facing string from that view model.

## Invariants

1. One plan per draft version.
2. Steps are ordered, and every step has a verification.
3. Every requirement has at least one candidate or an `ask_coach_reason`.
4. Every factual claim has provenance.
5. `Extra` appears only on child-authored content.
6. No score, rank, or assessment field exists.
7. A household candidate has no image or sketch field.
8. The same inputs and content version replay to the same plan.
9. A plan is immutable; a revision is a new version.
10. No runtime vision is used.

## Consequences

- The game-pattern, kit, household, age-band, resolver, evidence, and surface
  tickets can now write against one object.
- The map's "game pattern" wording becomes "activity pattern", with game
  patterns as the first tranche.
- A changed choice creates a new `plan_id`; a re-run with the same inputs
  increments `plan_version`.
- The old Idea Lab and Make it mine terms collapse into the Build Lab surface.
- No code, data, or release state changes in this ticket.

## Amendment: household material photos

- **Date:** 2026-12-07
- **Ticket:** [#144 Define the household-material catalogue](https://github.com/tayo-boboa/boboalego/issues/144)

Invariant 7, "A household candidate has no image or sketch field," is superseded
by a narrower rule:

- A household **recipe** still has no image or sketch field. Build guidance stays
  text only.
- A household **material** may carry one `image` whose `kind` is
  `material_photo`. The value set admits no diagram, sketch, or step
  illustration, so the schema still cannot carry build art.
- `image` is nullable. A material without a cleared photo renders as text.
- Every image needs its own license, attribution, and `alt_text`.

The intent behind invariant 7 survives: no invented visual grounding for
household builds. Only the material's own photo is allowed.

## Amendment: evidence and provenance contract

- **Date:** 2026-12-08
- **Ticket:** [#93 Define the evidence and provenance contract for composed plans](https://github.com/tayo-boboa/boboalego/issues/93)
- **Design:** [T-041 evidence and provenance contract](https://github.com/tayo-boboa/boboalego/blob/main/docs/design/t041-evidence-provenance.md)

### Provenance

`Provenance.class` keeps its four values. `source_step` gains a `source_kind`
discriminator:

| `source_kind` | Source | Page fields |
|---|---|---|
| `build_guide` | A human-verify build guide. | Required. |
| `content_pack` | An authored primitive, pattern, seed, or fragment. | `null`. |

`Provenance.locator` has a minimum set per class:

| Class | Required locator fields |
|---|---|
| `source_step` / `build_guide` | `source_path`, `source_pdf`, `pdf_page`, `printed_page`, `step_key`, `step_id`, `chunk_id`, `hash`, `review_state` |
| `source_step` / `content_pack` | `pack_id`, `content_version`, `fragment_id`, `chunk_id`, `hash`, `review_state` |
| `substitution` | `edge_id`, `from_part_id`, `to_part_id`, `relation`, `hash`, `review_state`; plus the applicable step locator when one exists |
| `household_recipe` | `household_id`, `recipe_version`, `clearance_id`, `review_state: cleared` |
| `child_extra` | `plan_id`, `draft_id`, `created_by: child` |

- The `chunk_id` is derived from the record ID, not read from a stored field.
- The `hash` is computed at composition time as `sha256:<hex>` over the exact
  cited record’s canonical JSON (UTF-8, sorted keys, compact separators). It is
  not a source-file hash.
- A crop path is display-only and is not a locator.

### Review states

A claim is surfaceable only when it is reviewed **and** approved **and** rights
are provided, or, for a household recipe, when it is `cleared` under a valid
clearance ID. `claim_type: derived` is not a review state. `needs_review`,
`unknown`, `unresolved`, `approval_state: candidate`, and non-provided rights
are non-surfaceable. `review_state` gains the value `cleared` for household
recipes.

### `review` object

`review` gains two coach-only collections:

- `suppressed_claims[]`: `claim_ref`, `class`, `reason_code`, `locator`,
  `coach_note`.
- `source_tensions[]`: `topic`, `chosen`, `other`, `reason`, `child_visible`.
  `child_visible` is always `false`; the child sees only the chosen
  build-backed value.

### `ExtendIdea`

`ExtendIdea` gains:

| Field | Type | Meaning |
|---|---|---|
| `applies_to_step_id` | string \| null | Sourced step the idea modifies. |
| `replaces` | boolean | True only when the child intends to replace that step’s action. |

A child idea never rewrites the sourced step or its provenance. A material
preference becomes a new requirement and candidate with `child_extra`
provenance.

### Fact categories

A class may not assert a fact outside the table in the design document. In
particular, a substitution carries no build instruction, placement,
verification, or safety claim; a household recipe carries no build instruction
or placement; and a child idea carries no sourced instruction, verification, or
safety claim.

### Added invariants

11. A non-surfaceable claim never appears in child copy; it is omitted or routed
    to “Ask your coach” and recorded in `review.suppressed_claims[]`.
12. Every sourced claim carries its class, `source_kind` where applicable, the
    full locator, and the computed hash.
13. A household recipe carries `review_state: cleared` and no image or build
    step; a household material may carry one `material_photo`.
14. An `Extra` never replaces a sourced step’s provenance and is never presented
    as a source fact.
15. A source tension is coach-only; the child sees the pinned build-backed value
    and quantities are never blended.

## Amendment: tiered materials resolver

- **Date:** 2026-12-08
- **Ticket:** [#94 Define the tiered materials resolver](https://github.com/tayo-boboa/boboalego/issues/94)
- **Design:** [T-041 tiered materials resolver](https://github.com/tayo-boboa/boboalego/blob/main/docs/design/t041-materials-resolver.md)

### Resolver input

The resolver is a pure function:

```text
resolve(requirements, inventory, child_context, choices)
  -> { candidates, allocations, resolutions, diagnostics }
```

`inventory` is an `InventorySnapshot`:

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | string | Starts at `1.0`. |
| `snapshot_id` | string | Stored on the plan for replay. |
| `source` | `curriculum_baseline` \| `club_stock` \| `book2_crosswalk` \| `fixture` | Where the counts came from. |
| `tiers` | object | `main_inventory`, `set_45345`, `set_45401`, `set_45833` maps of `part_id → integer`. |
| `unreviewed_tiers` | array of strings | Tiers whose counts come from data still marked `needs_review`. Empty when every contributing artifact is reviewed. |

The default snapshot follows the reviewed availability artifact and also folds
in the BIOGLOW Book 1&2 set. `set_45833` is derived from the Book 2 element
crosswalk, which resolves element IDs to design IDs. Because `main_inventory`
already holds a partial roll-up of the same set, the overlapping designs are
counted once: `set_45833` stores only the remainder, never a second copy. This
is why the default snapshot exposes 272 designs without double counting, and
why the Book 1 tree plays without a caller-supplied snapshot. The crosswalk is
approved, so `set_45833` is no longer listed in `unreviewed_tiers`.
`child_context` is `{ age_band, allergens[] }`. The snapshot is colour-blind:
quantities are per design ID, never per colour.

### Candidate fields

`Candidate.quantity_available` becomes nullable. Candidate gains:

| Field | Type | Meaning |
|---|---|---|
| `stock_basis` | `counted` \| `unverified` \| `household` | How availability is known. |
| `stock_tier` | `main_inventory` \| `set_45345` \| `set_45401` \| `set_45833` \| null | First tier the pieces are drawn from. |
| `constraint` | string \| null | The edge's constraint, promoted for display and composition. |
| `quantity_hint` | string \| null | Household quantity, such as “one tube”. |

`Candidate.tier` keeps its six values and records how the candidate was found.
`stock_tier` records where the pieces physically are. They are equal for a
counted direct part and differ for a substitute.

### Plan fields

`BuildPlan` gains:

| Field | Type | Meaning |
|---|---|---|
| `inventory_snapshot` | object | `snapshot_id`, `source`, and the comma-joined `unreviewed_tiers`. |
| `allocations` | `Allocation[]` | Ordered tier contributions per requirement. |

`Allocation`:

| Field | Type | Meaning |
|---|---|---|
| `requirement_id` | string | The requirement. |
| `candidate_id` | string | The chosen material identity. |
| `required` | integer | Requirement quantity. |
| `allocated` | integer | Sum of contributions. |
| `missing` | integer \| null | `required - allocated`, never negative. |
| `contributions` | array | Ordered `{ stock_tier, quantity }` entries across every segment. |
| `segments` | `AllocationSegment[]` | One entry per identity that contributes to the requirement. |

`AllocationSegment`:

| Field | Type | Meaning |
|---|---|---|
| `candidate_id` | string | The identity used for this segment. |
| `kind` | `part` \| `substitute` \| `recipe` | Segment form. |
| `allocated` | integer | Pieces or sets supplied by this segment. |
| `missing` | integer | Unfilled amount for this segment. |
| `unit` | `parts` \| `sets` \| `items` | Segment unit. |
| `parts_per_set` | integer \| null | Plates per swap for a substitute. |
| `contributions` | array | Stock tiers consumed by this segment. |

One requirement may top up from more than one identity. The top-level
`candidate_id` is the first contributing identity; an all-substitute or mixed
allocation reports source units in `unit=parts`. An unsegmented legacy allocation
keeps its original shape.

### `review` object

`review` gains a third coach-only collection:

- `resolutions[]`: `requirement_id`, `chosen_candidate_id`,
  `offered_candidate_ids[]`, `blocked[]` (`candidate_id`, `reason_code`),
  `reason_code`, `color_source`. No timestamps.

The coach view is read-only. A swap needs no coach confirmation.

### Reason codes

`ask_coach_reason` and `review.resolutions[].reason_code` use one stable set:
`no_match`, `stock_short`, `colour_unavailable`, `band_blocked`,
`allergen_blocked`, `tool_blocked`, `role_unprovided`. These are distinct from
the evidence codes in the previous amendment.

### Colour

`color_critical: true` requires a non-null `color` and admits only candidates
whose part is recorded in that exact colour. Colour is a specification, not a
stock axis. A derived part→colours lookup uses build part rows and the
45345/45401 element index. A non-critical requirement accepts any colour and
carries a mandatory “any colour works” note.

### Ranking and grouping

A requirement fills from the original design's counted stock first. If that
leaves a gap, it tops up from counted substitutes — Book 2-stocked targets
first, then relation (`function_preserving`, `function_approximating`), then the
smallest set size — then a household recipe. If nothing covers the gap, the
requirement asks the coach. A `representation_only` candidate is never the
automatic choice. A child's explicit swap still selects one identity.

### Added invariants

16. Superseded by the top-up amendment: a requirement may draw from more than
    one identity.
17. Inventory counts are per design ID and colour-blind.
18. A colour-critical requirement is satisfied only by a candidate recorded in
    that exact colour.
19. Stock is consumed once per design ID and stock tier across the plan, and a
    candidate's allocation never exceeds its counted remaining stock.
20. Superseded by the top-up amendment: a shortage is reported only after the
    original, substitute, and household options are exhausted.
21. Superseded by the top-up amendment: a household candidate may enter
    `allocations[]` when it fills the remaining gap.
22. The resolver is pure and deterministic, and the coach cannot confirm or
    override a swap.

## Amendment: Build Lab surface

- **Date:** 2026-12-08
- **Ticket:** [#95 Define the Build Lab surface and engine boundary](https://github.com/tayo-boboa/boboalego/issues/95)
- **Decision:** [ADR-0016](0016-build-lab-surface.md)

- The engine's view model is typed into `ChildView` and `CoachView`. The child
  view cannot carry coach-only locators, badges, resolutions, or suppressed
  claims.
- `BuildLabSession` and `BuildDraft` are engine-defined, time-free values.
  T-024 still owns draft storage, save, WIP, and UI.
- A resume whose recomposed body hash matches the saved body keeps its
  `plan_version`. A changed inventory snapshot increments `plan_version`. A
  changed content version or choice path creates a new `plan_id`. The draft
  records `plan_hash` for this comparison.

## Amendment: source-stated rationale projection

- **Date:** 2026-12-08
- **Ticket:** [#97 Define Session 5 Bag 7 rationale projection](https://github.com/tayo-boboa/boboalego/issues/97)
- **Design:** [T-041 Session 5 Bag 7 rationale projection](https://github.com/tayo-boboa/boboalego/blob/main/docs/design/t041-bag7-rationale-projection.md)

### Objects

`Step` and `Requirement` gain an optional `rationale`:

| Field | Type | Meaning |
|---|---|---|
| `rationale_id` | string | Stable id from the rationale record. |
| `occurrence_id` | string | The source occurrence. |
| `goal` | string | Short source-stated purpose. |
| `rationale_text` | string | The source quote. |
| `claim_type` | `source_stated` | The claim is quoted, not derived. |
| `review_state` | `source_stated` | The rationale's own state. |
| `availability_independent` | boolean | Always true. |
| `rationale_status` | `source_stated` \| `absent` | Whether a reason exists. |
| `evidence` | object | `source_id`, `page`, `step`, `span`. |
| `provenance` | `Provenance` | `source_step` / `build_guide`, full locator, computed hash. |

### `review` object

`review` gains a fourth coach-only collection:

- `rationale_coverage[]`: `sub_build_id`, `sub_build_steps`, `occurrences`,
  `rationales`, `absent`, `complete_bom`, `scope`.

### Surfacing

A `source_stated` rationale surfaces to the child as a **verbatim quote** when
the source is approved and rights-provided and the step/session link is
`reviewed`. This is not a new class and does not allow a derived reason. The
coach sees the `Source-stated` tag, distinct from `Reviewed`.

### Added invariants

23. A rationale is quoted from an approved source; the engine never adds a
    reason.
24. A no-rationale occurrence says so; its function claim is never reused as a
    reason.
25. A rationale never changes availability, a candidate, or an allocation.
26. The rationale pilot is never presented as a complete bill of materials;
    coverage counts are coach-only.

## Amendment: degraded-session evidence

- **Date:** 2026-12-08
- **Ticket:** [#98 Define the degraded-session content policy](https://github.com/tayo-boboa/boboalego/issues/98)
- **Decision:** [ADR-0017](0017-degraded-session-evidence.md)
- **Design:** [T-041 degraded-session content policy](https://github.com/tayo-boboa/boboalego/blob/main/docs/design/t041-degraded-sessions.md)

### Plan fields

`BuildPlan` gains:

| Field | Type | Meaning |
|---|---|---|
| `evidence_tier` | `build_backed` \| `lesson_backed` \| `slide_backed` \| `coach_only` | The session’s support. |
| `prompts` | `DiscussionPrompt[]` | Session-grounded discussion cues, separate from build steps. |

`goal`, `summary`, and each `rules[]` entry become `SourcedText`:

```json
{
  "text": "Choose a rainforest research question.",
  "speech": "Choose a rainforest research question.",
  "provenance": []
}
```

### `Provenance`

- `source_kind` gains `slide` and `lesson`.
- `Provenance` gains `evidence_tier`.

Locator floors:

| Source kind | Required locator fields |
|---|---|
| `slide` | `source_id`, `slide` or `page`, `chunk_id`, `hash`, `review_state`, `evidence_tier` |
| `lesson` | `source_id`, `page` or `section`, `chunk_id`, `hash`, `review_state`, `evidence_tier` |

### `DiscussionPrompt`

| Field | Type | Meaning |
|---|---|---|
| `prompt_id` | string | Stable within the plan. |
| `turn` | string | `notice`, `choose`, `make`, or `test`; never `build`. |
| `text` | `SourcedText` | The child-facing prompt and its provenance. |
| `coach_note` | string \| null | Why it is a prompt, not a build step. |
| `material` | null | Always null. |
| `placement` | null | Always null. |
| `verification` | null | Always null. |
| `safety` | null | Always null. |

### Page units

A page-dependent claim carries `page_unit_status`:
`indexed`, `page_present_unindexed`, `page_absent`, or `page_mislabeled`.
A missing page is never replaced with another page.

### Added invariants

27. A plan’s evidence tier is its session’s tier; a claim may be weaker, never
    stronger.
28. A build step, part identity, placement, or verification requires a
    build-backed source or a content-pack primitive.
29. A slide or lesson never supplies a build fact, a safety claim, or a
    source-stated rationale.
30. A `needs_review` or `candidate` unit never surfaces to the child.
31. A missing page is never replaced with another page.
32. A `DiscussionPrompt` has no material, placement, verification, or safety and
    never sits in the build phase.
33. The four provenance classes are unchanged; `source_kind` distinguishes
    build-guide, content-pack, slide, and lesson sources.

## Amendment: substitution piece counts

- **Date:** 2026-12-08
- **Ticket:** [#158 Add a structured piece count to substitution edges](https://github.com/tayo-boboa/boboalego/issues/158)
- **Design:** [T-041 tiered materials resolver](https://github.com/tayo-boboa/boboalego/blob/main/docs/design/t041-materials-resolver.md) §5.4

A substitution edge gains:

| Field | Type | Meaning |
|---|---|---|
| `to_quantity` | integer \| null | Target-part pieces per swap; null for a label-only edge. |
| `quantity_unit` | `parts_per_set` \| null | The unit of `to_quantity`. |
| `to_quantity_basis` | `source_label` \| `not_applicable` | The count is derived from the reviewed source label when the artifact is built. |

A candidate gains:

| Field | Type | Meaning |
|---|---|---|
| `quantity_unit` | `parts` \| `sets` \| null | The unit of `quantity_available`. |
| `parts_per_set` | integer \| null | `to_quantity` for a substitute; 1 for a direct part. |

A counted substitute is measured in **sets**:
`floor(sum(stock[to_part_id]) / to_quantity)`. The allocation draws
`sets × to_quantity` plates in tier order. A label-only edge has
`to_quantity: null`, no count, and no set arithmetic.

The renderer never parses `to_label`. A future edge with a different secondary
part may add `to_parts[]`.

### Added invariant

46. A counted substitute is measured in whole sets from its stored
    `to_quantity`; a label-only edge has no count, and no render-time prose
    parsing occurs.

## Amendment: automatic top-up chain

- **Date:** 2026-12-10
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Design:** [T-041 tiered materials resolver](https://github.com/tayo-boboa/boboalego/blob/main/docs/design/t041-materials-resolver.md) §4.5

A default requirement now fills in this order:

1. the original design's counted stock, up to the required quantity;
2. counted substitutes for the remaining gap, with targets stocked in
   `set_45833` tried first;
3. a household recipe for whatever gap remains;
4. otherwise the shortfall is reported and the child is asked to see the coach.

A substitute is automatic only when its target part is counted; a label-only or
`representation_only` edge is never the default. Within each group the order is
Book 2 stock, relation rank, then the smallest set size, with the stable candidate
ID as the final tie-break. A child's explicit swap still selects one identity and
does not top up.

`Allocation` gains `segments[]`. The top-level total remains in source-part units;
each segment carries its own unit, parts-per-set, and tier contributions.
`shortage_count` now counts requirements with `missing > 0`, matching the save
handoff contract.

### Added invariants

47. A requirement may top up across the original part, substitutes, and one
    household recipe; the plan still never invents a part identity.
48. A Book 2-stocked substitute is tried before a club-only substitute, and both
    are tried before a household recipe or a shortage.
49. An explicit child swap remains a single identity and is never topped up.
