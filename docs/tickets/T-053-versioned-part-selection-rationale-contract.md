# T-053 — Add the versioned part-selection rationale contract

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#58](https://github.com/tayo-boboa/boboalego/issues/58)
- **Parent:** T-052 / #57
- **Depends on:** None (T-040, T-044, T-045 are complete)
- **Spec:** 0013 v0.2; SPO-17..SPO-24
- **Seam:** `load_vocabulary(path)`

## What to build

Let the part registry represent a source-grounded reason why a particular part occurrence was selected for a build step, separately from the part's general capability and its function-in-build. Preserve version 0.2 seed compatibility while adding v0.3 rationale and evidence-bearing step-to-session records.

## Acceptance criteria

- [x] A `PartSelectionRationale` has a stable ID and links to a contextual occurrence and source build step.
- [x] Rationale records preserve the step goal, concise reason, optional supported basis/function claim references, source evidence, claim type, and review state.
- [x] Session use is an evidence-bearing step-to-session link; occurrences inherit it through `used_in_step`.
- [x] Outcome IDs are optional and evidence-backed; unsupported mappings remain explicit no-direct-outcome/unresolved values.
- [x] Rationales can exist when `concept_id` is unresolved, without inventing a canonical identity.
- [x] Incidental mentions/anchors do not gain rationales; repeated parts are grouped only with source-supported quantity and rationale.
- [x] Existing v0.2 seeds load unchanged; v0.3 seeds load rationales and session links.
- [x] Duplicate IDs, dangling local references, missing evidence, invalid claim/review states, and malformed session/outcome links fail with descriptive validation errors.
- [x] Tests exercise the public `load_vocabulary(path)` boundary and deterministic registry output.

## Implementation notes

- `PartSelectionRationale`, `FunctionClaimRecord`, and `StepSessionLink` live in `src/bioglow/vocabulary/registry.py`; the public seam remains `load_vocabulary(path)`.
- `basis_claim_ids` resolve against a deterministic namespace built from declared concept/element/occurrence claims. `function_claim_id` resolves against optional `function_claims` records for the same occurrence.
- `session_ids_for_step` and `session_ids_for_occurrence` expose inherited session use; session IDs are never stored on `PartConcept`.
- Coverage lives in `tests/test_selection_rationale.py` (32 tests). Full suite, Ruff, and strict mypy pass.
- The Bag 7 data population and retrieval projection remain T-054.

## Blocked by

None (can start immediately).
