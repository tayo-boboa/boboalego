# T-014 - Intent router and context builder

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#14](https://github.com/tayo-boboa/boboalego/issues/14)
- **Depends on:** T-013
- **Spec:** 0003 §2, §3; SAF-06
- **Estimate:** 0.5 day

## Goal

Route requests and assemble child-scoped context.

## Scope

- Rule-first intent classification with model fallback.
- Profile, session, materials, open items, recent projects.
- Profile text as a personalization query.
- Cross-child isolation.

## Deliverables

- `src/bioglow/orchestrator.py`
- `src/bioglow/context.py`
- `tests/test_context.py`

## Acceptance

- [ ] Golden-set intents classify correctly.
- [ ] Context never includes another child's data.
- [ ] Context budget stays under 6,000 tokens.
- [ ] Unknown intent falls back to question.
