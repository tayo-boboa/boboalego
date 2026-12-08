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
are content-pack fields. #95 fixes the `DescribeResult` shape (`matched`,
`ambiguous`, `novel`) and the fallback, not the tuning. No model call is made.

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
