# Local trace and feedback tooling for assistance runs

**Research date:** 2026-12-11  
**Question:** What should store and visualize assistance traces and thumbs feedback on the club laptop? Compare MLflow, self-hosted Langfuse, Arize Phoenix/OpenInference, OpenTelemetry GenAI semantic conventions, and a SQLite/JSONL-only baseline.

**Answer:** **Own the store.** Use a thin SQLite trace + feedback sink inside the existing FastAPI process, with a field vocabulary borrowed from the OpenTelemetry GenAI semantic conventions, and keep an OTLP/JSONL export seam so a UI can be attached later. **MLflow is not the default**; it is one of two viable "attach a UI later" adapters, and the heavier one. If a visual UI is mandatory in v1, adopt **Phoenix** (`pip install arize-phoenix`, `phoenix serve`, SQLite backend) rather than MLflow or Langfuse.

## Why not the obvious default

The ticket asks which *tool* should store and visualize traces. The constraints make the tool question secondary to the **capture contract** question: no child PII, no cloud, 30-day retention, never block or change an assistance response, no extra model calls for five harnesses. A hosted-style trace product is mostly a UI plus a trace schema; the hard part here is the schema and the guarantee that capture cannot hurt the child-facing path.

Both "real" candidates have costs that are disproportionate to the v1 deliverable (a versioned dataset and offline replay):

