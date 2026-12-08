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
| `tier` | `main_inventory` \| `set_45345` \| `set_45401` \| `supplement` \| `household` | Source tier. |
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
