# ADR-0019: Assistance run trace and redaction contract

- **Status:** Accepted
- **Date:** 2026-12-11
- **Map:** #195 — Assistance evaluation, feedback, and trace map
- **Builds on:** ADR-0018 — Assistance harness identity and versioning

## Context

The companion has nine assistance entry points and no record of what happened during a run. Provider metadata stops at `provider`; latency, attempts, fallback reasons, citations, and deterministic evidence are discarded. Feedback cannot be attached to a specific answer, and there is no way to compare a deterministic reply with a model-assisted one.

A trace must support three jobs without becoming a chat log or a child-data store:

1. **Evaluate** one run: harness, version, status, evidence, model path, latency, and thumbs.
2. **Compare** runs across prompts, models, content, and modes.
3. **Replay** selected runs offline without guessing which code or content produced them.

It must also remain safe on a shared club laptop. The default must store no child text, and any opted-in text must pass through the local redactor.

## Decision

### One run, one row

A trace is one row per assistance run, not one row per model attempt or per event. Nested evidence and model attempts are JSON columns. A separate `run_content` table holds opted-in text, and a separate `assistance_feedback` table holds thumbs. There is no event-sourced table in v1.

A run starts at the route boundary and closes after the response object is built. Transport-level errors that produce no assistance output are not traced; an internal failure after a route is entered is traced with `status=error` and an `error_class`.

### Run identity

- `run_id` is a UUIDv7 generated at the route and used as the primary key.
- The same value is returned as `X-Request-Id` and as `request_id` in the response body.
- `conversation_id` is an opaque client-generated value per assistant panel. If absent, the server generates one and returns it. It is not a name, email, or provider identifier.
- `team_key`, `member_key`, and `session_key` are HMAC-SHA256 of the existing opaque IDs with a per-install salt. Raw IDs and nicknames are never stored.
- `member_key` is null for a visitor.

### Storage shape

```sql
CREATE TABLE assistance_runs (
  run_id TEXT PRIMARY KEY,
  created_at_ms INTEGER NOT NULL,
  harness_id TEXT NOT NULL,
  harness_phase TEXT NOT NULL,
  harness_version TEXT NOT NULL,
  registry_schema_version INTEGER NOT NULL,
  trace_schema_version INTEGER NOT NULL,
  code_revision TEXT NOT NULL,
  content_version TEXT NOT NULL,
  app_version TEXT NOT NULL,
  route TEXT NOT NULL,
  http_method TEXT NOT NULL,
  status TEXT NOT NULL,
  generation_mode TEXT NOT NULL,
  content_mode TEXT NOT NULL,
  intent TEXT,
  intent_source TEXT,
  audience TEXT,
  age_mode TEXT,
  hint_level INTEGER,
  modality TEXT,
  conversation_id TEXT NOT NULL,
  team_key TEXT NOT NULL,
  member_key TEXT,
  session_key TEXT NOT NULL,
  provider TEXT,
  model TEXT,
  fallback_used INTEGER,
  fallback_reason TEXT,
  safety_category TEXT,
  error_class TEXT,
  latency_ms INTEGER NOT NULL,
  deterministic_ms INTEGER,
  model_ms INTEGER,
  input_length INTEGER NOT NULL,
  output_length INTEGER NOT NULL,
  input_hash TEXT NOT NULL,
  output_hash TEXT NOT NULL,
  confidence REAL,
  candidate_count INTEGER,
  plan_id TEXT,
  plan_version INTEGER,
  review_state TEXT,
  manifest_json TEXT NOT NULL,
  attempts_json TEXT NOT NULL,
  citations_json TEXT NOT NULL,
  evidence_json TEXT NOT NULL,
  policy_overrides_json TEXT NOT NULL
);

CREATE TABLE run_content (
  run_id TEXT PRIMARY KEY
    REFERENCES assistance_runs(run_id) ON DELETE CASCADE,
  created_at_ms INTEGER NOT NULL,
  input_redacted TEXT,
  output_redacted TEXT,
  redactions_json TEXT NOT NULL
);

CREATE TABLE assistance_feedback (
  run_id TEXT NOT NULL
    REFERENCES assistance_runs(run_id) ON DELETE CASCADE,
  source TEXT NOT NULL,
  value INTEGER NOT NULL,
  created_at_ms INTEGER NOT NULL,
  PRIMARY KEY (run_id, source)
);
```

Indexes: `created_at_ms`, `(harness_id, harness_phase)`, `status`, `conversation_id`, `member_key`, and `(plan_id, plan_version)`.

`fallback_used` is nullable: null for deterministic-only harnesses, 0 or 1 for model-assisted and mixed harnesses.

### Field semantics

- `status`: `answered`, `candidates`, `refused`, or `error`. Game Lab describe uses `candidates`; intent and plan use `answered`.
- `generation_mode`: `offline`, `deterministic`, or `auto`. Precedence is `offline > deterministic > auto`.
- `content_mode`: `none` or `redacted`. There is no raw mode.
- `intent_source`: `rule`, `model`, or `default` where a router decides; otherwise null.
- `modality`: `text` or `voice` for Ask; null elsewhere. Ask defaults to `text`.
- `audience`: the request value for slide and build; `child` for Ask and Game Lab.
- `fallback_used`: true when a model-assisted or mixed harness returned the deterministic guide because generation was unavailable, failed, or was skipped by config or offline mode; false for a safety refusal and for successful model output; null for deterministic-only harnesses.
- `fallback_reason`: `offline`, `refusal`, `no_provider_key`, `provider_error`, `timeout`, `validation_failed`, `budget_exhausted`, or `not_model_backed`.
- `error_class`: `timeout`, `provider_http`, `provider_parse`, `validation`, `internal`, or `unknown`. No exception messages or stack traces.
- `safety_category`: the existing safety category, such as `unsafe`, `pii`, `link`, `injection`, or `off_topic`.

