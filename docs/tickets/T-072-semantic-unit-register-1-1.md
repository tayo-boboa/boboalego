# T-072 — Semantic-unit register 1.1 with structured profiles

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#78](https://github.com/tayo-boboa/boboalego/issues/78)
- **Parent:** T-070 / [#76](https://github.com/tayo-boboa/boboalego/issues/76)
- **Depends on:** T-071
- **Spec:** 0017 §4.3, §4.5, §4.9; CMP-04, CMP-06, CMP-17
- **Related:** T-065 / [#71](https://github.com/tayo-boboa/boboalego/issues/71), T-066 / [#73](https://github.com/tayo-boboa/boboalego/issues/73), T-067 / [#72](https://github.com/tayo-boboa/boboalego/issues/72) (closed baselines)

## Goal

Extend the semantic-unit register additively to 1.1 so that complementary-source
activities, lessons, games, challenges, and practices carry structured material,
time, age, safety, accessibility, and game metadata, with `approval_state`
separate from `review_state`.

## Scope

- Add `snapshot_id`, `approval_state`, `material_profile`, `time_profile`,
  `age_profile`, `safety_profile`, `adaptation_profile`, `game_profile`,
  `source_use`, and `delivery_lane`.
- Add unit types `lesson`, `activity`, `game`, `challenge`, `practice`, `story`,
  `template`, `reference`, `family_prompt` (existing types remain).
- Keep units source-only: no `session_ids` or `outcome_ids`.
- Keep flat `scoring`, `points`, and `t041_eligible` rejected; scoring is nested
  in `game_profile.scoring_policy` so the T-067 family loader remains compatible.
- Keep family units at `controlled_value=null` until caregiver review.
- All new units start `review_state=needs_review` and
  `approval_state=candidate`.
- Do not populate the 63 units in this ticket; that is T-076.

## Acceptance criteria

- [x] A 1.1 unit validates with a source/snapshot reference and exact locator.
- [x] Existing 1.0 semantic-unit registers load unchanged.
- [x] Material, time, age, safety, accessibility, and game profiles use
  controlled/validated values; unknown source values remain `null`.
- [x] `approval_state=approved` is rejected without reviewed evidence and a
  named reviewer.
- [x] `session_ids`/`outcome_ids` and flat scoring/points fields are rejected.
- [x] Family units with `controlled_value=null` remain ineligible for family
  release.
- [x] Rebuilds are deterministic and do not mutate source files.

## Closeout evidence

- `src/bioglow/coach_archive_annotations.py` adds the additive 1.1
  `AnnotatedSourceUnit` fields, profile validators, source-family/snapshot
  resolution, approval/review separation, forbidden-field rejection, and the
  `load_semantic_units` / `write_semantic_units` public seams.
- `tests/test_semantic_units.py` adds 8 tests covering valid profiles,
  unknown-audience family units, snapshot resolution, profile enums, flat
  scoring/alignment rejection, approval evidence/reviewer, deterministic
  round-trip, and 1.0 serialization compatibility.
- Existing 1.0 coach, learner, and family annotation tests still pass.
- Full suite passes; Ruff passes; mypy passes for
  `coach_archive_annotations.py`. No source file, manifest, T-013, or T-041
  artifact was modified.

## Blocked by

- None for the contract. T-076 owns population of the 63 units.
