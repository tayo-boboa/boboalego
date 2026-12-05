# T-075 — Release seam for course, family, and child-game consumers

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#83](https://github.com/tayo-boboa/boboalego/issues/83)
- **Parent:** T-070 / [#76](https://github.com/tayo-boboa/boboalego/issues/76)
- **Depends on:** T-073, T-074
- **Spec:** 0017 §4.7, §4.5; CMP-10..CMP-13, CMP-16
- **Related:** T-048 / [#53](https://github.com/tayo-boboa/boboalego/issues/53) (release seam baseline); T-015 / [#15](https://github.com/tayo-boboa/boboalego/issues/15) (course consumer); T-041 / [#41](https://github.com/tayo-boboa/boboalego/issues/41) (unchanged)

## Goal

Extend the public release seam so approved complementary units can reach
course-authoring and family-engagement consumers, while all six source families
remain excluded from child game suggestions by default.

## Scope

- Add `family_engagement` as a consumer use.
- Release approved coach/learner/mixed units for `course_authoring` with visible
  supplemental labelling.
- Release only approved `controlled_value=caregiver` units for
  `family_engagement`, with optional framing and no required participation.
- Exclude all six source families from `child_game_suggestion` with stable
  reason codes.
- Add reason codes for lane, source use, rights, approval, material, safety,
  scoring, snapshot, and crosswalk.
- Merge course-authoring consumption into T-015/#15; do not create a duplicate
  course-plan consumer ticket.
- Do not change T-041 mechanics or T-013 ranking/filters.

## Acceptance criteria

- [ ] `course_authoring` returns eligible approved units and explicit
  exclusions with supplemental labels.
- [ ] `family_engagement` returns only approved caregiver units; units with
  `controlled_value=null` remain ineligible.
- [ ] `child_game_suggestion` returns no complementary-source unit and an
  explicit reason for each exclusion.
- [ ] Rights, approval, audience, source-use, lane, material, safety, scoring,
  snapshot, and crosswalk gates are enforced.
- [ ] No household/printed/device unit enters T-041.
- [ ] T-015 is the only course-plan consumer; no duplicate ticket.
- [ ] T-013 and T-041 behavior is unchanged.

## Blocked by

- T-073 ontology 1.3.
- T-074 crosswalk register.
