# T-074 — Separate crosswalk register

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#80](https://github.com/tayo-boboa/boboalego/issues/80)
- **Parent:** T-070 / [#76](https://github.com/tayo-boboa/boboalego/issues/76)
- **Depends on:** T-072
- **Spec:** 0017 §4.8, §4.5; CMP-09
- **Related:** T-048 / [#53](https://github.com/tayo-boboa/boboalego/issues/53) (closed baseline); T-015 / [#15](https://github.com/tayo-boboa/boboalego/issues/15) course consumer

## Goal

Add a separate, evidence-bearing crosswalk register that links complementary
semantic units to Guide sessions/outcomes without putting `session_ids` or
`outcome_ids` on the source units.

## Scope

- Define `complementary-crosswalks.json` with `crosswalk_id`, `unit_id`,
  `session_id`, `outcome_ids`, `claim_type`, `review_state`, `approval_state`,
  and evidence (`source_id`, `snapshot_id`, `locator`, `quote_or_paraphrase`).
- Validate dangling unit/session/outcome references.
- Support zero-to-many crosswalks per unit.
- Support explicit `no_direct_outcome`.
- Require reviewed evidence before approval.
- Do not add crosswalks to source units or use keyword/proximity inference.
- Do not merge crosswalk consumption into T-015 in this ticket; T-075 owns the
  release seam and T-015 is the course consumer.

## Acceptance criteria

- [ ] A crosswalk validates and resolves its unit, session, and outcomes.
- [ ] Dangling references are rejected.
- [ ] A unit may have zero or many crosswalks.
- [ ] `no_direct_outcome` is explicit and requires a reason.
- [ ] A crosswalk cannot be approved unless the unit is approved and the
  evidence is reviewed.
- [ ] No `session_ids`/`outcome_ids` appear on semantic units.
- [ ] Unsupported alignment remains absent rather than guessed.

## Blocked by

- T-072 semantic-unit contract.
