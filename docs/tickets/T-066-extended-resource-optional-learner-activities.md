# T-066 — Annotate optional learner activities and resource variants

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#73](https://github.com/tayo-boboa/boboalego/issues/73)
- **Parent:** T-062 / #68
- **Depends on:** T-063 / #70; T-064 / #69
- **Spec:** 0016; ELR-03..ELR-05, ELR-08, ELR-11

## Goal

Give course designers a reviewed, source-located set of optional learner
activity candidates while keeping external claims, materials, and risks
separate from BIOGLOW curriculum facts.

## Scope

- Annotate meaningful activity/card/game units in Six Bricks and the
  standalone learner-resource files.
- Group repeated puzzle, layout, and template variants as series with explicit
  variant IDs/locators; do not annotate spreadsheet cells as separate lessons.
- Preserve stated materials, age, duration, task steps, adaptations, and safety
  notes only where the source states them.
- Identify source claims about working memory, perceptual, literacy, numeracy,
  physical, social-emotional, or other skills as source-attributed claims.
- Compare material requirements with BIOGLOW inventory only where evidence
  exists; do not assume Six Bricks/DUPLO resources match LEGO inventory.

## Acceptance criteria

- [x] All resources receive file-level disposition and all meaningful activity
  units receive semantic intent or an explicit reference/not-applicable state.
- [x] Semantic fields reuse 0014 (`what`, `how`, `sequence_role`,
  learner/coach action) and its controlled taxonomy only when accurate.
- [x] Source skill claims are not restated as BIOGLOW outcomes or promised
  developmental effects without Guide/owner review.
- [x] Each candidate records source locator, audience confidence, materials,
  time, age, safety, and accessibility only where stated; missing values remain
  unknown.
- [x] Activity fit and inventory compatibility remain `needs_review` until
  coach/content-owner verification.
- [x] Scoring/points variants are excluded from T-041 use; existing no-scoring
  policy remains unchanged.
- [x] No activity is labeled Guide-aligned based on keyword or skill similarity.

## Closeout evidence

- `data/ontology/learner-activity-semantic-units.json` covers 38 sources and 274 meaningful units: 184 activities, 21 skill/reference sections, 17 variant series, 10 reference sections, and related slide/spreadsheet/game units.
- All 274 units are `not_established`; none is `comparative_only`, `reviewed`, or approved. Activity fit, inventory compatibility, rights, and source approval remain pending.
- Each unit retains source ID/path/hash, exact locator, audience confidence, semantic fields, controlled-intent candidates, source-stated materials/time/age/safety/accessibility only when present, visual-review state, disposition, and proposed application.
- `src/bioglow/coach_archive_annotations.py` now exposes generic build/load validation reused by T-065/T-066; `src/bioglow/learner_activity_annotations.py` adds the learner-activity scope.
- OCR and image layering are explicitly out of scope: the artifact carries only existing extraction/visual-review status and no image regions, OCR blocks, crops, or layers. The loader rejects those keys.
- `scripts/build_learner_activity_annotations.py` deterministically rebuilds the artifact from the T-063 register and research units.
- `tests/test_learner_activity_annotations.py` — 10 tests covering all 38 sources, 274 units, semantic fields, source-stated metadata, extraction/visual boundaries, OCR/layer rejection, alignment, deterministic rebuild, and deterministic writes.
- Full suite, Ruff, and strict mypy pass. No source approval, OCR run, image-layer creation, manifest change, child-facing release, T-013 ranking change, or T-041 constraint change.

## Blocked by

- T-063 and T-064.
- Coach/content-owner approval for any selected activity.
