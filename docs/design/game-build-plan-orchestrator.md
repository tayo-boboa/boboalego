# Game Build Plan orchestrator

- **Status:** Implemented seam; wording adapter still optional.
- **Date:** 2026-12-11
- **Related:** `t041-build-lab-surface.md`, `t041-game-blueprint-adapter.md`,
  `t041-household-catalogue.md`, `src/bioglow/build_lab/game_plan.py`.

## 1. Why this layer exists

The Build Lab can ground one reviewed build segment at a time. A child's game
often does not match one build: "pick up a dead animal and take it to the vet"
needs a lift, a grabber, and something that moves. The orchestrator's job is to
turn that request into component jobs, send one explicit retrieval query per
job, and compose the grounded results.

The engine still owns the facts. The orchestrator may choose, order, and explain
components. It may not invent a part, a design ID, or a source step.

## 2. Parse before retrieve

`parse_game_request()` produces a `GameIntent`:

- `capabilities`: reviewed function words from the idea and the family table.
- `roles`: the component jobs, in a stable order.
- `queries`: one `RetrievalQuery` per required role.
- `load`, `transport`, `passenger`, `explicit_builds`, and notes.

A query is deliberately **not** the child's whole sentence. For example:

```text
idea:   "a game to pick up dead animals for disposal"
lift:   "lift raise hoist crane"              capability=lift
hold:   "grab grip claw grabber hold"          capability=hold
roll:   "cart wheels axle roll transport"      capability=roll
```

The query is sent to `rank_segments(..., capabilities={capability})`. A build
must actually carry that capability; a text-score-only match is discarded.

Passenger requests are special-cased: "pick up friends" goes to the bus/vehicle
guides, not the cargo-lift guides.

## 3. Strategies

The plan exposes four strategies:

- `core`: start from the closest single guide that covers at least two jobs,
  then add only the missing jobs.
- `split`: one component per job. This is the fallback when no single guide
  covers enough.
- `simple`: one reviewed build, with a shorter page window.
- `bigger`: split plus an optional base or path.

The child chooses the strategy. The default is a hint, not a cage.

## 4. Grounding rules

- A part must be a reviewed design ID. `known_plan_part_ids()` checks this.
- A build step is copied from a grounded segment and marked `source=build`.
- A join between two guides is marked `source=integration` and
  `review_state=needs_coach_review`. It names the components it connects and
  says why it is a proposal.
- With `split`, a component that covers another required job is ranked below a
  component that does only the requested job.
- A build with more than two missing parts is ranked below a slightly
  lower-scoring build that the club can actually build.

## 5. Household conversions

`HouseholdRecord.conversion_steps` holds the authored steps for turning a
household item into the part the build needs. A plan may show an optional swap
even when the part is present; the conversion is marked `needed` only when the
part is missing or the household candidate is already chosen. A needed
conversion becomes a child question before approval.

## 6. Questions and approval

The plan asks one question at a time and stores answers in the plan. Questions
cover strategy, missing-part household swaps, the load, the goal, and how to
try a join. `can_approve` is false while a strategy or household question is
open. Approval is explicit and is returned in the plan; it does not mutate the
grounded source data.

## 7. API surface

- `POST /api/game-lab/plan` — parse, retrieve, compose, answer, or approve.
- `POST /api/game-lab/intent` — facilitator view of the parse and queries.
- `POST /api/game-lab/describe` — legacy single-segment candidate list.

The plan response includes `plan`, `reply`, and `next_question`. The plan
serializes every component, step, part, household conversion, integration
proposal, alternative, caveat, and the reasoning trace.

## 8. Non-goals

- The orchestrator does not create a new build guide.
- It does not turn a model's prose into a step.
- It does not silently mark a join or household swap as reviewed.
- It does not store a server-side session yet; the client can resend answers.
