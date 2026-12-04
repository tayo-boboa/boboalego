# 0009 — Operations Specification

- **Status:** Complete — ready for tickets
- **Version:** 1.1
- **Date:** 2026-12-03
- **Depends on:** design §13, ADR-0001, ADR-0010; spec 0011
- **Umbrella requirements:** FR-22, FR-23, FR-24, NFR-05, NFR-06, NFR-09

## 1. Environments

| Environment | Purpose | Access |
|---|---|---|
| `dev` | Development and tests | `localhost:8000` |
| `local` | Club use on the laptop | Kiosk browser |
| `lan` | Tablets/phones in the room | `http://<laptop-ip>:8000` |
| `tunnel` | Remote access | ngrok HTTPS URL |

One configuration file (`.env`), one SQLite database, one Chroma directory.

## 2. Commands (to be implemented)

Windows-first; PowerShell scripts, not `make`.

```powershell
.\scripts\dev.ps1              # start API + web in dev
.\scripts\serve.ps1            # build web, serve on 0.0.0.0:8000
.\scripts\ingest.ps1           # full ingestion
.\scripts\profiles.ps1         # rebuild profile vectors
.\scripts\packs.ps1            # build offline session packs
.\scripts\eval.ps1             # run evaluation suites
.\scripts\backup.ps1           # backup SQLite + Chroma + media
.\scripts\tunnel.ps1           # start ngrok
```

Every script is idempotent and prints a one-line result.

## 3. Kiosk setup

- Windows Task Scheduler starts `serve.ps1` at login.
- Edge shortcut: `msedge --kiosk http://localhost:8000 --edge-kiosk-type=fullscreen`.
- Disable sleep while plugged in.
- Hide the taskbar in kiosk mode.
- Coach exits with a PIN, not a keyboard shortcut.
- A desktop shortcut named "BIOGLOW" is the only visible icon.

## 4. LAN mode

- Bind `0.0.0.0:8000`.
- Windows Firewall rule for private networks only.
- Show a QR code in coach view linking to `http://<ip>:8000`.
- Warn if the network is public.
- Maximum 4 concurrent clients; no WebSocket requirement in v1.

## 5. Tunnel mode

### Testing (now)

- `ngrok http 8000`.
- Free tier shows an interstitial warning page and rotates the URL on restart.
- Acceptable for testing only; not for a session with children.
- Require team code; add ngrok basic auth if available.

### Stable (before regular remote use)

Options:

1. ngrok paid reserved domain (no interstitial).
2. Cloudflare Tunnel with a domain and Access (no interstitial).

Requirements either way:

- HTTPS only.
- Team code + coach PIN.
- Rate limiting.
- No indexing headers.
- Rotate the team code if the URL is shared publicly.

## 6. Offline behavior

- Session packs are pre-generated for all 10 sessions and both modes.
- Packs include plan JSON and derived deck JSON; illustrations are cached assets.
- When offline: serve the pack and deck, show a banner, disable generation.
- Ask returns retrieved excerpts with citations in coach view only.
- Queue nothing; the child can retry when online.
- Detect offline by failed health check, not by browser events alone.

## 7. Backup and restore

- Daily automatic backup at first launch.
- Contents: `bioglow.sqlite3` (SQLite backup API), `chroma/`, `media/`, `packs/`, `manifest.json`.
- Destination: external drive or a second local folder.
- Retention: 7 daily, 4 weekly.
- Restore verifies schema version and manifest hashes before starting.
- A monthly restore drill is recommended.

## 8. Cost and quotas

- Monthly cap default $15; configurable.
- Cost log per call; alert the coach at 80%.
- Above the cap: retrieval-only, no generation, visible coach warning.
- Targeted build-book vision extraction, when used, is an ingestion-time operation per source version; it is not called by Build Mode, build retrieval, study guides, or games at runtime.
- Track ingestion vision calls separately from runtime vision calls, text-LLM tokens, STT minutes, and TTS characters. Build-content runtime vision calls must remain zero; optional text generation has its own cost.

## 9. Logging and health

- Rotating file log: `data/logs/app.log`, 10 MB × 5.
- No secrets, tokens, full URLs with keys, or child PII.
- Health endpoint `GET /health` returns `{status, version, db, chroma, packs}` with no configuration.
- Ingest and render jobs record start, end, status, and error.

## 10. Security operations

- `.env` is never committed; `.env.example` is.
- Rotate team code and coach PIN at season start and after any exposure.
- Cloud keys are stored only in `.env` or the OS credential store.
- Tunnel is stopped when not in use.
- Dependency updates are reviewed before install.
- Backups are encrypted if stored off-device.

## 11. Incident runbook

| Incident | Action |
|---|---|
| App will not start | Check Python version, `.env`, port 8000, and Docker only if OCR is running |
| Chroma corrupted | Restore `chroma/` from backup; rebuild from chunks if needed |
| SQLite locked | Stop duplicate processes; confirm WAL mode |
| Tunnel URL leaked | Stop tunnel, rotate team code, inspect logs |
| Cost spike | Lower cap, disable generation, inspect `cost_log` |
| Lost laptop | Revoke tunnel and keys, restore backup, notify guardians if media is at risk |
| Media host down | Keep local files, mark `pending_upload`, retry later |

## 12. Release checklist

1. Tests pass; golden set and safety probes pass.
2. OCR spot-check recorded.
3. Offline pack loads with the network disabled.
4. Backup created and restore verified.
5. No secrets in `git status` or logs.
6. `.env.example` matches required keys.
7. Version and changelog updated.
8. Coach can approve a source and a project.
9. Kiosk shortcut works from a cold boot.
10. Tunnel starts and stops cleanly.

## 13. Acceptance criteria

| ID | Criterion |
|---|---|
| OPS-01 | One command starts the app on Windows |
| OPS-02 | Kiosk starts at login and exits only with the coach PIN |
| OPS-03 | LAN mode serves 4 clients without errors |
| OPS-04 | Tunnel mode requires the team code |
| OPS-05 | Offline pack loads within 1 s and shows the banner |
| OPS-06 | Daily backup runs and restore drill succeeds |
| OPS-07 | Monthly cap stops generation at the threshold |
| OPS-08 | Logs contain no secrets or PII |
| OPS-09 | Health endpoint reports DB, Chroma, and packs |
| OPS-10 | Release checklist completed and stored |
| OPS-11 | Incident runbook reviewed with the coach |
| OPS-12 | No default credentials remain in production |
