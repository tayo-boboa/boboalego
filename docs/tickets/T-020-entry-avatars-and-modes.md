# T-020 - Entry, avatars, and modes

- **Milestone:** M4
- **Status:** Todo
- **GitHub issue:** [#20](https://github.com/tayo-boboa/boboalego/issues/20)
- **Depends on:** T-019
- **Spec:** 0005 §3, §15; 0006 §4, §5.1; FR-01..FR-03
- **Estimate:** 1 day

## Goal

Let a child enter with the team code and pick an avatar.

## Scope

- Team code entry and error state.
- Avatar grid: 4 default, up to 12.
- Age band and Sprout/Builder mode.
- Coach gear and PIN entry.

## Deliverables

- `web/src/screens/Entry.tsx`
- `web/src/screens/AvatarPicker.tsx`
- `src/bioglow/api/routes_kid.py`

## Acceptance

- [ ] Valid code lists active avatars; invalid code is rejected.
- [ ] Mode derives from age band and can be overridden.
- [ ] The 13th avatar is rejected.
- [ ] Session cookie is HttpOnly and SameSite=Strict.
