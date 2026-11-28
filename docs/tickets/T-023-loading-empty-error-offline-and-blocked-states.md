# T-023 - Loading, empty, error, offline, and blocked states

- **Milestone:** M4
- **Status:** Todo
- **GitHub issue:** [#23](https://github.com/tayo-boboa/boboalego/issues/23)
- **Depends on:** T-021, T-022
- **Spec:** 0005 §13; UX-02, UX-11; FR-22
- **Estimate:** 0.75 day

## Goal

Give every screen a useful next action.

## Scope

- Shared state components.
- Offline banner and cached content.
- Blocked card with no links.
- Retry and ask-your-coach actions.

## Deliverables

- `web/src/components/States.tsx`
- `web/src/hooks/useOffline.ts`

## Acceptance

- [ ] Every screen has all six states.
- [ ] Offline banner appears within 1 s.
- [ ] Blocked state never shows a link.
- [ ] No dead ends.
