# T-080 — Add shared supplementary registry references to curriculum batches

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#88](https://github.com/tayo-boboa/boboalego/issues/88)
- **Parent:** Spec 0015 / #60
- **Depends on:** T-048, T-055, T-058, T-059, T-071, T-072, T-076, T-077,
  T-078, T-079
- **Spec:** 0015A; 0015 CORP-14, CORP-18, CORP-23, CORP-24
- **Related:** T-013 (unchanged); T-041 (unchanged); T-075 shared release seam

## Goal

Expose the shared complementary-source registry from all curriculum-slide
batches while preserving existing batch artifacts and avoiding per-slide
alignment claims or duplicated supplemental records.

## Scope

- Add a typed top-level `supplemental_registry_refs` field to the ontology 1.3
  contract, schema, loader, and `ContentOntology`.
- Build a stable reference to the source-family/snapshot register, semantic-unit
  register, page-annotation register, and coverage report.
- Produce additive 1.3 siblings for intro–Sessions 1–3, Sessions 4/6/7, and
  Sessions 8–10; update the Session 5 complementary companion to carry the
  same reference.
- Add `supplemental: needs_review` coverage to the three sibling batches.
- Preserve the canonical 307 registry/page/region records in their existing
  artifacts rather than copying them into each sibling.
- Keep complementary resources source-only; do not infer slide/outcome
  crosswalks or add visual annotations to the 138 curriculum slides.

## Acceptance criteria

- [x] Each of the four additive 1.3 artifacts has exactly one typed reference to
  the shared complementary registry artifacts.
- [x] The reference contains stable registry/artifact IDs and schema versions,
  family IDs, and snapshot IDs; it contains no paths or URLs.
- [x] The public loader exposes the reference, rejects malformed/duplicate refs,
  rejects refs on pre-1.3 documents, and does not resolve files or use network.
- [x] The three new batch siblings retain the original sources, outcomes, units,
  and release behavior; they do not inline XLR records.
- [x] The Session 5 complementary companion retains its 307 records and adds
  the reference without changing Session 5 outcome mappings.
- [x] The three released 1.1 batches and original Session 5 1.0 artifact remain
  unchanged.
- [x] Builds are deterministic; the shared reference is sorted and timestamp-
  independent.
- [x] Full suite, Ruff, and strict mypy pass.

## Closeout evidence

- `src/bioglow/content_ontology.py` adds the typed
  `SupplementalRegistryReference` model and public loader validation.
- `src/bioglow/assets/content_ontology.schema.json` documents the strict 1.3
  reference object.
- `src/bioglow/curriculum_registry_references.py` builds the canonical
  reference and attaches it to additive batch documents without copying
  registry units.
- `scripts/build_supplemental_curriculum_batches.py` deterministically builds
  the three new 1.3 siblings and refreshes the Session 5 complementary
  companion.
- Artifacts:
  - `intro-sessions-1-3-v1.3.json`: 12 sources, 59 units
  - `sessions-4-6-7-v1.3.json`: 10 sources, 48 units
  - `sessions-8-10-v1.3.json`: 10 sources, 40 units
  - `session-5-complementary.json`: 20 sources, 343 units
- `tests/test_content_ontology_1_3.py` and
  `tests/test_curriculum_registry_references.py` cover reference shape,
  validation, legacy defaults, no resolution/network, and batch-content
  preservation.
- `tests/test_curriculum_registry_batch_build.py` covers all four outputs,
  original release equivalence, no copied XLR units in the three siblings,
  deterministic rebuilds, and original-input preservation.
- All four artifacts validate against the JSON Schema; full suite, Ruff, and
  strict mypy pass.

## Blocked by

- None.
