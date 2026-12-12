# ADR-0022: Thumbs feedback semantics, binding, and placement

- **Status:** Accepted
- **Date:** 2026-12-12
- **Map:** #195 — Assistance evaluation, feedback, and trace map
- **Amended by:** ADR-0027 (short feedback notes)
- **Builds on:** ADR-0018 (harness identity), ADR-0019 (run trace), ADR-0020 (capture seam), ADR-0021 (capture switch)

## Context

ADR-0019 fixed the `assistance_feedback` table shape but deliberately left its meaning to this decision: one row per `(run_id, source)` with a `value`. ADR-0021 decided that capture being off removes the feedback target and that thumbs are hidden whenever a response lacks a `request_id`.

The remaining questions are what a thumb means, which responses carry the control, who may vote, how change and undo work, and exactly what the API and the shared control must do. The audience is children in Sprout and Builder modes, on a laptop, often offline, and the feedback must be useful for evaluation without turning the child interface into a survey.

## Decision

### Meaning

A thumb answers one question: **“Did this help?”**

- **up** — this helped me
- **down** — this did not help me

It is a usefulness signal, not a factual-accuracy verdict. V1 has no reason picker, no free text, and no numeric scale. The raw binary is stored as given; mapping thumbs to accuracy and relevancy belongs to #203, which can also filter by run status, evidence, or harness.

### Binding

One vote per assistance run, bound to `run_id`/`request_id`, rating the whole response. There are no per-session, per-claim, or per-component votes.

The response body already carries `request_id` while capture is active (ADR-0020), and every assistance payload carries `harness` and, where applicable, `plan_id` and `plan_version`. Game Lab therefore preserves plan version through the run without a second binding.

A vote is bound to the exact run the child saw. Feedback for a superseded response targets the old run; a new response is a new target.

### Coverage and placement

Every assistance payload that carries a `request_id` gets one control:

- slide-helper and build-helper starter messages and chat replies
- Ask answers, including deterministic candidates and safety refusals
- project recall answers
- Game Lab describe, plan, and intent results

A failed local error bubble has no run and therefore no control.

Placement:

- **Slide helper / build helper** — directly under the assistant message bubble.
- **Ask** — inside the answer card, after the read-aloud and expand actions.
- **Game Lab** — after the plan card, in the reply area.
- **Project recall** — inside the recall answer card, matching Ask.

#203 may filter by status when scoring; #202 does not hide controls by status.

### Who may vote

The schema and API reserve `source=coach`, but v1 exposes child feedback only. Coach rating belongs to the coach inspector in #205, where a second row per run can coexist with the child's. The kid UI never shows two votes.

The server sets `source=child`; the client cannot choose it.

### Change and undo

- Clicking the **other** thumb changes the vote.
- Clicking the **selected** thumb again clears the vote.
- The UI updates optimistically, reverts on failure, and disables both buttons while a request is in flight.
- Success shows a brief “Thanks”; failure shows a friendly retry message, never a raw error.
- Last write wins per `(run_id, source)`.

There is no confirmation step and no undo toast. The two-state control is its own undo.

### API contract

Both routes require an authenticated child (`require_kid`) and the existing rate limiter (`check_rate`).

```
PUT    /api/assistance/feedback/{request_id}
       body: { "value": "up" | "down" }
DELETE /api/assistance/feedback/{request_id}
```

- `PUT` is an idempotent upsert; `DELETE` is idempotent.
- The server maps `up` to `1` and `down` to `0`.
- The server writes `source=child` and `created_at_ms`.
- A vote is accepted only when the run's `session_key` and `member_key` match the caller's. Ownership is checked against the trace record, not trusted from the client.
- Unknown, foreign, or already-swept run IDs return **404**.
- Capture off, or a run without a writable trace, returns **409**.
- An unknown `value` returns **422**.
- A storage failure returns **503**, and the client reverts.
- Responses are minimal: the accepted `request_id`, `value`, and `source`, so the UI can confirm state without re-reading the run.

The endpoint lives with the other assistance routes and does not call a model.

### Write path

Feedback is written synchronously through a dedicated store method on a short-lived WAL connection. It does not go through the trace writer queue: it is user-initiated, off the assistance response path, and must report success or failure immediately.

Feedback rows reference `assistance_runs(run_id)` with `ON DELETE CASCADE`, so retention or #205 deletion removes votes with their runs.

### Shared control

One `ThumbFeedback` component serves all surfaces. Requirements:

- Two buttons, each at least 44 px, with visible text labels: “Helped me” and “Not quite”.
- `aria-pressed` reflects the current vote; selection is visible through more than color.
- Keyboard focus and activation work; buttons have discernible names.
- An `aria-live` region announces the saved or cleared state.
- A short accessible description states that the coach can see the response.
- Copy is plain enough for Sprout and Builder; no jargon.
- No modal, no reason picker, no free text.

The component takes `requestId`, an optional initial value, and a save callback, and renders nothing when `requestId` is absent. That absence is the single gate that hides feedback while capture is off.

**Prototype note (2026-12-12):** the #207 split-workbench variant won with a **compact** version of this control. The buttons look smaller, but the hit target stays at least 44 px and both labels stay visible. The confirmation copy moves from “your coach can see this” toward “this helps your coach”, which is less surveillance-flavoured; the coach-visibility facts and the accessible description are unchanged.

## Consequences

- The dataset gets one comparable usefulness signal per run with minimal child effort.
- Binding to `request_id` keeps votes exact across retries, superseded answers, and plan revisions.
- Optimistic UI needs revert handling, but the endpoint is small and idempotent.
- Child-only v1 keeps the interface unambiguous; coach rows remain possible without a schema change.
- Synchronous writes keep feedback truthful at the cost of a rare 503.
- Because the control is gated on `request_id`, the capture switch automatically controls feedback with no second flag.
- Votes cascade with traces, so deletion and retention stay coherent.

## Considered options

- **A three-state or star scale.** Rejected: more cognitive load for children and no clearer v1 signal.
- **A reason picker after a down vote.** Rejected: it interrupts play; #203 can infer causes from traces.
- **Per-message or per-claim voting.** Rejected: it multiplies taps and complicates scoring.
- **Letting the coach vote in the same control now.** Rejected: dual votes in the kid UI invite confusion; #205 owns coach rating.
- **Writing through the trace queue.** Rejected: feedback needs immediate success or failure, not best-effort batching.
- **Trusting a client-supplied run owner.** Rejected: ownership must come from the stored run.
- **Returning 200 for unknown runs.** Rejected: silent success would hide stale or foreign IDs during development and evaluation.
- **A separate feedback feature flag.** Rejected: `request_id` presence already expresses whether a run can be rated.
