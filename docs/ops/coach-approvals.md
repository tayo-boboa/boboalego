# Coach approvals and safety log

Two coach screens: **Approvals** (sources and projects) and **Safety log** (blocked events). Both require the coach PIN.

Once you sign in, a coach bar stays at the top of every coach page with **Workspace**, **Approvals**, **Safety log**, and **Exit coach**. Moving between them never returns you to the login screen. The session ends after **15 minutes of inactivity** and slides while you keep using it; **Exit coach** clears it immediately. Members and pending sessions use the 15-minute rule; visitors get 2 hours.

## Sources

The pending queue lists indexed chunks that are not approved. Approving flips the `approved` flag in both stores retrieval reads from (SQLite FTS and Chroma metadata); the text is untouched, so no re-ingest and no re-embedding happens.

- **Approve** — the chunk becomes retrievable on the next question.
- **Keep hidden** — leaves it pending; it stays out of retrieval.
- **Approve all shown** — batch approval of the visible page.

Nothing is visible to children until it is both approved and kid-visible in its metadata. Rejection is reversible from the same screen.

## Projects

Three states matter: `pending`, `approved`, `rejected`.

- **Approve** — the project becomes recallable and visible to its team.
- **Unpublish** — returns an approved project to `pending`; the video and transcript stay on disk.
- **Reject** — keeps it out of the children's views.
- **Delete** — removes the database rows, chunks, and the media file. This cannot be undone and asks for confirmation.

Deleting a project never touches source approvals or the safety log.

## Safety log

Every refusal writes one row: severity, category, harness, route, time, and the run id when capture is on. It never stores the child's message or the reply, so the log works with capture off.

- Severity comes from the category: self-harm/unsafe = **urgent**, PII/injection = **warn**, links/off-topic = **info**.
- Retention is 90 days, independent of the 30-day trace window.
- **Acknowledge** clears a single event; **Acknowledge urgent** clears all open urgent events.
- An open urgent event shows a red banner in the coach workspace and the Entry coach panel. The workspace polls every 15 seconds; the log refreshes on a timer too.
- Use the log to spot patterns (a category spiking, a harness refusing too often), not to reconstruct conversations.

## What is not here

The log records what the current screen policy blocks. Expanding that policy is T-016; this screen must not become the place where blocking rules are invented. The twenty fixed probes and their expected handling stay in `tests/eval/safety.json`.

## Troubleshooting

| Symptom | Action |
|---|---|
| Sources tab always empty | The index has nothing unapproved, or ingestion has not run. Check `/api/health` and the ingest report. |
| Approval returns 503 | The index is locked or Chroma failed. Retry; if Chroma fails after FTS updated, re-run the approval to resync. |
| Safety log empty but refusals happened | The message was not screened (local error) or the event fell outside the 90-day window. |
| Urgent banner will not clear | Acknowledge the events in the safety log; the banner polls every 15 seconds. |
| Project delete leaves a file | The path escaped the media directory and was intentionally not unlinked; remove it manually and record why. |

## System pulse

**Pulse** in the coach bar is the housekeeping view. It is local only and never sends data anywhere.

- Capture state, last trace age, written/dropped deltas since the previous pulse, write and redaction errors.
- Disk free, trace DB and WAL sizes, safety DB, dataset and report folder sizes.
- Safety counts for the last 24 hours, open urgent events, and the last evaluation gate result.
- Warnings appear as banners: writer unhealthy, no trace for 24 h, dropped traces, urgent safety, low disk, red gate.
- **Copy report** puts the JSON on the clipboard. The same snapshot is written hourly to `data/status/pulse.json`, with a seven-day ring in `data/status/pulse-history.jsonl`.
- The pulse is computed on demand for the screen and recorded by the hourly task; it does not replace `/api/health`.

If a warning stays red, use the matching runbook section (capture health, safety log, or the evaluation gate).
