# T-075 — Release seam for course, family, and child-game consumers

- **Milestone:** M3
- **Status:** Done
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

- [x] `course_authoring` returns eligible approved units and explicit
  exclusions with supplemental labels.
- [x] `family_engagement` returns only approved caregiver units; units with
  `controlled_value=null` remain ineligible.
- [x] `child_game_suggestion` returns no complementary-source unit and an
  explicit reason for each exclusion.
- [x] Rights, approval, audience, source-use, lane, material, safety, scoring,
  snapshot, and crosswalk gates are enforced.
- [x] No household/printed/device unit enters T-041.
- [x] T-015 is the only course-plan consumer; no duplicate ticket.
- [x] T-013 and T-041 behavior is unchanged.

## Closeout evidence

- `src/bioglow/content_ontology.py` extends the existing public
  `release_content_batch(...)` seam with optional `semantic_units`,
  `source_register`, and `crosswalks` inputs. Existing ontology-only calls and
  result behavior are unchanged.
- Released semantic records carry `record_type="semantic_unit"`,
  `supplemental=True`, source/snapshot IDs, unit type/title, source use,
  delivery lane, rights/attribution, material/safety/game profiles, and an
  `alignment_status` of `supplemental` or `crosswalk_approved`.
- Gate order returns stable reason codes: `snapshot_unavailable`,
  `approval_missing`, `rights_not_cleared`, `claim_not_approved`,
  `audience_unknown`, `audience_disallowed`, `source_use_not_allowed`,
  `lane_not_eligible`, `material_not_inventory`, `safety_not_reviewed`,
  `scoring_not_allowed`, and `crosswalk_not_approved`.
- `child_game_suggestion` excludes every complementary semantic unit as
  `lane_not_eligible`; no complementary unit can enter T-041.
- `family_engagement` requires `controlled_value=caregiver`, a family source
  use, the family lane, a material profile, reviewed hazards, and no
  source-scored game. `controlled_value=null` remains `audience_unknown`.
- `course_authoring` releases approved coach/learner/mixed units as supplemental
  and only labels `crosswalk_approved` when the unit has an approved, reviewed
  crosswalk; an unresolved crosswalk blocks the course release.
- `tests/test_semantic_release.py` adds 22 tests covering course release,
  candidate exclusion, family caregiver gating, child-game exclusion, source
  rights/approval, snapshot approval, reviewed evidence, source-use/lane,
  material/safety/scoring, crosswalk gating and mismatch, source filters, and
  the real 63-unit corpus.
- Full suite, Ruff, and strict mypy pass. No T-013 ranking, T-041 mechanics,
  source file, manifest, content ontology schema, or approved spec was changed.

## Blocked by

- None. T-073 and T-074 are complete.
