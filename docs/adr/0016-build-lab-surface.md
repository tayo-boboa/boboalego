# ADR-0016: Build Lab engine surface and T-024 boundary

- **Status:** Accepted
- **Date:** 2026-12-08
- **Ticket:** [#95 Define the Build Lab surface and engine boundary](https://github.com/tayo-boboa/boboalego/issues/95)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](0015-buildplan-object.md)

## Context

ADR-0015 fixes one immutable `BuildPlan`, `purpose` as a value, and T-024's
ownership of HTTP, auth, persistence, WIP, and UI. The activity-pattern, age-band,
resolver, and evidence contracts fill the plan's content.

What remained open is the interaction shell: who holds a child's turn state, what
an action is, what a revision does to later choices, and what T-024 calls. The
old T-024 ticket names `src/bioglow/co_creation.py`, so the engine needs a
separate namespace to avoid colliding with T-024's adapter.

## Decision

### One surface, one plan type

The Build Lab is one surface. `purpose` is `game` or `experiment`, a value on the
plan, not a route, a screen, or a second type. A separate lab surface would
duplicate choices, materials, save, and evidence review, and would force two
renderers and two test suites. Experiments join later as a purpose value with no
migration.

### A pure reducer owns the turn state

```text
start_session(request) -> BuildLabSession
apply_action(session, action) -> BuildLabSession
```

`BuildLabSession` is a frozen, serializable value. The engine keeps no session in
memory. T-024 holds or persists it. A transition is deterministic and replayable.

### The draft is a value; T-024 owns it

`BuildDraft` is an engine-defined, time-free value:

- session number, purpose, pattern, seed, effective age band;
- `choice_path` and `material_choices`;
- `plan_id`, `plan_version`, `plan_hash`, content version, inventory snapshot ID.

T-024 owns storage, mutation, the draft ID, the WIP limit, and save state. The
engine reads a prior draft and returns a new value; it never writes.

### Actions split by state ownership

| Action | Owner |
|---|---|
| Choose a suggestion | Engine |
| Describe a game | Engine |
| Answer a turn | Engine |
| Swap material | Engine |
| Ask why | Engine query |
| Revise an earlier choice | Engine |
| Mark a step done | T-024 |
| Save | T-024 |
| Resume | T-024 calls `start_session(prior_draft)` |

`ask why` is a query, not a transition. Progress and persistence never enter the
immutable plan.

### Revision truncates and replays

Changing turn *N* drops choices after *N*; the child re-answers them. Material
choices survive only when the same `requirement_id` and `part_id` still exist
after the recompose. The old plan is not mutated; history is T-024's.

### A preview plan exists before the last turn

A plan is composed after the pattern's `preview_after_turn` (default 2), so turn
three can change materials. Every later answer recomposes. The turn counter
limits questions, not compositions. A material swap does not consume a turn.

### Team profiles are the most restrictive profile

A team resolves to the youngest member's band and the union of declared
allergens. The plan records that band, so turn counts and choices use it.
`render_child(plan, band)` can still render any band for an individual child. No
`mixed` band is added.

### Free-text values are content

The mapping algorithm is #142's. `mapping_threshold` and per-pattern `synonyms`
are content-pack fields; composition `keywords` join the same score so new games
do not need a code change to be discoverable. Phrases outweigh single words, and
the winner must clear the confidence floor or the result is `ambiguous` with the
top two games. #95 fixes the `DescribeResult` shape (`matched`, `ambiguous`,
`novel`) and the fallback, not the tuning. No model call is made.

A `novel` result is not guessed from a hardcoded frame. `capabilities.py`
indexes every authored supplement build by a reviewed function profile and by
its parts and availability, then ranks builds for the free text. The closest
build that maps to an existing composition becomes the frame; the result records
`nearest_build_id`, `nearest_build_title`, and `nearest_build_score`. It also
returns a `ranking` of the grounded component segments — build ID, pages,
capabilities, and stable step IDs — so the UI reasoning agent can see how each
candidate build would use the request. A named
build with no authored composition is wrapped as a `build_case`: the source
pages and part rows become the plan, and the final source verification becomes
the test. Capabilities are a finite function vocabulary, not a synonym per game
noun.

