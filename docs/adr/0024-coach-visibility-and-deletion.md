# ADR-0024: Coach visibility and deletion for v1

- **Status:** Accepted
- **Date:** 2026-12-12
- **Map:** #195 — Assistance evaluation, feedback, and trace map
- **Builds on:** ADR-0019 (run trace), ADR-0021 (capture switch), ADR-0022 (thumbs), ADR-0023 (review queue and rubric)

## Context

Coaches need to see, review, and remove what capture stores. The project has a coach PIN and a two-hour `bioglow_coach` cookie, but no coach screen: the Entry dialog currently ends with “the dashboard arrives next.” There is no trace table, no review code, and no deletion path yet.

The inspector must be useful on a laptop, honest about missing content, safe around children's data, and small enough to build without becoming the analytics dashboard the map excludes.

## Decision

### Surface

Add a dedicated `coach` view, entered from the Entry coach modal after the PIN succeeds. The modal keeps the Evaluation capture panel from ADR-0021 and gains an **Open evaluation** action. Closing the workspace returns to Entry. It is not a kid route and not a separate application.

The workspace has two tabs:

- **Review queue** — the default, ordered by the ADR-0023 severity rules, rendered as a vertical stack of queue cards beside a persistent detail pane, with **Next in queue**.
- **All runs** — a cursor-paginated table without queue ordering.

Both share the same filters and summary.

### Review queue layout

- A queue card shows the question or plan title, harness/phase, status, thumb, latency, queue signal, and review state.
- The selected card is visually distinct, and its run stays visible in the detail pane on the right.
- On narrow widths the pane collapses to list-then-detail, with focus moving into detail and back to the card.
- The card is the primary affordance; the detail is never a modal.
- The queue pages at 50 items like the table; the weekly cap keeps it far smaller.

### All runs

A cursor-paginated table, **50 rows per page**, newest first. Filters:

- harness and phase
- status (`answered`, `candidates`, `refused`, `error`)
- thumbs (`all`, `up`, `down`, `none`)
- review state (`none`, `queued`, `reviewed`, `skipped`)
- date window within retention

Columns: time, harness/phase, status, thumbs, latency, fallback, review state.

Above the table, a summary for the current filter: p50/p95/p99 latency, error count, fallback count, and thumbs counts. It is text and numbers, not a chart.

### Detail

One focused pane:

- **Identity:** request ID, harness/phase/version, timestamp, code revision, content version.
- **Outcome:** status, citations, evidence IDs, plan ID/version, fallback reason.
- **Performance:** latency, deterministic/model split, attempts, tokens, cost.
- **Feedback:** the child's thumb.
- **Review:** rubric controls, reason tag, save, skip, and whether a judge pre-filled it.
- **Content:** redacted input/output preview, or “not captured”.

Provider payloads, stack traces, and raw prompts are never shown because they are never stored.

### Privacy

- Show opaque `team_key`, `member_key`, and `session_key` truncated or not at all.
- Never resolve them to names, avatars, or nicknames.
- No child names in rows, detail, or search.
- Search is by `request_id` only.
- Audience and age mode may appear because they explain expected tone and reading level.
- There is no “show raw” action. Redacted previews are exactly the stored bytes.

### Review interaction

- **Save** is explicit; there is no optimistic update. On success the detail shows the saved label and an `aria-live` confirmation, and stays put.
- **Next in queue** is a separate button, so saving never moves the coach by surprise.
- **Skip** requires a reason tag, is reversible, and sets `review_state=skipped`.
- Editing a saved label is allowed and bumps `updated_at_ms`.
- A judge pre-fill is displayed but never auto-saved; confirmation writes a coach row.

### Deletion

Hard delete only; there is no soft delete, tombstone, or undo. Traces are disposable and retention already removes them.

Controls:

- **Delete this run** — trace, content, feedback, and review rows cascade.
- **Delete filtered** — deletes exactly the current filter's runs after showing the count.
- **Delete all traces** — requires typing `DELETE` because it is a full reset.

Deletion works while capture is off: it opens a short-lived connection and never starts the writer or creates the trace database. Counts of deleted runs, feedback, and reviews are returned.

The list query enforces the retention window itself (`now − chat_retention_days`), so a lagging daily sweep cannot expose out-of-policy rows. A missing database is an empty state; a busy database returns 503 and the coach retries.

### API

Five coach-only routes:

```
GET    /api/coach/traces?harness=&phase=&status=&thumbs=&review=&from=&before=
GET    /api/coach/traces/{request_id}
PUT    /api/coach/traces/{request_id}/review
DELETE /api/coach/traces/{request_id}
POST   /api/coach/traces/delete
```

