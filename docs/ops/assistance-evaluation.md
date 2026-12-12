# Assistance evaluation runbook

Operational source for runtime assistance capture. The decisions live in ADR-0018 through ADR-0026; this page is the procedure. Update it when a step changes. The coach-facing one-pager is [`coach-assistance-note.md`](coach-assistance-note.md).

## What is stored

One row per assistance run in `data/assistance-traces.sqlite3`: harness id/phase/version, status, mode, latency, provider attempt metadata, evidence IDs and scores, and an HMAC of the team/member/session. Text is **not** stored by default. With `redacted` content mode, the final input and child-facing output are stored after local redaction; refusals never store text.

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

## Daily review (about 10 minutes)

1. Coach modal → **Open evaluation**.
2. **Review queue** is ordered: errors → provider/timeout/validation fallbacks → down votes → low confidence → control sample, oldest first.
3. Select a card. The detail pane shows version, latency, provider, evidence, the redacted preview (if captured), and the child's thumb.
4. Score accuracy 0–2 and relevancy 0–2, pick one reason tag, and choose **Save review**. **Save** never advances the queue; use **Next in queue** when ready.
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
