# T-062 — Extended learning resources integration (parent)

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#68](https://github.com/tayo-boboa/boboalego/issues/68)
- **Parent:** Spec 0015 / #60
- **Spec:** [0016 — Extended Learning Resources for Course and Family Engagement](../spec/0016-extended-learning-resources-for-course-and-family-engagement.md)
- **Research:** [Spec-input dossier](../research/2026-12-05-extended-learning-resources-spec-input.md); [evidence register](../research/2026-12-05-extended-learning-resources-evidence-register.json)

## Goal

Coordinate source-governed use of the 57 Extended-Learning-Resources files for
coach-facing course design, optional learner activities, and voluntary family
engagement without changing BIOGLOW curriculum authority or T-041 constraints.

## Child tickets

- T-063 / [#70](https://github.com/tayo-boboa/boboalego/issues/70) — Inventory, provenance, rights, and approval states for the resource
  corpus.
- T-064 / [#69](https://github.com/tayo-boboa/boboalego/issues/69) — Additive content ontology 1.2 audience/source-kind contract review.
- T-065 / [#71](https://github.com/tayo-boboa/boboalego/issues/71) — Coach practices and archived FIRST comparative semantic units.
- T-066 / [#73](https://github.com/tayo-boboa/boboalego/issues/73) — Optional learner activity, Six Bricks, puzzle, and template units.
- T-067 / [#72](https://github.com/tayo-boboa/boboalego/issues/72) — Family-engagement semantic units and optional-family design.
- T-068 / [#74](https://github.com/tayo-boboa/boboalego/issues/74) — OCR text and image-layer extraction for approved sources after rights review.
- T-069 / [#75](https://github.com/tayo-boboa/boboalego/issues/75) — Reviewed visual descriptions for text-missing extracted page layers.

## Existing issue merge targets

- **#15 / T-015 Session Plan Generator:** approved narrow amendment for
  source-located coach notes and optional supplemental activities in course
  plans. Do not create a duplicate course-authoring consumer ticket.
- **#41 / T-041:** leave unchanged. It remains limited to its current
  build-fact co-creation scope; any future extended-resource use needs a
  separately approved change and must retain every existing constraint.
- **#53 / T-048:** closed 1.1 contract is the baseline. T-064 is additive; do
  not reopen or duplicate T-048.
- **#61 / T-057 and #67 / T-061:** completed canonical-link work is not the
  local extended-resource corpus; do not extend or reopen those issues.
- **#62–#66:** completed first-party curriculum/build batches remain unchanged.

## Acceptance

- [x] Each child ticket has one reviewable deliverable and source-located
  acceptance tests.
- [x] Rights, provenance, audience, and review gates are explicit; no source is
  auto-approved.
- [x] Archived FIRST material remains comparative-only.
- [x] Family participation remains optional and caregiver content remains
  ineligible until audience modeling is approved.
- [x] No changes are made to T-013 ranking, T-041 game mechanics, or source
  documents.
- [x] GitHub issues were created only after the owner approved this
  decomposition and spec 0016; the hierarchy is published as #68–#73.

## Closeout evidence

- All seven children are complete and closed: T-063 / #70, T-064 / #69, T-065 / #71, T-066 / #73, T-067 / #72, T-068 / #74, and T-069 / #75.
- Governed register: 57 sources with owner rights/child-safety approval recorded 2026-12-05; content, audience, and semantic review remain `needs_review`.
- Semantic artifacts: `coach-archive-semantic-units.json`, `learner-activity-semantic-units.json`, and `family-engagement-semantic-units.json`, all source-located and `needs_review`.
- Extraction artifacts: `extended-learning-extraction.json` (1,032 layers; 1,007 native, 17 OCR, 8 explicit missing-text, 794 page images) and `extended-learning-visual-descriptions.json` (6 owner-approved descriptions; 2 blank pages explicitly omitted).
- Archived FIRST material remains comparative-only. Family participation is optional; caregiver audience stays unknown at source level, and no family-facing release is authorized.
- No source file, `data/manifest.json`, T-013 ranking, T-041 constraint, or approval state was changed.
- Remaining course-authoring consumption is tracked separately by #15 / T-015; #41 / T-041 remains unchanged and blocked by its existing dependencies.

## Execution waves

T-063 and T-064 may proceed in parallel. T-065, T-066, and T-067 depend on the
source inventory and approved contract. Then merge approved course-authoring
consumption into #15. This ordering does not itself authorize implementation of
any ticket.

## Blocked by

- None at the parent level; owner approval was received 2026-12-05.
- Owner decisions on caregiver audience, supplemental source kind, and rights
  review policy remain gates before applicable sources are ingested or released.
