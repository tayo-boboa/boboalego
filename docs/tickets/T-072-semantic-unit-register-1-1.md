# T-072 — Semantic-unit register 1.1 with structured profiles

- **Milestone:** M3
- **Status:** Todo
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

- [ ] A 1.1 unit validates with a source/snapshot reference and exact locator.
- [ ] Existing 1.0 semantic-unit registers load unchanged.
- [ ] Material, time, age, safety, accessibility, and game profiles use
  controlled/validated values; unknown source values remain `null`.
- [ ] `approval_state=approved` is rejected without reviewed evidence and a
  named reviewer.
- [ ] `session_ids`/`outcome_ids` and flat scoring/points fields are rejected.
- [ ] Family units with `controlled_value=null` remain ineligible for family
  release.
- [ ] Rebuilds are deterministic and do not mutate source files.

## Blocked by

- T-071 source/snapshot register contract.