A build case is not generated geometry. It is the authored guide played under
the normal four-turn shape. That keeps the plan source-backed while letting the
corpus grow beyond the hand-written compositions. A build case must still pass
the usual part resolution and safety checks. Corpus selection also requires the
build to have part rows and at least half of those parts available after
substitutions; an incomplete named build falls back to a similar build, with the
child's wording kept as an `Extra`. Substitute lookup counts stock in every
snapshot tier, including `set_45833`, so a part missing from the club tiers can
still resolve through a Book 2 design. A default requirement first takes the
original part's counted stock, then tops up from counted substitutes (Book 2
stock first), then a household recipe, and only then reports a shortage and asks
the coach. A small reviewed set of build phrases — such as `spot who` for
Detecting Motion — also counts as evidence; these are build-level aliases, not a
general synonym table.

Guide prose can be transcribed into part rows before a human has confirmed the
part identities. Those rows live in
`data/ontology/supplement-build-parts-provisional.json`. The owner reviewed and
approved them on 2026-12-10, so they now carry `review_state=reviewed` and
`approval_state=approved` while the original confidence bands stay visible. The
Build Lab loader merges them; the reviewed parts artifact, the acceptance gate,
and the publication manifest never see them.

Book 1's tree needs a second kind of data. The printed Book 2 inventory lists
element IDs, while stock and part rows use design IDs. A crosswalk artifact
(`data/ontology/book2-element-crosswalk.json`) resolves 274 of 277 elements
against the public Brickset catalogue and rolls them up to 169 designs. The
owner reviewed and approved the crosswalk on 2026-12-10; the three elements with
no Brickset design ID stay explicitly unresolved. The default environment folds
that roll-up into the `set_45833` tier of the curriculum snapshot, netting out
`main_inventory` so the same physical set is never counted twice, and
`inventory_from_book2()` still exposes the complete set as a stand-alone
snapshot. Book 1 therefore plays on the default snapshot, and every build's
substitute check can draw on Book 2 stock. Because the crosswalk is approved,
the tier is no longer reported in the snapshot's `unreviewed_tiers`.

### Two typed views

```text
render_child(plan, band) -> ChildView
render_coach(plan) -> CoachView
```

The child view cannot carry coach-only locators, badges, resolutions, or
suppressed claims. A separate return type makes the leak impossible by
construction. They share a small `PlanSummary`.

### Resume by what changed

| Change | Result |
|---|---|
| Nothing | Same `plan_id`, same `plan_version`; the recomposed hash matches. |
| Inventory snapshot changed | Same `plan_id`; `plan_version + 1`; `inventory_changed` diagnostic. |
| Content version changed | New `plan_id`; version 1; `content_changed` diagnostic. |
| Choice path changed | New `plan_id`; version 1. |
| Snapshot missing | `inventory_missing`; no plan. |

`plan_id` keeps ADR-0015's hash inputs. The inventory snapshot is not in the hash;
a stock change moves the version, not the plan identity.

### Public surface

```text
src/bioglow/build_lab/
  __init__.py     # public exports
  types.py        # request, session, draft, actions, errors
  session.py      # start_session, apply_action, revise
  compose.py      # compose_plan
  view.py         # render_child, render_coach
  explain.py      # explain
```

| Public name | Signature |
|---|---|
| `start_session` | `BuildLabRequest -> BuildLabSession` |
| `apply_action` | `(BuildLabSession, BuildLabAction) -> BuildLabSession` |
| `compose_plan` | `BuildLabSession -> BuildPlan` |
| `render_child` | `(BuildPlan, AgeBand) -> ChildView` |
| `render_coach` | `BuildPlan -> CoachView` |
| `explain` | `(BuildPlan, subject_id, audience) -> Explanation` |

Actions: `ChooseSuggestion`, `DescribeGame`, `AnswerTurn`, `SwapMaterial`,
`ReviseTurn`.

`BuildLabError` codes: `invalid_action`, `unknown_seed`, `unsupported_band`,
`content_missing`, `content_invalid`, `stale_draft`, `inventory_missing`.

## Consequences