- **Langfuse self-hosted** is seven services (web, worker, AI Gateway, ClickHouse, MinIO, Redis, Postgres) and its own docker-compose guide sizes the host at **4 cores, 16 GiB RAM, 100 GiB disk**. On Windows it explicitly needs **WSL or Git Bash** plus Docker Desktop. Built-in data-retention policies, server-side masking, and audit logs are **enterprise-licence** features, so the 30-day child-data retention rule would not be enforceable in the free edition. ([Langfuse docker compose](https://langfuse.com/self-hosting/deployment/docker-compose); [licence keys](https://langfuse.com/self-hosting/license-key))
- **MLflow** is Apache-2.0 and genuinely capable — SQLite is the default backend store, tracing is OTel-compatible, async logging is on by default, and `log_feedback` / datasets-from-traces are exactly the right primitives. But the full package is roughly **1 GB and 20+ dependencies**, it wants a long-lived `mlflow server` process, its database schema migrates in place on upgrade, and trace inputs/outputs are captured by default with masking as a configuration step. The club does not need experiments, model registry, prompt registry, or LLM-judge monitoring. ([MLflow tracing](https://mlflow.org/docs/latest/genai/tracing/); [backend stores](https://github.com/mlflow/mlflow/blob/master/docs/docs/self-hosting/architecture/backend-store.mdx); [feedback](https://github.com/mlflow/mlflow/blob/master/docs/docs/genai/tracing/collect-user-feedback/index.mdx); [lightweight SDK](https://github.com/mlflow/mlflow/blob/master/docs/docs/genai/tracing/lightweight-sdk.mdx))

## Decision matrix

Legend: ✅ strong fit · ◐ partial / needs care · ✕ weak fit · — not applicable.

| Criterion | MLflow (SQLite backend) | Langfuse (self-hosted) | Phoenix / OpenInference | OTel GenAI semconv only | SQLite/JSONL baseline |
|---|---|---|---|---|---|
| **Windows/laptop fit** | ◐ `pip install mlflow`, `mlflow server`; Windows deps handled (`waitress`, no `gunicorn`), but ~1 GB venv and a second process | ✕ Docker Desktop + WSL/Git Bash; 7 services, 16 GiB RAM reference | ✅ `pip install arize-phoenix`, `phoenix serve`; `uvloop` excluded on Windows, so Windows is a supported path | ✅ library-only, portable | ✅ stdlib `sqlite3`, no service |
| **Self-hosted vs cloud** | ✅ self-hosted; Databricks optional, not required | ✅ self-hosted; cloud optional, same codebase | ✅ self-hosted; Arize AX cloud optional | — it is a spec, not a service | ✅ local by construction |
| **Licence** | ✅ Apache-2.0 | ◐ MIT core, but `ee/` directories and retention/masking/audit are commercial | ◐ Elastic License 2.0 — source-available, **not OSI-approved**; internal use is permitted | ✅ Apache-2.0 | ✅ project code + public-domain SQLite |
| **Child-PII control** | ◐ traces capture inputs/outputs by default; masking is opt-in configuration; retention is manual | ◐ local data, but server-side masking and retention are EE; access control is basic in OSS | ✅ local, trace data never leaves; retention policy env var; air-gap switch disables telemetry; content still whatever you send | ✅ content capture is opt-in, default `NO_CONTENT`; no enforcement on its own | ✅ deny-by-default schema; redact at write; delete with SQL |
| **Feedback capture** | ✅ `mlflow.log_feedback` boolean/numeric/text, `HUMAN` source, UI | ✅ scores (BOOLEAN thumbs), UI, annotation queues | ✅ annotations via client/REST/UI | ✕ no feedback concept; custom attributes only | ◐ thumbs table is trivial; coach view must be built |
| **Dataset export** | ✅ datasets from traces, `merge_records`, DataFrame | ✅ versioned datasets, experiments, SDK runner | ✅ datasets from traces, experiments, evaluators | ✕ you define it | ◐ JSONL export is easy; no eval runner |
| **Python + FastAPI fit** | ✅ Python SDK, documented FastAPI pattern | ✅ Python SDK + OTel | ✅ Python SDK + OTel/OpenInference | ✅ `opentelemetry-instrumentation-fastapi` | ✅ plain Python |
| **SQLite / Postgres** | ✅ SQLite default; Postgres supported; SQLite is single-writer | ✕ Postgres + ClickHouse + Redis + S3; no SQLite tier | ✅ SQLite default; Postgres supported | — | ✅ SQLite now; Postgres later behind a repository |
| **Offline operation** | ✅ local server, no cloud dependency | ◐ images pulled once, then offline; EE adds licence telemetry | ✅ air-gapped mode makes no public-internet requests | ✅ | ✅ |
| **Maintenance burden** | ◐ one service + in-place schema migrations + backups | ✕ 7 containers, upgrades, ClickHouse/MinIO operations | ◐ one service, frequent releases, DB upgrades | ✅ as a spec; ✕ as a DIY store | ✅ two tables, code we own |
| **Migration path** | ✅ OTel-compatible; traces export via OTLP | ✅ OTel-native | ✅ OTel-native | ✅ is the interchange format | ✅ JSONL/OTLP designed at the seam |

**Reading the matrix:** the baseline and the semconv are the only options that satisfy every hard constraint with no new process. Phoenix is the best *buy* option if a UI is required now. Langfuse fails the laptop and licence-fit tests. MLflow passes on licence and capability but pays for capability the club will not use in v1.

## Recommendation

1. **Store locally in SQLite**, in a dedicated file (`data/assistance-traces.sqlite3`) rather than the existing `data/bioglow.sqlite3`, so trace writes cannot contend with auth, project memory, and retrieval on the same file. Use WAL and a single writer thread; SQLite allows one writer at a time and readers do not block writers in WAL mode ([SQLite WAL](https://sqlite.org/wal.html)).
2. **Borrow OTel GenAI names, do not depend on the SDK** in v1. Use `gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.response.finish_reasons` where they apply, and a `bioglow.*` namespace for harness fields. The conventions are still **Development** status and moved to a separate repository in 2026, so pin the mapping in one module with a fixture test rather than spreading attribute strings through the routes. ([GenAI semconv README](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/README.md); [moved notice](https://opentelemetry.io/docs/specs/semconv/gen-ai/))
3. **Keep an export seam.** Every row is serialisable to the OTel span shape and to JSONL. If the coach later wants Phoenix, add an exporter — no re-instrumentation of the five harnesses.
4. **Explicitly: MLflow is one option, not the default.** It becomes the right choice only if the club also wants MLflow's evaluation framework, experiment comparison, prompt registry, or model registry. In that case use `mlflow-tracing` for capture and a full MLflow server for the UI, and accept the second process and schema-migration maintenance.

### When to adopt a UI instead

- **Phoenix** if a visual trace browser, annotation UI, and dataset/experiment comparison are needed in v1. It runs as one Python process with SQLite by default (`PHOENIX_WORKING_DIR`, `~/.phoenix`), accepts OTLP on `:6006` (`/v1/traces`) and `:4317`, and can be made air-gapped with `PHOENIX_ALLOW_EXTERNAL_RESOURCES=false`. Cost: ELv2 and a fast-moving dependency tree. ([Terminal deployment](https://arize.com/docs/phoenix/self-hosting/deployment-options/terminal); [configuration](https://arize.com/docs/phoenix/self-hosting/configuration); [privacy](https://arize.com/docs/phoenix/self-hosting/security/privacy))
- **MLflow** if evaluation experiments and a model/prompt registry matter more than footprint.
- **Langfuse** only if the deployment moves to a LAN server with Postgres and multiple teams, where its operational weight is justified.

## Minimum viable integration

### Where the trace boundary sits

One trace envelope per assistance **request**, opened at the FastAPI route and closed after the response object is built. Put it at the route, not inside `generate_with_fallback`, because deterministic replies, refusals, and offline paths are exactly the runs worth evaluating and they never reach the generator.

```
POST /api/assistance/curriculum   -> trace(slide_helper)
POST /api/assistance/build        -> trace(build_helper)
POST /api/voice/ask               -> trace(ask)
POST /api/voice/... (voice turn)  -> trace(ask, modality=voice)
POST /api/game-lab/{describe,plan,intent} -> trace(game_lab)
project_recall intent             -> trace(project_recall)
```

Spans inside the envelope (all optional, all local):

| Span | Attributes |
|---|---|
| `assist.request` (root) | `bioglow.harness_id`, `bioglow.harness_version`, `bioglow.request_id`, `bioglow.app_version`, `bioglow.audience`, `bioglow.age_mode`, `bioglow.latency_ms`, `bioglow.status` |
| `assist.route` | `bioglow.intent`, `bioglow.intent_source` (`rule`/`model`/`default`), `bioglow.candidate_count` |
| `assist.retrieve` | `bioglow.hit_ids`, `bioglow.hit_scores`, `bioglow.context_tokens` |
| `assist.generate` | `gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.*`, `bioglow.fallback_used`, `bioglow.fallback_reason` |
| `assist.safety` | `bioglow.safety_category`, `bioglow.redactions`, `bioglow.refused` |

The existing reply objects already carry the fields needed: `AssistantReply.intent`, `.provider`, `.safety_category`, `.citations`, `.hint_level` ([`curriculum_assistant.py`](../../src/bioglow/curriculum_assistant.py)); the routes already compute `reply.intent`, `reply.provider`, `reply.safety_category`, and `citations` ([`routes_assistance.py`](../../src/bioglow/api/routes_assistance.py)); routing evidence is in `IntentDecision` ([`orchestrator.py`](../../src/bioglow/orchestrator.py)); Game Lab is deterministic today, so log candidate/build ids and the plan's `next_question` id rather than token counts ([`routes_game_lab.py`](../../src/bioglow/api/routes_game_lab.py)).

### Storage shape

Two tables are enough for v1; spans can start as a JSON column.

```text
assistance_trace(
  trace_id TEXT PRIMARY KEY,        -- UUIDv7, also returned as X-Request-Id
  request_id TEXT UNIQUE NOT NULL,  -- opaque, client-visible, never a name
  created_at_ms INTEGER NOT NULL,
  harness_id TEXT NOT NULL,         -- slide_helper | ask | build_helper | game_lab | project_recall
  harness_version TEXT NOT NULL,
  app_version TEXT NOT NULL,
  intent TEXT, intent_source TEXT,
  provider TEXT, model TEXT,
  fallback_used INTEGER, fallback_reason TEXT,
  safety_category TEXT, status TEXT,
  latency_ms INTEGER,
  input_redacted TEXT,              -- NULL unless content capture is opted in
  output_redacted TEXT,
  citation_ids TEXT,                -- JSON array
  retrieval_ids TEXT,               -- JSON array
  schema_version INTEGER NOT NULL
)

assistance_feedback(
  trace_id TEXT NOT NULL,
  value INTEGER NOT NULL CHECK (value IN (0,1)),   -- 0 = thumbs down, 1 = up
  source TEXT NOT NULL DEFAULT 'child',            -- child | coach
  created_at_ms INTEGER NOT NULL,
  PRIMARY KEY (trace_id, source)                   -- last write wins, idempotent
)
```

### Capture rules

**Log:** harness id + version, opaque request/trace id, UTC epoch ms, latency, intent and intent source, audience/age mode/hint level, provider and model id, fallback flag + reason, safety category, citation ids, retrieval hit ids/scores, response length and hash, thumbs value.

**Never log:** raw audio (already true: the browser owns speech and only text is sent — see [`routes_voice.py`](../../src/bioglow/api/routes_voice.py)), API keys, full system prompts (log a prompt-version id), child names/nicknames, member ids in clear, free-text child utterances unless redacted and explicitly enabled, images, or any provider request/response payload.

**Redaction is best-effort.** The project already redacts URLs, emails, phones, postcodes, name phrases, locations, and known nicknames before project-memory storage ([`docs/project-memory.md`](../project-memory.md)). Reuse that redactor for any opted-in trace text; treat the result as "lower risk", not "safe". The default is to store no input text at all and build replay datasets from the deterministic golden set plus coach-approved, redacted traces.

**Never block.** `enqueue()` uses `put_nowait` into a bounded queue; a daemon writer thread batches commits with `PRAGMA journal_mode=WAL` and a `busy_timeout`; overflow increments a dropped counter and is surfaced in the coach view. No sink call may raise into the route. No capture path may call a model. Keep the whole thing behind one config flag, default off, checked at sink construction so "off" means no connection is opened.

**Retention.** Reuse `BIOGLOW_CHAT_RETENTION_DAYS` (currently defined but unused, [`config.py`](../../src/bioglow/config.py)) as the retention window. Run a delete on startup and once a day, log the deleted row count, and include the trace DB in the ops backup only if the coach wants history; traces are otherwise disposable. ([`docs/spec/0009-operations-spec.md`](../spec/0009-operations-spec.md) already specifies a rotating app log and SQLite backup.)

**Feedback endpoint.** `POST /api/assistance/feedback` with `{request_id, value}`; authenticate as the child session, resolve `request_id -> trace_id`, upsert one row per source, rate-limit with the existing `check_rate`. The response body of every assistance route returns `X-Request-Id` so the UI can attach the thumb without a second lookup. Feedback must be a tiny local write, never a synchronous trace export.

### Dataset export and replay

Emit versioned JSONL with a manifest: `dataset_version`, `schema_version`, `created_at`, `harness_id`, `harness_version`, `app_version`, `model`, `prompt_version`, `filters`, and a SHA-256 of the records. Each record carries the redacted input, the deterministic answer, the generated answer, the safety category, citations, and feedback. Replay runs the **deterministic** path offline against the recorded harness/version; T-017 remains the safety and release gate and consumes the dataset rather than being replaced by it.

## Failure modes

| Failure | Effect | Mitigation |
|---|---|---|
| Writer thread dies or queue fills | Silent loss of traces and thumbs | Bounded queue + dropped counter + startup self-check; surface "capture healthy" in coach view |
| SQLite contention with auth/retrieval/project writes | `SQLITE_BUSY`, latency on the child path | Separate trace DB, WAL, single writer, `busy_timeout`; never write synchronously in the request |
| Redaction misses a name in free text | Child PII persisted or exported | Default to no text; coach-approved content only; export review step; delete by trace id |
| Retention job fails or clock is wrong | Data outlives 30 days | Daily + startup sweep, UTC timestamps, log deletion counts, alert when the sweep did not run |
| Trace id collision or header not propagated | Thumbs attach to the wrong answer | UUIDv7 per request, unique `request_id`, reject unknown ids, one vote per (trace, source) |
| Feedback spam / replayed requests | Skewed thumbs | Idempotent upsert + existing rate limit; store timestamp and source |
| "Off" is not actually off | Capture in production when the coach disabled it | Guard at sink construction; test that the DB file is untouched when disabled |
| Semconv drift | Field names break dashboards/exports | Pin the mapping in one adapter module with a golden fixture; semconv is still Development |
| Overheads from a full OTel SDK | Memory/CPU on a low-spec laptop | v1 uses stdlib `sqlite3` + one thread; add the SDK only when exporting to Phoenix/MLflow |
| Deterministic replay diverges from production | Dataset looks better than reality | Record app/harness/model/prompt versions; replay the deterministic path only; label provider-generated runs |
| Trace DB corrupts or is deleted | Lost evaluation history, app unaffected | Traces are non-critical by design; use the SQLite backup API if history matters; never fail startup on a bad trace DB |

## What would change this recommendation

- **A visual UI is required in v1**, not "later". → **Phoenix**, not MLflow: one Python process, SQLite default, OTLP ingest, annotation and dataset UI. Accept ELv2 and a heavier dependency tree.
- **Evaluation experiments, model/prompt registry, and judge-based scoring become core.** → **MLflow**, whose `log_feedback`, datasets-from-traces, and evaluation framework are the strongest fit; use `mlflow-tracing` in the app and a full server for the UI.
- **Deployment moves to a LAN server with Postgres, multiple coaches, and several teams.** → **Langfuse** becomes defensible; its ClickHouse/Redis/S3 stack is built for that scale.
- **Legal/regulatory audit needs enforced retention, masking, and read-access logs.** → Langfuse EE or a managed platform; the baseline's home-grown controls stop being sufficient.
- **OTel GenAI semconv reaches Stable and the club standardises on an OTel collector.** → Keep the same trace contract but make the exporter the primary sink; storage becomes the backend's job.
- **Trace volume grows past a few thousand requests per month, or the coach wants live dashboards.** → Revisit Phoenix/Postgres before writing a custom UI.

## Sources

1. OpenTelemetry GenAI semantic conventions, repository README (status, scope, moved repo) — <https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/README.md>
2. OTel GenAI spans and content-capture rules (`NO_CONTENT` default) — <https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-spans.md>
3. OTel semconv GenAI page, "moved" notice — <https://opentelemetry.io/docs/specs/semconv/gen-ai/>
4. MLflow Tracing overview (OTel-compatible, async logging, FastAPI) — <https://mlflow.org/docs/latest/genai/tracing/>
5. MLflow backend stores (SQLite default, Postgres/MySQL/MSSQL, migrations) — <https://github.com/mlflow/mlflow/blob/master/docs/docs/self-hosting/architecture/backend-store.mdx>
6. MLflow feedback API and schema — <https://github.com/mlflow/mlflow/blob/master/docs/docs/genai/tracing/collect-user-feedback/index.mdx>
7. MLflow evaluation datasets (SQL backend required; datasets from traces) — <https://github.com/mlflow/mlflow/blob/master/docs/docs/genai/datasets/index.mdx>
8. MLflow production tracing (async defaults, sampling, FastAPI feedback example) — <https://github.com/mlflow/mlflow/blob/master/docs/docs/genai/tracing/prod-tracing.mdx>
9. MLflow production tracing SDK (`mlflow-tracing`, package size, limits) — <https://github.com/mlflow/mlflow/blob/master/docs/docs/genai/tracing/lightweight-sdk.mdx>
10. MLflow licence, Apache-2.0 — <https://github.com/mlflow/mlflow/blob/master/LICENSE.txt>
11. Langfuse self-hosting overview (architecture, optional internet) — <https://langfuse.com/self-hosting>
12. Langfuse Docker Compose sizing and Windows requirements — <https://langfuse.com/self-hosting/deployment/docker-compose>
13. Langfuse licence, MIT core + `ee/` — <https://github.com/langfuse/langfuse/blob/main/LICENSE>
14. Langfuse licence keys (retention, masking, audit are EE) — <https://langfuse.com/self-hosting/license-key>
15. Langfuse user feedback as scores — <https://langfuse.com/docs/observability/features/user-feedback>
16. Langfuse experiments and datasets — <https://langfuse.com/docs/evaluation/experiments/experiments-via-sdk>
17. Phoenix Docker deployment (SQLite volume, Postgres) — <https://arize.com/docs/phoenix/self-hosting/deployment-options/docker>
18. Phoenix terminal deployment (`pip install`, `phoenix serve`) — <https://arize.com/docs/phoenix/self-hosting/deployment-options/terminal>
19. Phoenix configuration (`PHOENIX_WORKING_DIR`, SQLite default, retention, air-gap) — <https://arize.com/docs/phoenix/self-hosting/configuration>
20. Phoenix privacy and telemetry — <https://arize.com/docs/phoenix/self-hosting/security/privacy>
21. Phoenix annotations and feedback — <https://arize.com/docs/phoenix/tracing/how-to-tracing/feedback-and-annotations/>
22. Phoenix licence, Elastic License 2.0 — <https://github.com/Arize-ai/phoenix/blob/main/LICENSE>
23. SQLite WAL (single writer, reader/writer concurrency, checkpointing) — <https://sqlite.org/wal.html>

Local references: [`src/bioglow/config.py`](../../src/bioglow/config.py), [`src/bioglow/orchestrator.py`](../../src/bioglow/orchestrator.py), [`src/bioglow/assistant_generator.py`](../../src/bioglow/assistant_generator.py), [`src/bioglow/api/routes_assistance.py`](../../src/bioglow/api/routes_assistance.py), [`src/bioglow/api/routes_voice.py`](../../src/bioglow/api/routes_voice.py), [`src/bioglow/api/routes_game_lab.py`](../../src/bioglow/api/routes_game_lab.py), [`docs/spec/0008-evaluation-spec.md`](../spec/0008-evaluation-spec.md), [`docs/spec/0009-operations-spec.md`](../spec/0009-operations-spec.md), [`docs/project-memory.md`](../project-memory.md).
