# T-029 - Coach authentication and dashboard

- **Milestone:** M6
- **Status:** Todo
- **GitHub issue:** [#29](https://github.com/tayo-boboa/boboalego/issues/29)
- **Depends on:** T-020, T-007
- **Spec:** 0005 §12; 0006 §4; FR-15
- **Estimate:** 1 day

## Goal

Give the coach a PIN-protected control surface.

## Scope

- PIN login with lockout.
- Ingest and index health.
- Avatar CRUD, max 12.
- Team profile and materials inventory.

## Deliverables

- `web/src/screens/Coach.tsx`
- `src/bioglow/api/routes_coach.py`

## Acceptance

- [ ] Five failures trigger a 15-minute lockout.
- [ ] Dashboard shows ingest status and counts.
- [ ] Coach can add, edit, disable avatars.
- [ ] The 13th avatar is rejected.
