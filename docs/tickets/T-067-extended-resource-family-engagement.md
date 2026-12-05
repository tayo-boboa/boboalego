# T-067 — Model optional family-engagement resources

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#72](https://github.com/tayo-boboa/boboalego/issues/72)
- **Parent:** T-062 / #68
- **Depends on:** T-063 / #70; T-064 / #69
- **Spec:** 0016; ELR-03..ELR-05, ELR-09..ELR-10

## Goal

Represent family-engagement material as a first-class, voluntary course-design
strand without making caregiver participation a prerequisite for learners or
mislabeling family resources as `mixed`.

## Scope

- Annotate meaningful prompts, activities, and choices in the family
  engagement deck and Discover More family game.
- Preserve family/caregiver actions and learner/family joint actions separately
  where the source supports that distinction.
- Keep text extraction and visual review status separate; the family
  PowerPoint remains text-only until visually reviewed.
- Flag source-game scoring/point goals as incompatible with T-041's no-scoring
  rule; do not carry them into BIOGLOW.
- Make caregiver participation optional in every candidate course design.

## Acceptance criteria

- [x] Family activity units retain exact slide/page locators, source hashes,
  source-stated claims, and audience confidence.
- [x] Family/caregiver audience remains `unknown` until an additive audience
  value is approved; it is not silently set to `mixed`.
- [x] Family participation is optional; the learner course remains complete
  when no caregiver is present.
- [x] Family materials are not direct child-game inputs by default.
- [x] Visual intent is not claimed for the family PowerPoint without visual
  review.
- [x] Rights, source approval, activity fit, and any family-facing consumer
  remain explicit owner decisions.

## Closeout evidence

- `data/ontology/family-engagement-semantic-units.json` covers the two family sources, ELR-002 and ELR-018, with 28 meaningful units: 6 family-engagement units, 1 family game, 11 family game tasks, 9 family prompts/options, and 1 reference/navigation section.
- All 28 units are `needs_review` and `not_established`; none is approved, Guide-aligned, comparative-only, or a child-facing release.
- Every record retains source ID/path/hash, exact PPTX slide or PDF page/task locator, source-stated claims, audience confidence, semantic fields, and source-stated materials/time/age/safety only when present.
- Caregiver audience remains `controlled_value=null` with `inferred_audience=caregiver/family intended`; no unit is labeled `mixed`.
- Learner actions and caregiver/family actions remain separate through `learner_action` and `coach_action`; family participation is marked optional through the source `proposed_application` text and enforced by the loader.
- ELR-002 remains `not_visually_reviewed_text_extraction_only`; no visual intent is claimed. ELR-018 retains its existing `visually_reviewed_both_pages` status.
- ELR-018 scoring/point goals remain source-stated claims only. The loader rejects `scoring`, `points`, `t041_eligible`, `outcome_ids`, and `session_ids` fields, and every non-reference unit records a T-041 boundary.
- `src/bioglow/family_engagement_annotations.py` reuses the generic T-065/T-066 annotation seams and adds family-specific audience, optionality, and no-scoring validation.
- `scripts/build_family_engagement_annotations.py` deterministically rebuilds the artifact from the T-063 register and research units.
- `tests/test_family_engagement_annotations.py` — 9 tests covering family coverage, unknown caregiver audience, optional participation, T-041 boundaries, scoring claims, locator/hash/visual-review preservation, scoring/audience/source leaks, deterministic rebuild, and deterministic writes.
- Full suite, Ruff, and strict mypy pass. No source, manifest, T-013 ranking, T-041 constraint, T-066 artifact, or approval state changed.

## Blocked by

- None for annotation. Any family-facing consumer still requires explicit owner
  approval of caregiver audience, rights, content, and release.
