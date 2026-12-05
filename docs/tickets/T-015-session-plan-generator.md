# T-015 - Session plan generator

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#15](https://github.com/tayo-boboa/boboalego/issues/15)
- **Depends on:** T-014; T-063 (#70), T-064 (#69), T-065 (#71), T-066 (#73), T-067 (#72) for the approved 0016 amendment
- **Spec:** 0003 §5.2, §8; 0010 §3; RET-08; 0016 ELR-09, ELR-12
- **Estimate:** 1 day
- **Additional approved scope:** 0016 / T-062–T-067 (see amendment below)

## Goal

Generate grounded, minute-accurate session plans.

## Scope

- Plan JSON schema and prompt.
- 75-minute default; phases and differentiation.
- Citation per factual step; label extras.
- One repair retry on invalid JSON.

## Deliverables

- `src/bioglow/generation.py`
- `src/bioglow/models.py`
- `tests/test_plan.py`

## Acceptance

- [ ] Minutes sum exactly to the requested duration.
- [ ] All phases are present.
- [ ] Sprout and Builder variants differ.
- [ ] Every factual step has a citation.
- [ ] Generation completes in < 60 s.

## Approved 0016 merge (2026-12-05)

This amendment is part of #15. It does not create a duplicate course-plan
consumer ticket. Core plan work may proceed under the existing contract, but the
supplemental-resource criteria require the approved 0016 source/ontology work
before they can be verified. #15 is blocked by T-063 / #70, T-064 / #69, and the
applicable reviewed units from T-065 / #71, T-066 / #73, and T-067 / #72.

- [ ] A plan may include an approved source-located coach practice or optional
  supplemental activity when the source explicitly supports the session use.
- [ ] Supplemental units retain source, audience, rights/approval, review state,
  and locator; they are visibly distinct from Guide-sourced curriculum.
- [ ] No Guide outcome/session alignment is inferred from shared words,
  developmental claims, or archive similarity.
- [ ] Family-engagement suggestions are optional, caregiver-labeled, and
  omitted from a plan path that assumes caregiver availability.
- [ ] Unapproved, unknown-audience, needs-review, or rights-unclear units are
  excluded from downstream suggestions.
- [ ] Existing duration, phase, differentiation, citation, `extra`, safety,
  and T-041 boundaries remain unchanged.

**Additional dependencies:** T-063 / #70; T-064 / #69; applicable reviewed units
from T-065 / #71, T-066 / #73, and T-067 / #72.
