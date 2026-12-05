# T-066 — Annotate optional learner activities and resource variants

- **Milestone:** M3
- **Status:** Todo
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

- [ ] All resources receive file-level disposition and all meaningful activity
  units receive semantic intent or an explicit reference/not-applicable state.
- [ ] Semantic fields reuse 0014 (`what`, `how`, `sequence_role`,
  learner/coach action) and its controlled taxonomy only when accurate.
- [ ] Source skill claims are not restated as BIOGLOW outcomes or promised
  developmental effects without Guide/owner review.
- [ ] Each candidate records source locator, audience confidence, materials,
  time, age, safety, and accessibility only where stated; missing values remain
  unknown.
- [ ] Activity fit and inventory compatibility remain `needs_review` until
  coach/content-owner verification.
- [ ] Scoring/points variants are excluded from T-041 use; existing no-scoring
  policy remains unchanged.
- [ ] No activity is labeled Guide-aligned based on keyword or skill similarity.

## Blocked by

- T-063 and T-064.
- Coach/content-owner approval for any selected activity.
