# T-074 — Separate crosswalk register

- **Milestone:** M3
- **Status:** Done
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

- [x] A crosswalk validates and resolves its unit, session, and outcomes.
- [x] Dangling references are rejected.
- [x] A unit may have zero or many crosswalks.
- [x] `no_direct_outcome` is explicit and requires a reason.
- [x] A crosswalk cannot be approved unless the unit is approved and the
  evidence is reviewed.
- [x] No `session_ids`/`outcome_ids` appear on semantic units.
- [x] Unsupported alignment remains absent rather than guessed.

## Closeout evidence

- `src/bioglow/crosswalks.py` adds the separate 1.0 crosswalk register with
  stable IDs, unit/session/outcome resolution, explicit `no_direct_outcome`,
  evidence validation, approval gating, and deterministic write/load seams.
- `tests/test_crosswalks.py` adds 6 tests covering valid loads, dangling
  unit/session/outcome references, explicit no-direct-outcome, approved-unit and
  reviewed-evidence gating, duplicate IDs, and deterministic round trips.
- Crosswalks remain outside semantic units; no `session_ids`/`outcome_ids` are
  added to source units.
- Full suite passes; Ruff passes; mypy passes for `crosswalks.py`. No source,
  manifest, T-013, T-015, or T-041 artifact was modified.

## Blocked by

- None for the register. T-075 owns release-seam consumption; T-015 remains the
  course consumer.
