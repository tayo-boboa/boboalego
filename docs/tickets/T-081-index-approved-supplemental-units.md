# T-081 — Index approved supplemental units with review evidence

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#90](https://github.com/tayo-boboa/boboalego/issues/90)
- **Parent:** Spec 0017B (reference T-070 / #76, closed)
- **Depends on:** T-071 / #79, T-072 / #78, T-076 / #82, T-013 / #13
- **Spec:** 0017B; CMP-19..CMP-32
- **Related:** T-041 and T-013 ranking unchanged; T-075 release seam unchanged; T-078 visual artifacts unchanged

## Goal

Record Coach Tayo's explicit review of the complementary-source registry and make
only those approved semantic units retrievable as supplemental chunks, while
keeping rights pending, release closed, and visual review untouched.

## Scope

- Add `data/ontology/complementary-review-evidence.json` with explicit decisions
  for 6 source families, 9 snapshots, and 63 semantic units.
- Apply the overlay deterministically: families/snapshots/units become
  `approved` / `reviewed`; units carry `reviewer="Coach Tayo"` and reviewed
  evidence.
- Keep `rights_state=pending`, `redistribution=not_allowed`,
  `adaptation=permission_required`, and storage modes unchanged.
- Rebuild coverage from approved records: 6/6 families, 7/9 snapshots covered
  with 2 not applicable, 63/63 units covered, 0 crosswalks.
- Build one supplemental chunk per approved unit:
  `chunk_id="<unit_id>#c01"`, `doc_id="<unit_id>"`, external snapshot locator,
  metadata-only text, correct visibility/age mapping.
- Add `source_age` retrieval metadata and load the units into the existing
  `bioglow_v1` index.
- Add a retrieval-only allowance for explicit rights-pending unit IDs.
- Keep release blocked with `rights_not_cleared`.
- Leave page layers, assets, descriptions, regions, inference review states,
  and controlled-intent review states unchanged.

## Deliverables

- `data/ontology/complementary-review-evidence.json`
- `src/bioglow/complementary_review.py`
- `src/bioglow/complementary_chunks.py`
- `scripts/apply_complementary_review.py`
- `scripts/build_complementary_chunks.py`
- `src/bioglow/retrieval.py` — retrieval-only allowance and `source_age`
- `tests/test_complementary_review.py`
- `tests/test_complementary_chunks.py`
- `tests/test_retrieval.py` — allowance and release-boundary cases

## Acceptance criteria

- [ ] Review evidence lists exactly 6 families, 9 snapshots, and 63 units with
      reviewer, date, statement, retrieval flag, and rights policy.
- [ ] Applying the overlay produces 6/9/63 approved/reviewed records while
      rights, redistribution, adaptation, and storage stay unchanged.
- [ ] Units have `reviewer="Coach Tayo"` and reviewed evidence; inference and
      controlled-intent review states stay pending.
- [ ] Page layers, assets, descriptions, regions, and visual review states are
      byte-identical.
- [ ] Coverage reports 6/6 families, 7/9 snapshots covered with 2 not
      applicable, 63/63 units, and 0 crosswalks.
- [ ] Exactly 63 supplemental chunks are generated with the contract in 0017B
      §5; candidates are never emitted.
- [ ] Chunk text contains unit metadata only — no page text, OCR, visual
      description, or source bytes.
- [ ] Coach-audience units are `visibility=coach`; learner/mixed units are
      `visibility=kid`; full 5–12 ranges alone use `age_band=all`.
- [ ] `XLR-002-U008` is retrievable for an animal-adaptations query with the
      explicit allowance and denied without it.
- [ ] Release remains blocked for approved-but-rights-pending units with
      `rights_not_cleared`; no course, family, game, or child-facing release.
- [ ] Units remain sessionless; no crosswalk or session hint is created.
- [ ] Builds and writes are deterministic; no source file, manifest, page
      annotation, T-041 behavior, or T-013 ranking changes.
- [ ] Full suite, Ruff, and strict mypy pass.

## Tests

- Overlay validation: exact IDs, duplicate/missing/extra rejection, reviewer,
  rights, release flag.
- Apply: statuses, reviewer, evidence, untouched rights/visual/inference states.
- Coverage: expected counts and not-applicable snapshot IDs.
- Chunk builder: 63 chunks, identity, text, visibility, age, locator,
  determinism, no page text.
- Retrieval: allowance inclusion, denial without allowance, coach visibility,
  supplemental label, release block.
- Deterministic rebuild and manifest/annotation preservation.

## Out of scope

- Rights clearance, redistribution approval, or public use.
- Visual review of pages, assets, descriptions, or regions.
- Crosswalks, session alignment, or Guide-alignment claims.
- Course, family, game, or child-facing release.
- Full-text/page-text indexing.
- T-041 mechanics, T-013 ranking, or RRF changes.

## Blocked by

- None for retrieval-only indexing. Release remains blocked by rights, safety,
  visual, and crosswalk decisions.
