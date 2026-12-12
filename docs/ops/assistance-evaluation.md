# Assistance evaluation runbook

Operational source for runtime assistance capture. The decisions live in ADR-0018 through ADR-0027; this page is the procedure. Update it when a step changes. The coach-facing one-pager is [`coach-assistance-note.md`](coach-assistance-note.md).

## What is stored

One row per assistance run in `data/assistance-traces.sqlite3`: harness id/phase/version, status, mode, latency, provider attempt metadata, evidence IDs and scores, and an HMAC of the team/member/session. Prompt and answer text is **not** stored by default. With `redacted` content mode, the final input and child-facing output are stored after local redaction; refusals never store them. The one exception is the optional feedback note (ADR-0027): it is capped, off unless capture is on, and redacted at write and export.

Never stored: API keys, provider payloads, raw prompts, stack traces, raw opaque IDs, audio.

## Enable and disable

1. Open the app and choose **Coach** on the Entry screen.
2. Enter the PIN. The **Evaluation capture** panel appears.
3. Set **Capture assistance runs**. Leave **Also store redacted answer text** off unless you need text samples.
4. Choose **Save**. Changes apply immediately; no restart.
5. **Use defaults** removes the coach override and returns to the environment values.

The same switch is also in the evaluation workspace header (**Turn capture on / off**), with a persistent banner whenever capture is off or the writer is unhealthy. The Entry panel and the workspace write the same setting.

Environment defaults live in `.env`:

```
BIOGLOW_ASSISTANCE_TRACE=false
BIOGLOW_ASSISTANCE_TRACE_CONTENT=none
```

Delete the keys in the DB (or use **Use defaults**) to restore these. Off stops writes, removes request IDs and thumbs, and keeps existing traces.

## Coach access and sign-in codes

Members and pending sessions end after **15 minutes of inactivity**; visitors get **2 hours** so a demo table is not kicked while a coach helps elsewhere. The 12-hour absolute cap still applies. Coach sessions use the same 15-minute idle window, refreshed by any coach request and ended by **Exit coach**.

The coach PIN is `BIOGLOW_COACH_PIN`, default **`coach-me`**. The team code is `BIOGLOW_TEAM_CODE`, default `change-me`. Both are weak defaults: change them before a club session.

Only a coach can change either code. Open the coach panel, sign in, and use **Sign-in codes** below the capture panel:

1. Enter the **current coach PIN**.
2. Optionally set a **new team code** and/or a **new coach PIN**.
3. Choose **Change codes**.

Effects:

- A **team code** change signs out every child session; children must enter the new code. The stored hash is authoritative, so restarting with the old `.env` value does not undo it.
- A **coach PIN** change signs out every other coach browser and keeps this one signed in. A warning appears while the weak default PIN is still in use.
- The new coach PIN is stored as a PBKDF2 hash in the auth database, never in plain text. The environment PIN stays the default until a coach sets one.
- Session cookies are HMAC-signed, slide on each coach request, and expire after **15 minutes of inactivity**. They are `HttpOnly` + `SameSite=Strict`. The old fixed `bioglow_coach=coach` cookie no longer works.
- `data/coach-auth.key` is the local signing key (mode `0600`, gitignored). Deleting it silently signs out every coach; that is the recovery path if a laptop is lost.

Forgotten coach PIN: set `BIOGLOW_COACH_PIN` in `.env`, delete the `coach_pin_hash` row from the auth database (`app_settings`), restart, then sign in with the env value. Five wrong PINs lock sign-in for about a minute.

## Feedback notes

A child can add a short note after a thumb: **Add a note** appears once a vote is chosen, and the note can be typed or spoken with the mic. Notes are capped at 140 characters, redacted on the server before storage, and redacted again at export. They are only available while capture is on.

- Identity is still just the avatar nickname, coach, or visitor. Never ask for a name, school, or address; the help text says so too.
- A coach note on a reviewed run is stored locally (`run_reviews.note`, up to 2000 characters) and is redacted when a dataset is exported.
- Redaction reduces risk; it is not a guarantee. Delete the run if a note contains a personal detail.
- Exports carry `notes: {child, coach}` and set `contains_content=redacted` when any note exists. The manual PII review covers notes.

