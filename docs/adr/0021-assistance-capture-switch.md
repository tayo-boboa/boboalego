# ADR-0021: Assistance capture switch and coach control

- **Status:** Accepted
- **Date:** 2026-12-12
- **Map:** #195 — Assistance evaluation, feedback, and trace map
- **Builds on:** ADR-0018 (harness identity), ADR-0019 (run trace), ADR-0020 (capture seam)

## Context

Capture must be off by default, but a coach must be able to turn it on and off on the club laptop without editing files or restarting the process. The switch is privacy-sensitive: it decides whether run traces are written and whether thumbs controls appear. It must work offline, survive restarts, and never block kid entry or coach sign-in.

The project already has a coach PIN, a `bioglow_coach` cookie, and a `require_coach` dependency. It has no settings table and no coach dashboard; the Entry coach dialog currently ends with “dashboard arrives next.”

## Decision

### Configuration

Two environment defaults:

- `BIOGLOW_ASSISTANCE_TRACE` — boolean, default **off**
- `BIOGLOW_ASSISTANCE_TRACE_CONTENT` — `none` or `redacted`, default `none`

The env value is a **default**, not a hard kill switch. A DB coach setting overrides it per field in both directions. Deleting the DB key restores the env default. Without this rule, a default-off env would make the coach switch unusable.

Invalid values fall back safely:

- invalid or unreadable DB key → use the env value and set `settings_ok=false`
- invalid env content → use `none`, log a warning, and set `settings_ok=false`
- `raw` is never accepted; the API rejects it with 422

### Storage

Add to the existing `bioglow.sqlite3` schema:

```sql
CREATE TABLE IF NOT EXISTS app_settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

Keys:

- `assistance_trace_enabled` — `on` or `off`
- `assistance_trace_content` — `none` or `redacted`

The auth DB is always open, so the coach choice survives while the trace DB is closed. `updated_at` is the only audit field; no personal identity is stored. Writes that change both keys happen in one transaction.

### Resolution

Resolve each field independently and report its source:

```json
{
  "enabled": true,
  "enabled_source": "coach",
  "content_mode": "none",
  "content_source": "env",
  "env": { "enabled": false, "content_mode": "none" },
  "settings_ok": true,
  "capture": { "...": "..." },
  "retention_days": 30
}
```

`enabled_source` and `content_source` are `env` or `coach`. `capture` is the ADR-0020 health object. `retention_days` is the existing `chat_retention_days`.

### Scope and auth

The switch is installation-wide. There is no per-team or per-session switch: this is a single-team laptop, and per-session capture would fragment the dataset and confuse the UI.

All three coach endpoints require `require_coach`:

- `GET /api/coach/assistance-trace` — effective state and sources
- `PUT /api/coach/assistance-trace` — partial `{enabled, content_mode}`
- `DELETE /api/coach/assistance-trace` — delete coach overrides, restoring env defaults

`PUT` validates `content_mode` against the enum, writes only the provided keys in one transaction, then applies the sink change. An empty body is a no-op that returns the current state. `DELETE` is idempotent.

If the DB write fails, return 500 and change nothing at runtime. If the write succeeds but the sink cannot start, keep the saved setting, return 200, and report `capture.healthy=false` with the error class. The saved choice is the coach’s intent; the health object carries the failure.

### Coach panel

Replace the “dashboard arrives next” message with a minimal **Evaluation capture** panel in the Entry coach dialog. The panel contains:

- the main capture toggle
- a separate “Also store redacted answer text” checkbox
- effective state and per-field source (`Default from environment` or `Set by coach`)
- capture health counters and `last_error_class`
- retention days and a short privacy note
- a warning when `settings_ok=false`
- **Save** and **Use defaults** actions

The main switch stays binary. Content capture is a subordinate explicit opt-in, default off, with a warning that redaction reduces risk but does not guarantee anonymity. There is no extra confirmation modal. Settings changes apply at runtime; no restart is required.

The panel does not list or delete traces. That belongs to #205.

### Off semantics

When capture is off:

- no new trace writes
- the sink has no connection and no writer thread
- assistance responses omit `request_id` and `conversation_id`
- thumbs controls are hidden because there is no feedback target
- the feedback endpoint rejects writes
- existing traces remain; off is not a purge
- health reports `enabled=false`, `healthy=true`, and zeroed counters

When capture is on but the writer circuit is open, ADR-0020 omits the IDs and reports `healthy=false`.

### Retention

A retention sweep runs on every startup regardless of switch state, using `chat_retention_days`. While capture is on, it runs once a day. Turning the switch off does not delete traces; #205 owns the inspector and deletion UI.

### Offline and failure

The whole control path is local and works offline: coach login, settings read/write, sink start/stop, and health. A settings read failure falls back to the env default and shows a degraded state; it never blocks coach sign-in or kid entry.

### Feedback gate

While capture is off, feedback writes are rejected because no trace exists to attach them to. The kid UI hides thumbs whenever a response has no `request_id`. #202 owns the exact rejection status and control placement; #201 defines only the gate.

## Consequences

- The coach can enable evaluation from the existing PIN dialog without editing `.env` or restarting.
- A default-off environment stays safe, while a coach override can still turn capture on.
- Settings survive restarts, and deleting the override returns to the deployment default.
- Off is reversible and non-destructive; traces and content remain until retention or #205 deletion.
- Per-field sources make it obvious why capture is on or off.
- A saved setting can coexist with an unhealthy sink; the panel must show both, rather than silently reverting the coach’s choice.
- Invalid configuration degrades to a safe value instead of crashing the app.

## Considered options

- **Env-only switch.** Rejected: it requires editing files and a restart on the club laptop.
- **A hard env kill switch.** Rejected: a default-off env would prevent the coach from ever enabling capture.
- **Per-team or per-session scope.** Rejected: unnecessary for one team and harmful to dataset coherence.
- **A three-state switch.** Rejected: it conflates capture with content mode; a separate checkbox is clearer and safer.
- **A separate settings database.** Rejected: the auth DB is always open and already transactional.
- **Instant toggles.** Rejected: an explicit Save applies the switch and content choice together and avoids accidental capture.
- **Auto-delete on off.** Rejected: turning off should not destroy evidence; deletion is a separate, deliberate action.
- **Returning 503 when the sink fails to start.** Rejected: the setting is saved and the health object is the right place to report the sink failure.
