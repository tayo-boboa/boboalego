# T-049 — Map Session 5 slides to Guide outcomes and teaching intent

- **Milestone:** M3
- **Status:** Done — data and tests complete; Session 5 annotations coach-signed-off as `reviewed`
- **GitHub issue:** [#54](https://github.com/tayo-boboa/boboalego/issues/54)
- **Parent:** T-047 / #52
- **Depends on:** T-048
- **Spec:** 0014; CIO-02..CIO-05, CIO-08

## What to build

Populate the complete Session 5 slide deck with source-located, structured pedagogical intent and connect it to corresponding Guide-sourced learning outcomes, philosophy, and sequence. Keep educator intent separate from supported assistant request intents, and distinguish source-stated timing from reviewed estimates. Also record the Guide’s facilitator stance so the assistant supports rather than answers for the team.

## Acceptance criteria

- [x] Every Session 5 slide has exactly one primary pedagogical-intent value and the required what/how/sequence-role/learner-action fields.
- [x] Each slide links to one or more Guide-sourced outcomes or has an explicit `no_direct_outcome` state with rationale.
- [x] Source order, transitions, and explicit timing are represented with evidence; estimates remain separate and reviewed.
- [x] Supported assistant request intents are stored separately from pedagogical intent.
- [x] Source conflicts and unsupported/ambiguous values remain explicit rather than guessed.
- [x] The Session 5 data validates through the public ontology loader.
- [x] The program records a Guide-grounded facilitator policy and every slide carries appropriate facilitation moves.

## Closeout evidence

- `data/ontology/session-5.json` — program purpose, two source records with manifest hashes, one `session-5` with two Guide p18 outcomes, and 12 slide units (one per `slides-5` chunk) with structured intent, outcome links, assistant intents, locators, and timing.
- Program-level `facilitation` policy grounded in Guide pp4/9: `stance: facilitator`, all 11 controlled moves, `give_answer`/`take_over`/`solve_for_child` avoided; every slide carries contextual facilitation moves.
- `tests/test_session_5_ontology.py` — 12 tests covering load/version, source authority, the two Guide outcomes + locators, per-slide intent completeness, outcome-or-no-direct-outcome rule, explicit review state, intent separation, timing separation, source order, stable IDs, and facilitation policy/moves.
- Contract prefactor: `Outcome.locator` added to the T-048 loader, JSON Schema, and tests so Guide outcomes retain their page/chunk evidence.
- Contract extension: `FacilitationPolicy` (`facilitation` + per-unit `facilitation_moves`) added to the loader, JSON Schema, and contract tests.
- Review status: coach reviewed and signed off all 12 Session 5 slide annotations; unit `review_state` is now `reviewed`. Guide outcome text, timing, and facilitation policy remain `source_stated`; no timing estimates were invented.
- Full suite, Ruff, and strict mypy pass.

## Blocked by

- T-048 — Define and validate the content ontology contract. (done)