### Evidence

`evidence_json` uses harness-specific keys and stores no text, labels, claim content, project text, or brief text:

- **Slide/build:** `session_number`, `slide_number`, `build_id`, `page_number`, `role`, `hint_level`
- **Ask:** `session_number`, `confidence`, `candidate_count`, `nearest_unit_ids`, `claim_citation_ids`
- **Project recall:** `project_id`, `project_updated_at`, `chunk_ids`, `score`
- **Game Lab:** `candidate_build_ids`, `component_ids`, `next_question_id`, `strategy`, `include_household`

`citations_json` is the canonical citation list for the response. Evidence does not duplicate it; Ask keeps `claim_citation_ids` because claim-level citations are the evaluable signal. `nearest_unit_ids` comes from the nearest-unit citation IDs.

`attempts_json` is an array with one object per model attempt: `provider`, `model`, `outcome` (`success`, `error`, `timeout`, `validation_failed`), `error_class`, `duration_ms`, `http_status`, `finish_reason`, `input_tokens`, `output_tokens`, and `cost_usd`. Provider request and response payloads are never stored. Deterministic harnesses store an empty array.

`policy_overrides_json` is a whitelist of active provider and model overrides: `provider`, `model`, `groq_model`, `openrouter_model`, `gemini_model`, and `openai_model`. API keys never enter the record.

`manifest_json` is the full ADR-0018 manifest snapshot. `code_revision` is the git HEAD resolved at startup, or `unknown`. `content_version` is the SHA-256 of the startup static content manifest — answer bundle, session outline, build corpus, and ontology schema versions — or `unknown`. `app_version` is the service version.

### Content capture and redaction

Default content mode is `none`: no `run_content` row, only lengths and HMAC hashes. When the coach opts in to `redacted`, the run stores the final input and final child-facing output after redaction. Raw text is never a supported mode.

- Reuse `redact_text` for URL, email, phone, postcode, name, and location patterns.
- Add the team’s known nicknames from the kid store.
- Store per-category counts in `redactions_json`.
- Never store text for safety refusals, especially `pii`, `link`, and `unsafe`.
- Treat redaction as risk reduction, not a safety guarantee.

Text hashing uses Unicode NFC, trimmed and whitespace-collapsed text with case preserved. `input_length` and `output_length` are raw character counts before normalization. The hash covers the final child-facing output, not pre-validation model text. For starter endpoints with no user message, the input hash covers the canonical request locators and options.

The HMAC salt is 32 random bytes generated once at `data/trace-salt.bin` when the trace store is created. It is used for team, member, session, input, and output HMACs. It is never exported. If it is lost, old keys become unlinkable but runs remain; traces are disposable by design.

### Response contract

Every successful assistance response, including starters, deterministic answers, and refusals, carries:

- body: `harness: { id, phase, version }`, `request_id`, `conversation_id`
- headers: `X-Bioglow-Harness` and `X-Request-Id`

Transport errors carry none of these.

### Versioning and retention

`trace_schema_version` starts at 1. Additive fields are allowed within a version and readers ignore unknown fields; removals or semantic changes bump the integer. Timestamps are UTC epoch milliseconds; ISO strings appear only in exports.

Retention uses the existing `BIOGLOW_CHAT_RETENTION_DAYS` window and `created_at_ms`. Content, feedback, and run rows delete together by cascade. The on/off and content-capture controls belong to #201; the deletion UI belongs to #205; export and replay belong to #204.

The feedback table’s storage shape is fixed here. What `source` and `value` mean, where the control sits, and how thumbs become an accuracy signal belong to #202 and #203.

## Consequences

- Default traces contain no child text, so tuning and replay often need coach-approved `redacted` samples or the deterministic golden set.
- Redaction reduces risk but cannot guarantee that a name is absent from free text.
- Losing the salt makes old HMAC keys unlinkable; the run rows remain but cannot be joined to a member.
- Debugging is intentionally harder: there are error classes and durations, not payloads or stack traces.
- Content can be purged independently without touching run history, and feedback disappears with its run.
- The schema is small enough for a laptop and can be exported to JSONL without a second service.

## Considered options

- **Text in the run row.** Rejected: default-none writes would still leave a wide, sensitive table and purging would touch run history.
- **No text ever.** Rejected: coach-approved samples are needed to tune model-assisted replies.
- **A raw text mode.** Rejected: it violates the child-PII constraint.
- **Separate `trace_id` and `request_id`.** Rejected: two identifiers for one run add lookup failure modes with no benefit.
- **Raw opaque IDs locally.** Rejected: exports and database copies would carry linkable member identifiers.
- **An event or span table.** Rejected for v1: one row plus JSON covers the evaluation questions without a query engine.
- **Free-form error strings.** Rejected: they leak internals and cannot be aggregated.
