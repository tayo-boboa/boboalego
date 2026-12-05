# T-079 — Rework Session 5 pilot with complementary registry and annotations

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#86](https://github.com/tayo-boboa/boboalego/issues/86)
- **Parent:** T-047 / [#52](https://github.com/tayo-boboa/boboalego/issues/52)
- **Depends on:** T-047, T-071, T-076, T-078
- **Spec:** 0014A; 0014 CIO-02..CIO-13; 0017 CMP-08, CMP-14, CMP-17
- **Related:** T-048–T-051 (original pilot, unchanged); T-075 release seam;
  T-077 coverage

## Goal

Rework the T-047 content-ontology pilot around the updated complementary
registry and the new page/image/region annotations, without rewriting the
approved Session 5 1.0 record or inventing Session 5 outcome links.

## Scope

- Add a page → region hierarchy to the content-ontology loader and schema.
- Build a new 1.3 pilot instance from `session-5.json`, the complementary source
  register, and `complementary-page-annotations.json`.
- Add six family sources and nine snapshot sources as supplemental metadata-only
  records.
- Add the 63 semantic registry units with source/snapshot IDs, source use,
  delivery lane, and structured profiles, without inventing intent or outcomes.
- Add 141 page units and 103 region units with page locators, hashes, normalized
  bounds, labels, and explicit `no_direct_outcome` rationales.
- Add a `supplemental` coverage entry for all 307 complementary units.
- Keep `session-5.json`, source files, manifest, T-013, and T-041 unchanged.

## Acceptance criteria

- [x] The loader and schema accept `page → region` parentage with page locators;
  existing slide → region behavior is unchanged.
- [x] The new pilot loads as content ontology 1.3.
- [x] Six family sources and nine snapshot sources resolve to the registry with
  exact snapshot hashes and rights/storage metadata.
- [x] All 63 semantic registry units, 141 page units, and 103 region units are
  present and source-located.
- [x] Every complementary region has a page parent, normalized bounds, a visible
  message, and `no_direct_outcome=true` with a rationale.
- [x] No complementary unit has a Session 5 outcome or session ID.
- [x] The supplemental coverage entry accounts for all 307 complementary units.
- [x] The approved Session 5 sources, outcomes, and original units are preserved.
- [x] Rebuilds are byte-identical and do not mutate inputs.
- [x] Full suite, Ruff, and strict mypy pass.

## Closeout evidence

- `src/bioglow/content_ontology.py` and
  `src/bioglow/assets/content_ontology.schema.json` accept `region` parents that
  are `page` units and visual locators that use `page` instead of `slide`, while
  retaining slide-based validation.
- `src/bioglow/session5_complementary.py` builds the deterministic 1.3 pilot.
  `scripts/build_session5_complementary_pilot.py` rebuilds the artifact.
- `data/ontology/session-5-complementary.json` — 20 sources, 343 units:
  - 5 Session 5 sources + 6 family sources + 9 snapshot sources
  - 36 original Session 5 units + 63 semantic registry units + 141 page units +
    103 region units
  - 1 supplemental coverage entry with 307 `needs_review` unit IDs
- Semantic registry units retain their unit type, source/snapshot IDs, source
  use, delivery lane, and structured profiles. They carry no pedagogical intent
  and no Session 5 outcome link.
- Every complementary region uses the curated page-annotation region box and
  label, has `outcome_ids=[]`, and carries the rationale: “Complementary source
  visual has no reviewed Session 5 outcome crosswalk.”
- Rebuild hash is stable:
  `93531b45be823992b2a9377c1e1d57b60c93f8536b89e3e765a3329d5a84a552`.
- `tests/test_session5_complementary_pilot.py` adds 8 tests covering page-region
  loading, source shape, page/region units, semantic registry units, coverage,
  deterministic rebuilds, input preservation, and committed-artifact loading.
- Full suite, Ruff, and strict mypy pass. `session-5.json`, source files,
  `data/manifest.json`, T-013, and T-041 were not changed.

## Blocked by

- None. The registry, page annotations, and original pilot are complete.
