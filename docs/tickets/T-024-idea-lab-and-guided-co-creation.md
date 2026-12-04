# T-024 - Idea Lab and guided co-creation

- **Milestone:** M5
- **Status:** Todo
- **GitHub issue:** [#24](https://github.com/tayo-boboa/boboalego/issues/24)
- **Depends on:** T-022
- **Spec:** 0003 §5.4, §5.5; 0010 §6-§7; FR-09..FR-10
- **Estimate:** 1.5 days

## Goal

Generate buildable ideas and help a child make one their own.

## Scope

- Ideas constrained by inventory and session.
- Extra label for non-Guide ideas.
- Make it mine: one question, 2-3 choices, 3-5 turns.
- Save as a game/open item.
- WIP check before saving.

## Deliverables

- `web/src/screens/IdeaLab.tsx`
- `src/bioglow/api/routes_ideas.py`
- `src/bioglow/co_creation.py`

## Acceptance

- [ ] Ideas only use inventory materials.
- [ ] Extra ideas are labelled.
- [ ] A finished game is saved and visible.
- [ ] The WIP limit blocks a third item.

## Related part-image work (spec 0012 / #43)

- Part cards use `large_512`; generated/enriched details are never presented as source facts.
