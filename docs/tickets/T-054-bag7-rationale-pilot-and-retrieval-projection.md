# T-054 — Populate Bag 7 rationales and project them for retrieval

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#59](https://github.com/tayo-boboa/boboalego/issues/59)
- **Parent:** T-052 / #57
- **Depends on:** T-053
- **Spec:** 0013 v0.2; SPO-18, SPO-20..SPO-27

## What to build

Enable the companion to find and explain source-supported part-selection reasons in the Book 2 Bag 7 Lift Research Device, while retaining source-located installation steps and the Session 5 curriculum connection. The projection feeds the existing hybrid-retrieval path; it does not change ranking.

## Acceptance criteria

- [x] The Bag 7 pilot uses production source build records and Guide/slide crosswalk evidence; T-045's hand-curated fixture is test reference only.
- [x] Selection rationales are recorded only where the instructions state or reviewed evidence supports why a part is chosen; other occurrences remain explicitly unresolved or have no rationale claim.
- [x] Step-to-Session 5 and rationale-to-outcome links cite their own supporting curriculum evidence.
- [x] Installation answers use source-located actions and relations from the actual step sequence, not generalized free-floating LEGO tips.
- [x] A deterministic text/metadata projection exposes approved rationale claims through the existing build-step retrieval unit with claim IDs and locators.
- [x] Retrieval examples can find an explicit rationale (e.g. the motor powering the lift) and return its source step; unsupported rationales remain suppressed.
- [x] T-041 can consume approved rationale and installation facts under its existing constraints, without new game mechanics.

## Progress

- `data/ontology/bag7-selection-rationales.json` records 12 production Book 2 Bag 7 steps, 10 source-stated rationales, 10 function claims, and 12 step-to-Session 5 links.
- Steps 1.1 (tan 2x8 plate) and 30 (platform pin) deliberately carry no rationale; the consumer layer reports `unknown` while still inheriting `session-5`.
- Every rationale span and occurrence label is checked against the tracked build PDF; every step ID is a real production `chunk_id`.
- The 8 reviewed `build_step` units in `data/ontology/session-5.json` are all covered; the four additional pilot steps inherit Session 5 through the Guide outcome evidence.
- `project_selection_rationales(registry, chunks)` appends deterministic rationale text and metadata (`selection_rationale_ids`, function claim IDs, outcome IDs, session IDs, review states, and evidence locators) to the existing build-step chunk.
- Only child-facing claims are projected; a `needs_review` rationale leaves the step chunk unchanged.
- `tests/test_bag7_selection_pilot.py` and `tests/test_selection_projection.py` cover grounding, suppression, deterministic projection, and FTS retrieval of the motor rationale.
