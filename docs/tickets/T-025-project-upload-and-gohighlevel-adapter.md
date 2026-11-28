# T-025 - Project upload and GoHighLevel adapter

- **Milestone:** M5
- **Status:** Todo
- **GitHub issue:** [#25](https://github.com/tayo-boboa/boboalego/issues/25)
- **Depends on:** T-020
- **Spec:** 0007 §2-§4; MED-01..MED-03; ADR-0005
- **Estimate:** 1.5 days

## Goal

Upload a project clip and host it for in-app playback.

## Scope

- Record or choose; trim to 2 minutes.
- Validate size, format, duration.
- Keep local copy before upload.
- GHL adapter with retry and pending state.

## Deliverables

- `web/src/screens/Upload.tsx`
- `src/bioglow/media/gohighlevel.py`
- `src/bioglow/api/routes_media.py`

## Acceptance

- [ ] Upload constraints are enforced.
- [ ] Local copy exists before upload.
- [ ] GHL failure preserves the file and offers retry.
- [ ] No GHL URL appears in logs.

## Notes

Requires GHL credentials.
