# T-016 - Grounding validator and refusal policy

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#16](https://github.com/tayo-boboa/boboalego/issues/16)
- **Depends on:** T-015
- **Spec:** 0003 §6, §7; RET-04..RET-06
- **Estimate:** 0.75 day

## Goal

Remove unsupported claims and refuse when confidence is low.

## Scope

- Citation existence check.
- Claim-support similarity and quote check.
- Remove or label unsupported content.
- Confidence formula and refusal templates.

## Deliverables

- `src/bioglow/validation.py`
- `tests/test_grounding.py`

## Acceptance

- [ ] No uncited factual claim survives in plans.
- [ ] Unsupported answer sentences are removed.
- [ ] Confidence < 0.45 returns the refusal template.
- [ ] Refusals are logged with reason.