## Daily review (about 10 minutes)

1. Coach modal → **Open evaluation**.
2. The coach bar stays on every coach page: **Workspace**, **Approvals**, **Safety log**, **Exit coach**. Sign in once; page changes do not return you to the PIN.
2. **Review queue** is ordered: errors → provider/timeout/validation fallbacks → down votes → low confidence → control sample, oldest first.
3. Select a card. The detail pane shows version, latency, provider, evidence, the redacted preview (if captured), and the child's thumb.
4. Score accuracy 0–2 and relevancy 0–2, pick one reason tag, and add a note if it helps (typed or spoken). Choose **Save review**. **Save** never advances the queue; use **Next in queue** when ready.
5. Use **Skip** only with a reason; it moves the run to Skipped and it stays visible in All runs.
6. Use **All runs** to search by filter rather than by memory. Search is by filter and request ID only; there is no name search.

The weekly cap is 40 reviews. The counter sits in the tab bar.

## Export and replay (monthly or before a release)

```powershell
python scripts/export_assistance_dataset.py
python scripts/export_assistance_dataset.py --list
python scripts/replay_assistance.py --dataset data/datasets/assistance-<stamp>-<hash>
```

- Export writes `manifest.json` and `runs.jsonl` under `data/datasets/` and prints the path, record count, and hash root.
- One record per response fingerprint; feedback is aggregated; no child keys are exported.
- Replay verifies file and record hashes, then labels each record `pass`, `fail`, `needs_review`, or `error`. Version drift is explicit, never silently compared. It never calls a provider.
- Reports go to `data/reports/`. T-017 owns whether a failure blocks release.
- `data/datasets/` is gitignored and never statically served.

Prune old exports deliberately:

```powershell
python scripts/export_assistance_dataset.py --prune --older-than 90 --confirm
```

Pruning refuses without `--confirm`. Export cleanup is never automatic.

## Deletion

- **Delete this run** removes the trace, content, votes, and reviews.
- **Delete filtered** removes exactly the runs matching the current filters, after showing the count.
- **Delete all traces** requires typing `DELETE`.

Deletion works while capture is off. There is no undo and no tombstone.

## Health and troubleshooting

`GET /api/health` → `capture`:

- `enabled` — coach or environment state.
- `healthy` — writer running and circuit closed.
- `written`, `dropped`, `write_errors`, `redaction_errors` — since process start.
- `last_error_class` — `busy`, `disk_full`, `permission`, `corrupt`, `schema`, `redaction`, or `unknown`.
- `registry_ok`, `content_ok` — identity and content hashes resolved.

| Symptom | Action |
|---|---|
| Thumbs missing | Capture is off, the writer circuit is open, or the run predates capture. Check health, then toggle off and on. |
| `healthy=false` with `disk_full` | Free disk space; toggle capture off and on to reset the circuit. Assistance still works without capture. |
| `permission` or `corrupt` | Stop, move `data/assistance-traces.sqlite3` aside, toggle on to recreate it. Traces are disposable; exports are not affected. |
| `schema` | The store is newer than the code. Update the app; never migrate inside a request. |
| Feedback returns 503 | The store is busy; retry. The child UI reverts the thumb. |
| Inspector 503 | SQLite is locked; wait and refresh. |
| Coach panel returns 403 `COACH_EXPIRED` | The coach was idle for 15 minutes, or the PIN changed. Enter the PIN again. |
| Coach sign-in returns 429 | Five wrong PINs inside a minute. Wait for the message's countdown, then retry. |
| `settings_ok=false` | A stored or environment value is invalid. Save a valid value or **Use defaults**. |

## Rollback

1. Coach panel → **Use defaults**, or set `BIOGLOW_ASSISTANCE_TRACE=false`.
2. Confirm `GET /api/health` shows `capture.enabled=false` and no writer is running.
3. Keep traces unless a deletion is intended; off never purges.
4. If a corrupt store blocks startup, move the database aside and restart; assistance is unaffected.

## Privacy

- Redaction reduces risk; it does not guarantee anonymity. Do not type child names into any field.
- A manual export review is part of the release gate: record date, initials, record count, `contains_content`, and file hash.
- Exports leave the laptop only by deliberate coach action.
