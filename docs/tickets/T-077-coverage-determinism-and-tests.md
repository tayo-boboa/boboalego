# T-077 — Coverage, deterministic rebuild, and full tests

- **Milestone:** M3
- **Status:** Todo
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

- [ ] Coverage reports account for all six families and all 63 units.
- [ ] Unchanged inputs rebuild byte-identically; timestamps do not affect
  canonical output.
- [ ] Existing 1.0/1.1/1.2 documents load unchanged.
- [ ] Course/family releases return expected eligible records and reasons.
- [ ] Child-game release excludes all six families with explicit reasons.
- [ ] No source, manifest, T-013, or T-041 artifact changes.
- [ ] Full suite, Ruff, and strict mypy pass.
- [ ] The spec’s CMP-14, CMP-15, and CMP-18 acceptance evidence is recorded.

## Blocked by

- T-075 release seam.
- T-076 populated source families and units.
