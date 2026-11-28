# T-028 - Two-open-item WIP limit

- **Milestone:** M5
- **Status:** Todo
- **GitHub issue:** [#28](https://github.com/tayo-boboa/boboalego/issues/28)
- **Depends on:** T-020, T-024
- **Spec:** 0005 §16; 0006 §2; FR-14
- **Estimate:** 0.5 day

## Goal

Enforce at most two open items per child.

## Scope

- Count open projects and tasks together.
- Block the third with Finish/Park/Cancel.
- Park and complete flows.
- Coach override with audit.

## Deliverables

- `src/bioglow/wip.py`
- `web/src/components/WipLimit.tsx`
- `tests/test_wip.py`

## Acceptance

- [ ] Third open item is blocked.
- [ ] Parked items do not count.
- [ ] Completed items free a slot.
- [ ] Coach override is logged.
