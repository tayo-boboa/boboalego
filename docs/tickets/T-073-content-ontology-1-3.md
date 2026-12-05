# T-073 — Content ontology 1.3 additive fields and compatibility

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#77](https://github.com/tayo-boboa/boboalego/issues/77)
- **Parent:** T-070 / [#76](https://github.com/tayo-boboa/boboalego/issues/76)
- **Depends on:** T-071, T-072
- **Spec:** 0017 §4.4, §4.5, §4.9; CMP-05, CMP-07, CMP-13, CMP-16
- **Related:** T-048 / [#53](https://github.com/tayo-boboa/boboalego/issues/53), T-064 / [#69](https://github.com/tayo-boboa/boboalego/issues/69) (closed baselines)

## Goal

Extend the content ontology additively to 1.3 with the fields and controlled
values needed for complementary-source units, while keeping 1.0, 1.1, and 1.2
documents loadable and unchanged.

## Scope

- Add source fields: `source_type`, `snapshot_id`, `rights_basis`, `license_id`,
  `attribution`, `redistribution`, `adaptation`, `storage`.
- Add unit fields: `approval_state`, `snapshot_id`, `material_profile`,
  `time_profile`, `age_profile`, `safety_profile`, `adaptation_profile`,
  `game_profile`, `source_use`, `delivery_lane`.
- Add unit types and material classes from spec 0017.
- Add `family_engagement` to consumer uses.
- Add exclusion reason codes from spec 0017.
- Update the JSON schema document and Python loader.
- Do not implement the release seam in this ticket; that is T-075.

## Acceptance criteria

- [ ] Content ontology 1.3 loads with the new fields and controlled values.
- [ ] Content ontology 1.0, 1.1, and 1.2 documents load unchanged without
  guessed fields.
- [ ] Unknown/invalid unit types, material classes, source uses, lanes, and
  reason codes are rejected.
- [ ] `family_engagement` is recognized as a consumer use.
- [ ] Existing Session 5, Book 1, Book 2, and session batches are not rewritten.
- [ ] T-013 ranking/filters and T-041 constraints are unchanged.
- [ ] Schema documentation and loader validation agree.

## Blocked by

- T-071 source/snapshot contract.
- T-072 semantic-unit contract.
