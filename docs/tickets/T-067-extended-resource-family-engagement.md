# T-067 — Model optional family-engagement resources

- **Milestone:** M3
- **Status:** Todo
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

- [ ] Family activity units retain exact slide/page locators, source hashes,
  source-stated claims, and audience confidence.
- [ ] Family/caregiver audience remains `unknown` until an additive audience
  value is approved; it is not silently set to `mixed`.
- [ ] Family participation is optional; the learner course remains complete
  when no caregiver is present.
- [ ] Family materials are not direct child-game inputs by default.
- [ ] Visual intent is not claimed for the family PowerPoint without visual
  review.
- [ ] Rights, source approval, activity fit, and any family-facing consumer
  remain explicit owner decisions.

## Blocked by

- T-063 and T-064.
- Owner approval of caregiver audience, rights, and any family-facing release.