- The list returns `runs`, `next_cursor`, and the filtered `summary`.
- The cursor is opaque, built from `created_at_ms` and `run_id`, with the same ordering.
- Review body: `{ "action": "save" | "skip", "accuracy": 0 | 1 | 2 | null, "relevancy": 0 | 1 | 2 | null, "reason": "..." | null }`. A missing run returns 409; invalid values return 422.
- Bulk delete body: `{ "scope": "filter" | "all", "filters": {...}, "confirm": "DELETE" }`. Response returns deleted run, feedback, and review counts.
- Every route uses `require_coach`. No inspector route is reachable with a kid session.

### Accessibility

- Semantic table with caption and scoped headers; row actions are buttons.
- Keyboard-complete operation with visible focus; focus moves into detail when opened and back to the row when closed.
- Labelled detail region; `aria-live` announcements for save, skip, and delete.
- Thumbs and review state are conveyed by text and shape, never color alone.
- 44 px controls, plain language, no hover-only actions.
- Two panes on a laptop, list-then-detail on narrow widths.
- Confirmation dialogs trap focus and state the exact count.

### Behaviour and performance

- No auto-refresh, polling, websockets, or background work. A manual **Refresh** button reloads the list; reviews and deletes refresh it too.
- 50 rows per cursor page; the summary is one SQL aggregate over the same filter; detail is fetched on selection.
- Existing trace indexes cover the filters. No full-table scan and no in-memory dataset.

### Export boundary

A single **Export** action passes the current filters to the #204 endpoint. The inspector never assembles a file, names one, or replays. Until #204 lands, the action is hidden rather than half-working. Replay and file schema belong entirely to #204.

### Boundary to future analytics

The workspace is operational: review, inspect, delete, and trigger export. It has no trend charts, cross-team views, scheduled reports, alerting, live monitoring, or experiments. The performance summary describes the current filter only. Richer analytics is a separate effort; #206 owns acceptance.

### Prototype outcome

The #207 prototype compared three variants: inline review, split workbench, and one-at-a-time. **The split workbench won** on 2026-12-12.

Adopted from the prototype:

- **Queue cards plus a persistent detail pane** for the Review queue. The table remains for All runs.
- **Compact, labelled thumbs** in response footers. The visual size shrinks, but the hit target stays at least 44 px; labels remain visible in Sprout and Builder.
- **Request IDs stay out of child surfaces.** They appear only in coach detail.
- **Off shows existing traces** with a “new runs are not recorded” banner, rather than an empty inspector.
- **Delete all moves away from Export**, behind the typed `DELETE` confirmation already required.
- Copy softens “your coach can see this” toward “this helps your coach”, pending a child-eye check.

Not adopted:

- The prototype’s combined **Save & next**. This ADR keeps explicit **Save** and a separate **Next in queue**, so a save never moves the coach by surprise.

The full prototype and losing variants remain on the `prototype/assistance-feedback` branch as the primary source; main keeps only this decision.

## Consequences

- Coaches can close the loop on queue items and clean up traces without editing SQLite or restarting.
- Missing content is explicit, so the inspector never implies it saw text it does not have.
- Hard deletion is simple and predictable; the typed phrase is the only guard against a full reset.
- Retention is enforced twice — sweep and query — which is cheap and prevents lag from exposing old rows.
- The inspector stays one screen, keeping the build small and the privacy surface narrow.
- Export remains a thin handoff, avoiding a second dataset implementation.
- Capture-off cleanup still works, so privacy does not depend on the switch.

## Considered options

- **Put the inspector in the Entry modal.** Rejected: a table, detail pane, and filters need room.
- **A separate coach application.** Rejected: one view inside the existing shell is enough.
- **Show raw or reconstructed text.** Rejected: it is not stored and would break the privacy contract.
- **Soft delete.** Rejected: unnecessary state and a second retention concept.
- **Undo toast for deletion.** Rejected: it would require tombstones.
- **Resolve member keys to names.** Rejected: re-identifies children in a trace surface.
- **Optimistic review saving.** Rejected: labels are deliberate and low-volume.
- **Auto-advance after save.** Rejected: it can skip a run unintentionally.
- **Auto-refresh the table.** Rejected: it fights reading and adds load for no benefit.
- **A built-in CSV/JSON export.** Rejected: duplicates #204 and risks a second schema.
- **Hide rows beyond retention only via the sweep.** Rejected: a lagging sweep would leak old runs.
- **Trend charts and alerts in v1.** Rejected: out of scope and noisy on one laptop.
