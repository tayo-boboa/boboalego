# T-031 - LAN mode, QR access, and ngrok tunnel

- **Milestone:** M6
- **Status:** Todo
- **GitHub issue:** [#31](https://github.com/tayo-boboa/boboalego/issues/31)
- **Depends on:** T-019
- **Spec:** 0009 §4-§5; FR-23; SAF-09
- **Estimate:** 0.75 day

## Goal

Serve the app to room devices and a temporary public URL.

## Scope

- Bind 0.0.0.0; firewall guidance.
- QR code in coach view.
- ngrok script for testing.
- Rate limits and noindex headers.

## Deliverables

- `scripts/tunnel.ps1`
- `web/src/screens/CoachQr.tsx`
- `src/bioglow/api/security.py`

## Acceptance

- [ ] Four LAN clients work.
- [ ] QR code opens the app.
- [ ] Tunnel requires the team code.
- [ ] Rate limits and noindex are active.

## Notes

Free ngrok shows an interstitial; testing only.
