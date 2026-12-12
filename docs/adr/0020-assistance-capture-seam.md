# ADR-0020: Assistance capture seam, overhead, and failure behavior

- **Status:** Accepted
- **Date:** 2026-12-12
- **Map:** #195 — Assistance evaluation, feedback, and trace map
- **Builds on:** ADR-0018 (harness identity), ADR-0019 (run trace contract)

## Context

ADR-0019 defines what a run trace contains. This decision defines where capture happens, how it is written, what it costs the child-facing request, and what happens when the store is slow, full, broken, or switched off.

The constraints are strict:

- capture must never change or delay an assistance response in a user-visible way;
- no capture path may call a model or open a network connection;
- the default is off, and off must mean no trace connection and no writer thread;
- the club laptop runs one local process, and traces are disposable.

## Decision

### Seam

Use a shared `AssistanceRun` context manager plus a `finish(payload, response)` helper in `src/bioglow/assistance_trace.py`.

Each of the nine assistance handlers calls the context manager at its boundary. There is no global middleware: middleware cannot see intent, evidence, safety category, plan version, or fallback state, and would capture the wrong scope.

The helper:

1. adds `harness: { id, phase, version }` to every assistance payload and sets `X-Bioglow-Harness`;
2. when capture is active, adds `request_id` and `conversation_id` and sets `X-Request-Id`;
3. prepares one immutable record — HMACs, redaction, timings, evidence, and JSON — and enqueues it with `put_nowait`;
4. returns the payload unchanged otherwise.

“Active” means the coach switch is on and the writer circuit is closed. A request ID is never issued for a run that cannot be written.

### Writer and lifecycle

One daemon writer thread per process owns one SQLite connection to `data/assistance-traces.sqlite3`.

- Queue: `queue.Queue(maxsize=1024)`.
- Writer: waits up to 250 ms for the first item, drains up to 100 items, inserts the run and any `run_content` row in one transaction, and commits.
- SQLite: `journal_mode=WAL`, `synchronous=NORMAL`, `busy_timeout=1000`, `foreign_keys=ON`.
- Connection is created and used only on the writer thread; no connection is shared with request threads.

The sink starts when capture is enabled and stops when it is disabled. FastAPI lifespan guarantees a final stop. Shutdown drains the queue for up to 2 s; anything left is dropped and counted.

The coach switch applies at runtime: enabling opens the DB, verifies/migrates the schema, and starts the writer; disabling stops new enqueues, drains, and closes the connection. Off means no connection, no thread, no salt read, and no write.

### Overhead budget

Capture adds at most **p95 10 ms** and **p99 25 ms** of route time, with zero added model calls and zero synchronous database work on the request path.

Overhead is measured around the capture preparation and enqueue inside `finish`, not around provider time. A repeatable benchmark runs 1,000 synthetic assistance runs per harness in both `none` and `redacted` content modes and reports p50/p95/p99. A pytest gate asserts the p95 and p99 caps with a generous machine allowance; the detailed report stays manual. No production overhead field is added to the trace.

### What is traced

Trace every run that produces an assistance payload:

- starter GETs, slide and build chat
- Ask, including project recall
- Game Lab describe, plan, and intent
- deterministic, offline, refused, and model-assisted outcomes

Skip expected 4xx responses such as 400 validation, 401/403 auth, 404 missing slide or build, and 429 rate limit: no assistance was produced. An unexpected 5xx after a run starts is traced with `status=error` and an `error_class`, then re-raised so FastAPI’s normal error handler still answers.

### Failure behavior

Capture never raises into a route.

| Condition | Behavior |
|---|---|
| Queue full | Drop the newest record; increment `dropped`; warning once, then rate-limited |
| Preparation fails | Drop the record; increment `dropped`; response unchanged |
| Redaction fails | Drop the `run_content` row only; keep the run; increment `redaction_errors` |
| Writer busy/locked | Increment `write_errors`; retry next batch; do not open the circuit |
| Disk full, permission, corruption | Open the circuit; stop the writer; health `healthy=false`; assistance continues |
| Schema newer than supported | Open the circuit with `last_error_class=schema`; never migrate inside a request |
| Startup failure | Capture stays inactive; health shows the error; the app still starts |
| Shutdown timeout | Drop the remainder; increment `dropped`; close cleanly |

An open circuit stays open until process restart or the coach toggles capture off and on. There is no automatic retry loop, so a full disk cannot cause repeated error churn. While the circuit is open, new responses omit `request_id` and `conversation_id` and the UI has no feedback target.

A missing harness identity or content version becomes `unknown`; capture continues and health reports `registry_ok=false` or `content_ok=false`. A missing salt is generated. An unreadable or corrupt salt is rotated with a warning, making old keys unlinkable but keeping new traces working.

### Health

`/health` gains a `capture` object:

```json
{
  "enabled": true,
  "healthy": true,
  "content_mode": "none",
  "queued": 0,
  "written": 0,
  "dropped": 0,
  "write_errors": 0,
  "redaction_errors": 0,
  "last_error_class": null,
  "registry_ok": true,
  "content_ok": true
}
```

Counters are in-memory per process and reset on restart. `last_error_class` is one of `busy`, `disk_full`, `permission`, `corrupt`, `schema`, `redaction`, or `unknown`. No record content, key, or path is exposed.

### Concurrency

The laptop deployment assumes one uvicorn worker. Handlers run in FastAPI’s threadpool; the writer is the only thread that touches the trace connection. If multiple workers are ever used, each process gets its own queue and writer and SQLite WAL serializes commits. There is no cross-process queue and no shared connection.

### Verification

- A coverage test enumerates all nine assistance routes and fails if any bypasses `AssistanceRun`.
- A response-shape test proves payloads and headers are unchanged when capture is off, regardless of queue or database state.
- Fault tests cover queue overflow, read-only database, disk-full simulation, writer exception, shutdown drain, runtime toggle, and circuit-open behavior.
- A benchmark enforces the p95/p99 capture caps for both content modes.

## Consequences

- The child-facing path only pays preparation and enqueue cost; database latency stays off the request thread.
- Losing the last queued records on power loss is acceptable because `synchronous=NORMAL` and traces are disposable.
- A full disk degrades evaluation, not assistance; the coach sees the open circuit in health.
- Response bodies have two shapes: with IDs when capture is active and without them when it is off or degraded.
- Expected 4xx traffic is absent from the dataset, which keeps evaluation focused on actual assistance.
- Runtime toggling adds a lifecycle lock, but avoids a restart requirement for the coach switch.

## Considered options

- **Global middleware.** Rejected: it cannot see the evidence and would trace the wrong boundary.
- **A decorator per route.** Rejected: header and body injection still need a shared helper, and the decorator hides the payload shape.
- **Synchronous write.** Rejected: it puts SQLite latency on the child path.
- **Unbounded queue.** Rejected: a slow disk would grow memory without limit.
- **Drop oldest.** Rejected: newest runs are the ones a coach is most likely to inspect.
- **Automatic circuit retry.** Rejected: a full disk would churn errors continuously.
- **Sampling in v1.** Rejected: volume is small, and sampling would bias thumbs.
- **A shared multi-worker queue.** Rejected: unnecessary complexity for one laptop process.