- T-024's `src/bioglow/co_creation.py` becomes its adapter; the engine lives in
  `src/bioglow/build_lab/`.
- The turn rules are enforced once, not reimplemented in the UI.
- Every transition and resume path is testable without HTTP or a database.
- A coach-only field cannot reach a child route through a shared view model.
- A stock change revisions a saved plan without breaking its identity; a content
  or choice change creates a new plan.
- The free-text threshold and keywords remain content work; the interface is
  fixed now.
- No code, data, or release state changes in this ticket.

## Amendment: optional text-generation adapter

- **Date:** 2026-12-08
- **Ticket:** [#99 Define the optional text-generation adapter and cost boundary](https://github.com/tayo-boboa/boboalego/issues/99)
- **Design:** [T-041 optional text-generation adapter](https://github.com/tayo-boboa/boboalego/blob/main/docs/design/t041-text-generation-adapter.md)

### Surface

The engine gains two pure helpers and a protocol. It never calls a model.

| Public name | Signature |
|---|---|
| `collect_text_fields` | `(ChildView, TextPolicy) -> TextRequest \| None` |
| `apply_text_overlay` | `(ChildView, TextResult) -> ChildView` |
| `TextAdapter` | `adapt(TextRequest) -> TextResult` (implemented outside the engine) |

`collect_text_fields` returns `None` when generation is disabled. The adapter is
post-composition; `compose_plan`, the resolver, and `render_child` never see it.

### Types

- `TextRequest`: `plan_id`, `plan_version`, `age_band`, `policy`, `fields[]`.
- `TextField`: `field_id`, `kind`, `authored_text`, `authored_speech`,
  `max_words`, `claims[]`, `allowed_facts[]`, `context`.
- `TextResult`: `status` (`ok`/`fallback`), `overlay`, `usage`,
  `fallback_reason`.
- `TextGenerationUsage`: per-call records and per-plan totals (`adapter_id`,
  `model`, tokens, estimated cost, latency, status, caps, `budget_status`).

### Allowlist and post-check

Allowed kinds: title, summary, turn prompt, choice label, transition,
encouragement. Never: step instruction, verification, safety, rationale,
material, quantity, placement, provenance, citations, labels, review states,
costs, or scores.

`apply_text_overlay` rejects an overlay that adds a field, drops a field, exceeds
`max_words`, adds a number/part label outside `allowed_facts`, changes a claim
ID, or introduces a banned label or source token. A rejected overlay is a
fallback; the authored view ships.

### Default and cost

Generation is off by default; a `NullTextAdapter` raises if called. A child
cannot enable it. Cost is a coach-only sidecar, not a `BuildPlan` field, and it
uses `Settings.monthly_cap_usd` plus a per-plan cap. Timeout, error, invalid
overlay, or budget exhaustion falls back to authored copy.

### Added invariants

34. The adapter is post-composition and never changes a plan fact.
35. Generation is off by default, and the deterministic path makes zero model
    calls.
36. Only allowlisted text fields are sent; the authored copy is always retained.
37. Model usage is recorded per call and per plan in a coach-only sidecar, never
    in the plan.
38. A fallback, timeout, error, or budget exhaustion ships the authored copy and
    no child-facing error.

## Amendment: save and WIP handoff

- **Date:** 2026-12-08
- **Ticket:** [#100 Define the T-024 save/WIP handoff contract](https://github.com/tayo-boboa/boboalego/issues/100)
- **Design:** [T-041 save and WIP handoff](https://github.com/tayo-boboa/boboalego/blob/main/docs/design/t041-save-wip-handoff.md)

### Surface

The engine gains one pure function; save and WIP remain T-024's.

| Public name | Signature |
|---|---|
| `build_save_payload` | `BuildLabSession -> SavePayload` |

It is allowed only when `session.state == ready`; otherwise it raises
`BuildLabError("invalid_action")`. It writes nothing and checks no WIP.

### `SavePayload`

| Field | Type | Meaning |
|---|---|---|
| `plan` | `BuildPlan` | The immutable snapshot: title, session, band, requirements, candidates, steps, provenance, `Extra`, safety, allocations, review. |
| `draft` | `BuildDraft` | The choice/material identity and resume record. |
| `summary` | `SaveSummary` | A derived list card. |
| `text_generation` | object \| null | Optional `{ overlay, usage }` from the text adapter. |

`SaveSummary` carries `plan_id`, `plan_version`, `plan_hash`, `title`, `purpose`,
`age_band`, `session_number`, `content_version`, `inventory_snapshot_id`,
`requirement_count`, `step_count`, `chosen_material_count`, `extra_count`,
`shortage_count`, and `ask_coach_count`. It contains no child name, WIP count,
cost, or progress.

### Ownership

- T-024 persists the plan, draft, summary (optional cache), text-generation
  sidecar, and its own draft ID, profile reference, timestamps, WIP count, save
  state, and step progress.
- The engine recomputes the child/coach views, speech, and session state.
- T-024 checks the WIP limit before saving. A blocked third item leaves the
  draft in memory; the engine is not called and the plan does not change.
- A saved item is never overwritten silently. T-024 decides whether a resume
  produces a new item or a new version, subject to WIP.
- A saved `Extra` keeps `extra: true`, `child_extra` provenance,
  `applies_to_step_id`, and `replaces`; the `Your idea:` label is derived. The
  Extra has no source citation; the modified source step keeps its own.

### Added invariants

39. Save is T-024's; the engine has no save action, saved state, or WIP field.
40. `build_save_payload` is pure and allowed only at `ready`.
41. The plan is persisted as an immutable snapshot; the draft is the resume
    identity.
42. Views, speech, and session state are recomputed, not persisted.
43. WIP count and progress never enter the plan, draft, or summary.
44. A blocked third item or a save failure leaves the draft intact and does not
    increment WIP.
45. One plan and one draft type serve games and experiments; `purpose` is a
    value.

## Amendment: grounded segments and wording adaptation

- **Date:** 2026-12-10
- **Design:** [T-041 grounded game segments](https://github.com/tayo-boboa/boboalego/blob/main/docs/design/t041-game-blueprint-adapter.md)

The build logic grounds a game before any model is involved. It finds the
closest reviewed build, cuts a contiguous segment of its instruction pages — or
grounds the whole build when the request names gameplay beats — and resolves the
segment's part rows with the existing resolver. The result is a reviewed
`GameBlueprint`.

An optional reasoning agent may then adapt the wording only: title, summary,
goal, rules, the existing steps, and the test. It cannot add, remove, or reorder
a step or a part. The adapted step keeps its grounded page provenance and gains
an `Adapted wording` marker, so the plan remains `build_backed` and `reviewed`
while the coach can see what changed.

- A part row is one design ID from the reviewed catalog. A composite source
  label such as `3022 or 3023` is rejected, not guessed.
- The segment finder is deterministic: capability and text score, a reviewed
  family, page scores, and a contiguous window. A preferred seed boosts its
  source build, so the grounded build matches the routed seed. Routing skips a
  build with no readable page records, so the seed it names is one grounding can
  honour.
- Families are data in `data/ontology/game-families.json`. Phrases, words, and
  capability overlap all contribute. A single shared capability is below the
  routing threshold, and a preferred build or seed is a score boost, not an
  override; capability and text evidence can still win. A family may declare
  `whole_build` when its game needs the complete model rather than a focused
  fragment.
- The capability lexicon is intentionally rich for grade 2-7 language. It stays
  a finite, reviewed function vocabulary; it is not a model-generated synonym
  list.
- A part row's `confidence_band` survives grounding. A `below_threshold` part is
  not an automatic direct match, so the resolver asks the coach.
- The adaptation validator requires the same step IDs in the same order.
- The default provider is null, so the deterministic path makes no model call.
- The provider returns wording data, never a plan; the engine keeps the pure
  validation and resolution step.

### Added invariants

50. Build logic grounds the parts and the step order before an agent is involved.
51. One part row is one design ID; a source choice label is never a part.
52. An agent may adapt wording only; it cannot add, remove, or reorder a step or
    a part.
53. A grounded segment keeps its page provenance; an adaptation adds an
    `Adapted wording` marker.
54. Every blueprint source uses the shared resolver and allocations.
55. The default blueprint provider is null and makes no model call.
