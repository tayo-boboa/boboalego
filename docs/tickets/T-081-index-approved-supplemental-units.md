# T-081 — Index approved supplemental units with review evidence

- **Milestone:** M3
- **Status:** Done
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

- [x] Review evidence lists exactly 6 families, 9 snapshots, and 63 units with
      reviewer, date, statement, retrieval flag, and rights policy.
- [x] Applying the overlay produces 6/9/63 approved/reviewed records while
      rights, redistribution, adaptation, and storage stay unchanged.
- [x] Units have `reviewer="Coach Tayo"` and reviewed evidence; inference and
      controlled-intent review states stay pending.
- [x] Page layers, assets, descriptions, regions, and visual review states are
      byte-identical.
- [x] Coverage reports 6/6 families, 7/9 snapshots covered with 2 not
      applicable, 63/63 units, and 0 crosswalks.
- [x] Exactly 63 supplemental chunks are generated with the contract in 0017B
      §5; candidates are never emitted.
- [x] Chunk text contains unit metadata only — no page text, OCR, visual
      description, or source bytes.
- [x] Coach-audience units are `visibility=coach`; learner/mixed units are
      `visibility=kid`; full 5–12 ranges alone use `age_band=all`.
- [x] `XLR-002-U008` is retrievable for an animal-adaptations query with the
      explicit allowance and denied without it.
- [x] Release remains blocked for approved-but-rights-pending units with
      `rights_not_cleared`; no course, family, game, or child-facing release.
- [x] Units remain sessionless; no crosswalk or session hint is created.
- [x] Builds and writes are deterministic; no source file, manifest, page
      annotation, T-041 behavior, or T-013 ranking changes.
- [x] Full suite, Ruff, and strict mypy pass.

## Closeout evidence

- `data/ontology/complementary-review-evidence.json` records explicit decisions for 6 families, 9 snapshots, and 63 units: reviewer Coach Tayo, date 2026-12-05, content/rights roles, retrieval allowed, release denied, rights pending, redistribution not allowed.
- `src/bioglow/complementary_review.py` validates exact ID coverage, reviewer, states, rights policy, and release flags, then applies approval/review states without touching rights, redistribution, adaptation, storage, inference, controlled intent, or visual review.
- `scripts/apply_complementary_review.py` applies the overlay deterministically and rebuilds coverage. Result: 6/6 families covered, 7/9 snapshots covered with `XLR-005-S001` and `XLR-006-S001` not applicable, 63/63 units covered, 0 crosswalks.
- `src/bioglow/complementary_chunks.py` and `scripts/build_complementary_chunks.py` build 63 metadata-only unit chunks with stable IDs, snapshot URLs, visibility, age, source-use, and delivery-lane metadata. Candidate units are rejected.
- `src/bioglow/retrieval.py` adds `source_age` metadata and a retrieval-only allowance for explicit rights-pending unit IDs. Without the allowance, approved-but-rights-pending units remain denied.
- Spot check: `retrieve(index, "animal adaptations", eligibility=approved_policy)` returns `XLR-002-U008#c01` first with `supplemental=True`; the same unit is denied without the allowance.
- `tests/test_complementary_review.py` (6 tests), `tests/test_complementary_chunks.py` (6 tests), and `tests/test_retrieval.py` (14 tests) cover evidence validation, application, coverage, chunk contracts, deterministic writes, retrieval allowance, denial, and the end-to-end query.
- Full suite, Ruff, and strict mypy pass. No source file, manifest, page annotation, T-041 mechanic, or T-013 ranking changed.

## Known follow-up

`scripts/index.py --rebuild` previously failed on pre-existing duplicate chunk IDs in `build-text-2.jsonl` and `build-visual-2.jsonl`; this predates T-081. The 63 complementary chunks were loaded into the existing index with `Index.build()` and verified by retrieval. Follow-up T-082 / #91 resolves the duplicate and empty build chunks before the next full rebuild.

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
