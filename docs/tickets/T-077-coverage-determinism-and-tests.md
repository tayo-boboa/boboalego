# T-077 — Coverage, deterministic rebuild, and full tests

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#81](https://github.com/tayo-boboa/boboalego/issues/81)
- **Parent:** T-070 / [#76](https://github.com/tayo-boboa/boboalego/issues/76)
- **Depends on:** T-075, T-076
- **Spec:** 0017 §4.9, §5, §6; CMP-14, CMP-15, CMP-18
- **Related:** T-069 / [#75](https://github.com/tayo-boboa/boboalego/issues/75) (deterministic visual-description tests)

## Goal

Make the complementary-source integration observable and reproducible: coverage
reports, deterministic rebuilds, compatibility tests, and release tests across
course, family, and child-game consumers.

## Scope

- Add coverage reporting for six source families, snapshots, and 63 candidate
  units, using `covered`, `not_applicable`, `unavailable`, and `needs_review`.
- Add deterministic build/write tests for source families, snapshots, units,
  and crosswalks.
- Add compatibility tests for 1.0 registers and 1.0–1.2 content ontology.
- Add release tests for course, family, and child-game consumers, including all
  six source exclusions and null-caregiver exclusions.
- Add no-mutation tests for source files, manifest, existing registers, T-013,
  and T-041 artifacts.
- Add no-network-at-load tests.
- Run Ruff and strict mypy.
- Do not change source files or existing approved records.

## Acceptance criteria

- [x] Coverage reports account for all six families and all 63 units.
- [x] Unchanged inputs rebuild byte-identically; timestamps do not affect
  canonical output.
- [x] Existing 1.0/1.1/1.2 documents load unchanged.
- [x] Course/family releases return expected eligible records and reasons.
- [x] Child-game release excludes all six families with explicit reasons.
- [x] No source, manifest, T-013, or T-041 artifact changes.
- [x] Full suite, Ruff, and strict mypy pass.
- [x] The spec’s CMP-14, CMP-15, and CMP-18 acceptance evidence is recorded.

## Closeout evidence

- `src/bioglow/complementary_coverage.py` provides the public
  `build/load/write_complementary_coverage` seam. It records family, snapshot,
  and unit coverage with `covered`, `not_applicable`, `unavailable`, and
  `needs_review` statuses, explicit reasons, and crosswalk coverage.
- `scripts/build_complementary_coverage.py` deterministically rebuilds
  `data/ontology/complementary-coverage.json` from the source register and
  semantic units.
- `data/ontology/complementary-coverage.json` — 6 families, 9 snapshots,
  63 units:
  - family statuses: 6 `needs_review`
  - snapshot statuses: 7 `needs_review`, 2 `not_applicable`
    (`XLR-005-S001`, `XLR-006-S001` have no units)
  - unit statuses: 63 `needs_review`
  - crosswalk statuses: 63 `not_applicable` (no crosswalk register populated)
  - unit counts: XLR-001 6, XLR-002 17, XLR-003 10, XLR-004 12, XLR-005 7,
    XLR-006 11
- Rebuilding the artifact from unchanged inputs is byte-identical
  (`17a705b0…` before and after); retrieval timestamps are excluded from the
  canonical report.
- `tests/test_complementary_coverage.py` adds 16 tests covering family/
  snapshot/unit counts, default statuses, unavailable propagation, covered
  fixtures, crosswalk coverage, deterministic build/write/load, timestamp
  independence, loader drift, 1.0 source register and 1.0–1.2 content ontology
  compatibility, no source/manifest/T-013/T-041 mutation, no network at load,
  child-game exclusion of all six families, null-caregiver exclusion, and
  supplemental course release.
- Deterministic source-family, snapshot, unit, and crosswalk write tests already
  exist in `tests/test_complementary_corpus.py` and `tests/test_crosswalks.py`;
  T-077 adds the coverage and crosswalk-write determinism checks.
- Full suite, Ruff, and strict mypy pass. No source, manifest, T-013, T-041, or
  approved spec was changed.

## Blocked by

- None. T-075 and T-076 are complete.
