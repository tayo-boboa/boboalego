# T-015 - Session plan generator

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#15](https://github.com/tayo-boboa/boboalego/issues/15)
- **Depends on:** T-014
- **Spec:** 0003 §5.2, §8; 0010 §3; RET-08
- **Estimate:** 1 day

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
