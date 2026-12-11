# T-020 - Entry, avatars, and modes

- **Milestone:** M4
- **Status:** Done
- **GitHub issue:** [#20](https://github.com/tayo-boboa/boboalego/issues/20)
- **Depends on:** T-019
- **Spec:** 0005 §3, §15; 0006 §4, §5.1; FR-01..FR-03
- **Estimate:** 1 day

## Goal

Let a child enter with the team code and pick an avatar. Provide a restricted
visitor mode for guests.

## Scope

- Team code entry and error state.
- Avatar grid: 4 default, up to 12.
- Age band and Sprout/Builder mode.
- Coach gear and PIN entry.
- Visitor account: same team code, no avatar selection, no profile, no saved
  projects; session boards, games, and builds remain available.

## Deliverables

- `web/src/screens/Entry.tsx`
- `web/src/screens/AvatarPicker.tsx`
- `web/src/screens/Home.tsx`
- `web/src/api.ts`
- `src/bioglow/api/routes_kid.py`
- `src/bioglow/api/auth.py`
- `src/bioglow/api/deps.py`

## Visitor account (owner addition)

- Visitor entry uses the team code but does not claim a team avatar.
- Visitor permissions: `session_boards`, `games`, and `builds` are allowed;
  `avatars`, `projects`, and `profile` are denied.
- The boundary is enforced by the API, not only by hidden UI.
- A visitor session has `account_kind = "visitor"` and no `members` row.

## Acceptance

- [x] Valid code lists active avatars; invalid code is rejected.
- [x] Mode derives from age band and can be overridden.
- [x] The 13th avatar is rejected.
- [x] Session cookie is HttpOnly and SameSite=Strict.
- [x] Visitor mode can open session boards, games, and builds.
- [x] Visitor mode cannot open avatars, profile, or saved projects.
