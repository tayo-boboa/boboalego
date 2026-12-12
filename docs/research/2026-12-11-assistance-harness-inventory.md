# Assistance harness inventory

- **Date:** 2026-12-11
- **Ticket:** #196 — Inventory assistance harnesses and capture points
- **Map:** #195 — Assistance evaluation, feedback, and trace map
- **Scope:** every HTTP surface that can emit an assistance response, its capture point, the metadata available there, and the gaps the trace/feedback design must close.
- **Method:** read-only code inspection of the routes, orchestrator, generator, answer builder, project store, config, and web call sites. No runtime changes.

## 1. Executive summary

There are **nine HTTP entry points** across five user-facing surfaces. They are not all model-backed:

- **Model-backed, with a deterministic fallback:** `POST /api/assistance/curriculum` and `POST /api/assistance/build`. A model is called only when the request is not a refusal, offline mode is off, and a provider key is configured.
- **Deterministic only:** the two starter endpoints, Ask, Game Lab describe, Game Lab plan, and Game Lab intent. Project recall is a deterministic outcome inside Ask.
- **API-only:** `POST /api/game-lab/describe` and `POST /api/game-lab/intent` are not imported by the current web UI. `plan` is the only Game Lab endpoint the UI calls.
- **No run metadata today:** no request id, trace id, start/end time, provider attempt list, fallback reason, token count, or structured telemetry. The only model-related field exposed to the UI is `provider` on the two chat endpoints, and it does not include the model name.
- **No feedback today:** no thumbs, rating, or feedback API/UI exists.
- **No chat persistence:** auth lives in `data/bioglow.sqlite3`, project memory in `data/projects.sqlite3`, and notebook/game drafts in browser `localStorage`. A trace would be the only server-side record of an assistance run.

The capture boundary should therefore be the **route handler**, not a global middleware: the route is where deterministic replies, refusals, project recall, and Game Lab plans all become visible with their surface metadata.

## 2. Surface map

| # | Surface | Route | Handler | Model? | UI call site | Feedback target |
|---|---|---|---|---|---|---|
| 1 | Slide starter | `GET /api/sessions/{number}/slides/{slide}/assistance` | `slide_assistance` in `routes_assistance.py` | No | `CurriculumAssistant` on mount | Starter assistant bubble |
| 2 | Slide chat | `POST /api/assistance/curriculum` | `ask_curriculum` in `routes_assistance.py` | Deterministic first, optional model rewrite | `CurriculumAssistant.send` | Each assistant reply |
| 3 | Build starter | `GET /api/builds/{build_id}/pages/{page}/assistance` | `build_assistance` in `routes_assistance.py` | No | `BuildAssistant` on mount | Starter assistant bubble |
| 4 | Build chat | `POST /api/assistance/build` | `ask_build` in `routes_assistance.py` | Deterministic first, optional model rewrite | `BuildAssistant.send` | Each assistant reply |
| 5 | Ask | `POST /api/voice/ask` | `ask` in `routes_voice.py` | No (rule-first router; optional classifier exists but is not wired) | `Ask.send` | Answer card |
| 6 | Project recall | inside `POST /api/voice/ask` | `ProjectStore.recall` + `project_summary` | No | `Ask` | Same answer card, `intent=project_recall` |
| 7 | Game Lab describe | `POST /api/game-lab/describe` | `describe` in `routes_game_lab.py` | No | API-only | Candidate list if surfaced |
| 8 | Game Lab plan | `POST /api/game-lab/plan` | `plan` in `routes_game_lab.py` | No | `GameLab` | Plan reply / plan card |
| 9 | Game Lab intent | `POST /api/game-lab/intent` | `intent` in `routes_game_lab.py` | No | API-only | Parsed intent if surfaced |

## 3. Shared request context

### Identity

`require_kid` in `src/bioglow/api/deps.py` admits member and visitor sessions and rejects pending sessions. `Principal` in `src/bioglow/api/auth.py` carries:

- `session_id` — opaque kid-session id
- `team` — `team.id`, `team.name`
- `account_kind` — `pending`, `member`, or `visitor`
- `mode` — `sprout` or `builder`
- `age_band` — `5-7` or `8-12` (nullable for visitors)
- `member` — `member.id`, `nickname`, `avatar`, `age_band`, `mode`, `interests`, `active`

The nickname is a child name. A trace must use opaque ids and must not store the nickname.

### Rate limit

`check_rate` in `src/bioglow/api/rate_limit.py` is called by the two chat POSTs and by Ask. It allows **30 requests per 60 seconds per kid session**. It is not called by the two starter GETs or by Game Lab describe/plan/intent.

### Offline

`Settings.offline` (`BIOGLOW_OFFLINE`) is checked by `ask_curriculum` and `ask_build`. When true, they use the deterministic `AssistantReply` and skip the generator. Ask and Game Lab are deterministic already, so offline does not change their code path.

### Safety and refusal

- The two chat endpoints call `screen_message` inside their deterministic answer builders. A refusal skips model generation.
- Ask calls `screen_message` before routing and returns a refusal response with `safety` set.
- `AssistantReply.safety_category` carries the category.
- `_safe` in `routes_voice.py` runs `redact_reply` and `validate_reply` on every Ask answer.

### Model provider chain

`build_curriculum_generator` in `src/bioglow/assistant_generator.py` selects providers from environment:

- `BIOGLOW_ASSISTANT_PROVIDER=auto` builds the chain **Groq → OpenRouter → OpenAI → Gemini**, including only providers with keys.
- Explicit `groq`, `openrouter`, `openai`, or `gemini` selects one.
- `off`, `none`, `deterministic`, or `guide` disables generation.
- `BIOGLOW_ASSISTANT_MODEL` overrides the model across providers; `BIOGLOW_<PROVIDER>_MODEL` overrides one provider.
- Defaults: `qwen/qwen3.8-27b` (Groq), `openrouter/free` (OpenRouter), `gpt-4o-mini` (OpenAI), `gemini-flash-lite-latest` (Gemini).

The code includes **OpenAI** in the automatic chain. The stated product preference in the map is **Groq → OpenRouter free → Gemini → grounded guide**. This is a real discrepancy to settle; it affects which model a trace records.

`build_intent_model` in `src/bioglow/orchestrator.py` already builds a free-first classifier chain (Groq → OpenRouter → Gemini), but `routes_voice._route` calls `route_request` without a model, so Ask currently uses rules only.

### Timeouts

- Per provider call: 4 s (`TIMEOUT_SECONDS`).
- Per generator run: 6 s (`TOTAL_BUDGET_SECONDS`).
- Whole fallback chain: 6 s (`PROVIDER_CHAIN_BUDGET_SECONDS`).
- Frontend: `askCurriculum` uses 10 s; every other assistance call uses the `request()` default of 15 s.

There is no server-side timing or span emission. `generate_with_fallback` catches exceptions and returns the deterministic fallback without exposing which provider failed or why.

### Logging and persistence

- The only application logger in this path is `logging.getLogger(__name__)` in `assistant_generator.py`, used for warnings about drift, missed next steps, and provider failures.
- Uvicorn access logs are the only per-request record.
- No traces, metrics, or request ids.
- `monthly_cap_usd` and `chat_retention_days` exist in `Settings` but are not read by the assistance path. `chat_retention_days` is a natural default for trace retention; `monthly_cap_usd` is not enforced by the generator.

## 4. Per-surface detail

### 4.1 Slide starter — `GET /api/sessions/{number}/slides/{slide}/assistance`

- **Handler:** `slide_assistance`.
- **Auth:** `require_kid`.
- **Inputs:** path `number`, `slide`; query `audience` (`student` or `facilitator`), `age_mode` (`sprout` or `builder`).
- **Work:** `build_slide_brief` builds the grounded `SlideBrief`; `public_brief` returns the child-facing part; `suggested_prompts` and `starter_message` produce the starter.
- **Response:** `{ brief, suggestions, starter }`.
- **Model:** none.
- **Capture point:** around the handler. This is a full assistance response, not a preload.
- **Missing:** request id, latency, trace identity. The UI renders `starter` as an assistant message, so it is a valid thumbs target.

### 4.2 Slide chat — `POST /api/assistance/curriculum`

- **Handler:** `ask_curriculum`.
- **Auth:** `require_kid`; rate-limited.
- **Inputs:** `session` (1–10), `slide` (1–60), `message` (1–600), `audience`, `age_mode`, `hint_level` (0–3), `history` (up to 8 turns, each 1–1200 chars).
- **Work:**
  1. `build_slide_brief` (404 if unavailable).
  2. `answer_curriculum_question` builds the deterministic `AssistantReply`.
  3. If offline or the reply is a refusal, return it.
  4. Otherwise `generate_with_fallback(build_curriculum_generator(settings), ...)` may rewrite the reply; grounding validation rejects drift and returns the fallback.
- **Response:** `{ reply, suggestions, hint_level, intent, role, role_label, audience, provider, citations, safety }`. `citations` is only populated for `audience=facilitator`.
- **Model metadata:** `provider` only. `model`, attempted providers, fallback reason, and token usage are discarded.
- **Capture point:** the route can time the deterministic phase separately from the generator phase. Wrap the whole handler and record both.
- **Missing:** request id, model, attempts, fallback reason, latency, retrieval ids beyond citations.

### 4.3 Build starter — `GET /api/builds/{build_id}/pages/{page}/assistance`

- **Handler:** `build_assistance`.
- **Auth:** `require_kid`.
- **Inputs:** path `build_id`, `page`; query `audience`, `age_mode`.
- **Work:** `build_page_brief`, `public_build_brief`, `build_suggested_prompts`, `build_starter_message`.
- **Response:** `{ brief, suggestions, starter }`.
- **Model:** none.
- **Capture point:** same as the slide starter. The starter is a thumbs target.

### 4.4 Build chat — `POST /api/assistance/build`

- **Handler:** `ask_build`.
- **Auth:** `require_kid`; rate-limited.
- **Inputs:** `build_id` (1–160), `page` (1–200), `message` (1–600), `audience`, `age_mode`, `hint_level` (0–3), `history` (up to 8 turns).
- **Work:** `answer_build_question` produces the deterministic reply; offline or refusal returns it; otherwise `generate_with_fallback` may rewrite it.
- **Response:** `{ reply, suggestions, hint_level, intent, role, role_label, audience, provider, citations, safety }`.
- **Model metadata:** `provider` only, same loss as the slide chat.
- **Capture point:** the route, with separate deterministic/model timing.

### 4.5 Ask — `POST /api/voice/ask`

- **Handler:** `ask`.
- **Auth:** `require_kid`; rate-limited.
- **Inputs:** `message` (1–600), `age_mode` (optional), `session_number` (optional 1–10).
- **Work:**
  1. `screen_message` (safety refusal can end the run).
  2. `_route` → `route_request` with the member, team id, and session. This builds a child-scoped `ContextBundle`, but the route only uses it to resolve `age_mode` and `session_number`. No model is passed, so intent classification is rule-only.
  3. If intent is `project_recall` and a member is present, `ProjectStore.recall` runs; a match returns `project_summary`.
  4. Otherwise `answer_question` runs against the encoded `AnswerBundle` (no live index). It returns `AnswerResult` with `status`, `confidence`, claims, candidates, nearest units, and `internal_record`.
  5. The route formats the child-facing text through `_best_answer`, `_preview`, and `_cap`, then `_response` applies `redact_reply` and `validate_reply`.
- **Response:** `{ reply, full_reply, status, suggestions, safety, intent }`.
- **Model:** none in the current wiring.
- **Capture point:** the route, but there are five early returns: safety refusal, project recall, answered, candidates, refused. A wrapper must record the final outcome on every path.
- **Missing:** request id, citations/provider (the route discards `AnswerResult` evidence), retrieval ids/scores, confidence, `internal_record`, latency.

### 4.6 Project recall — inside Ask

- **Work:** `ProjectStore.recall` token-overlaps the query against approved `project_chunks`, adds a summary bonus, and falls back to recent projects when `_RECALL_PATTERN` matches. `project_summary` renders a child-safe summary.
- **Response:** the normal Ask response, with `intent=project_recall`.
- **Model:** none.
- **Capture point:** the Ask route. A trace should distinguish this outcome and record the matched project id and score, not the child-facing text alone.
- **Privacy:** the project store already redacts known child names. A trace must not re-introduce title/description text unless it is redacted.

### 4.7 Game Lab describe — `POST /api/game-lab/describe`

- **Handler:** `describe`.
- **Auth:** `require_kid`.
- **Inputs:** `text` (1–500).
- **Work:** `rank_grounded_games` returns up to five grounded build candidates.
- **Response:** `{ text, candidates[] }` with build id, title, pages, matched capabilities/families, step count, and parts.
- **Model:** none.
- **UI:** not imported by the current web app (`describeGameIdea` exists in `web/src/api.ts` but is unused). Decide whether to trace it as an intermediate harness or only when a UI surfaces it.

### 4.8 Game Lab plan — `POST /api/game-lab/plan`

- **Handler:** `plan`.
- **Auth:** `require_kid`.
- **Inputs:** `text` (1–500), `answers`, `strategy` (`core`, `split`, `simple`, `bigger`), `selected_builds`, `include_household`, `approved`.
- **Work:** `build_game_plan` composes a deterministic `BuildPlan`; `plan_reply` renders the short reply.
- **Response:** `{ plan, reply, next_question }`. The plan carries `plan_id`, `plan_version`, `citations`, `review_state`, `can_approve`, `approved`, `safety`, `caveats`, `reasoning`, and component evidence.
- **Model:** none.
- **Capture point:** the route. This is a rich, versioned object, so a trace can key feedback to `plan_id` + `plan_version` rather than a free-text response id.
- **UI:** `GameLab.tsx` calls `planGame` and renders `reply` plus the plan card.

### 4.9 Game Lab intent — `POST /api/game-lab/intent`

- **Handler:** `intent`.
- **Auth:** `require_kid`.
- **Inputs:** `text` (1–500).
- **Work:** `parse_game_request` returns the parsed `GameIntent`.
- **Response:** the parsed intent object.
- **Model:** none.
- **UI:** API-only; no current web call. Treat as intermediate/API-only for trace scope.

## 5. Metadata available at the route boundary

| Category | Available now | Missing |
|---|---|---|
| Identity | `session_id`, `team.id`, `account_kind`, `member.id`, `mode`, `age_band`, `audience` | Hashed/pseudonymous ids for export; no display name needed |
| Surface context | session, slide, build id, page, game text/strategy/answers, history | Query hash, history count/length |
| Model | `provider` on classroom/build chat | `model`, attempt order, per-attempt errors, fallback reason, token usage, cost |
| Evidence | citations on facilitator chat and Game Lab plan; `intent`, `status`, `hint_level`, `safety` | Retrieval ids/scores, confidence on Ask, `internal_record`, claim types |
| Timing | None | Start/end, deterministic vs model time, queue/write time |
| Feedback | None | Thumb value, source, timestamp, change history |

## 6. Gaps the design must close

1. **Request identity.** No server-issued request/trace id exists. Every response needs one so the UI can attach feedback and the store can link runs.
2. **Model provenance.** `GeneratedReply` knows `provider` and `model`; `AssistantReply` keeps only `provider`; `generate_with_fallback` discards attempts and errors. A trace needs the full attempt list and fallback reason.
3. **Timing.** No spans or durations. The route can time the deterministic and generator phases; the database needs a total duration.
4. **Trace store.** No assistance store exists. Auth and project memory have separate SQLite files; traces should not bloat either.
5. **Feedback API and UI.** No thumbs endpoint or control. Ask replaces the previous answer, so a vote must be bound to an answer id before the next question.
6. **Starter tracing.** The two GET starters are assistant messages but have no request id. If they are thumbs targets, they need the same envelope as chat.
7. **Ask evidence.** The route discards `AnswerResult.internal_record`, which holds claims, candidates, nearest units, confidence, and citation evidence. Decide whether the trace stores a redacted evidence summary.
8. **Game Lab identity.** The plan is versioned (`plan_id`, `plan_version`), while the reply is text. Feedback should target the plan version, not just the reply string.
9. **Intermediate endpoints.** `game-lab/describe` and `game-lab/intent` are API-only. Trace them or drop them from the feedback scope, but do not pretend the UI covers them.
10. **PII.** Messages, history, member nicknames, project titles/descriptions, and project transcript chunks can contain names. The trace must redact at write and must not store raw child text by default.
11. **Offline capture.** Chat endpoints already skip generation offline; tracing should still work offline and must never make an offline reply depend on a network service.
12. **Failure isolation.** Capture must never change the reply. A write failure, queue overflow, or disk-full condition must be logged and dropped.
13. **Retention.** `chat_retention_days` defaults to 30 and is currently unused. Use it as the default trace retention, with an explicit deletion path.
14. **Provider chain drift.** The code chain includes OpenAI; the product preference is Groq → OpenRouter free → Gemini. Settle this before the harness registry records provider order.

## 7. Proposed harness registry

Use one stable `harness_id` per surface, with a `phase` field for starter versus chat:

| `harness_id` | `phase` | Route |
|---|---|---|
| `slide-helper` | `starter` | `GET /api/sessions/{n}/slides/{s}/assistance` |
| `slide-helper` | `chat` | `POST /api/assistance/curriculum` |
| `build-helper` | `starter` | `GET /api/builds/{id}/pages/{p}/assistance` |
| `build-helper` | `chat` | `POST /api/assistance/build` |
| `ask` | `answer` | `POST /api/voice/ask` |
| `project-recall` | `answer` | inside `POST /api/voice/ask` |
| `game-lab` | `describe` | `POST /api/game-lab/describe` |
| `game-lab` | `plan` | `POST /api/game-lab/plan` |
| `game-lab` | `intent` | `POST /api/game-lab/intent` |

Recommended envelope fields for ticket #199:

- `request_id`, `trace_id`, `harness_id`, `harness_version`, `phase`
- `started_at`, `duration_ms`, `deterministic_ms`, `model_ms`
- `route`, `method`, `surface`
- `team_id_hash`, `member_id_hash`, `account_kind`, `age_band`, `mode`, `audience`
- `session`, `slide`, `build_id`, `page`, `intent`
- `provider`, `model`, `attempts`, `fallback_used`, `fallback_reason`
- `status`, `safety_category`, `citations`, `confidence`, `review_state`, `plan_id`, `plan_version`
- `input_length`, `input_hash`, `output_length`, `output_hash`, `output_text` (redacted or opt-in only)
- `feedback_value`, `feedback_source`, `feedback_at`
- `trace_schema_version`

## 8. Frontend touchpoints for thumbs

- `CurriculumAssistant.tsx` renders each assistant reply as `.assistant-message--assistant`; the starter is one of those messages.
- `BuildAssistant.tsx` has the same message structure.
- `Ask.tsx` renders one `.ask-answer` card at a time. A new answer replaces the old one, so feedback must be submitted before the next question or retained per answer id.
- `GameLab.tsx` renders `.plan-reply` and the plan card; the plan is the natural feedback target.
- `request()` in `web/src/api.ts` sets a 15 s default timeout; `askCurriculum` uses 10 s. No request id is currently read.

## 9. Facts that change the map

- “All assistance” is narrower than it sounds: only two endpoints can call a model; seven are deterministic.
- Project recall is not a separate route. It is an Ask outcome and should be a distinct trace outcome, not a separate HTTP surface.
- `game-lab/describe` and `game-lab/intent` are API-only today. Feedback scope needs an explicit decision.
- The provider chain includes OpenAI, contradicting the free-first preference. The harness version should record the actual chain.
- There is no existing telemetry to extend. This is a greenfield capture seam, not a dashboard retrofit.
- `chat_retention_days` already exists and is unused; use it rather than inventing a second retention setting.

## 10. Recommendation

1. Put an `AssistanceRun` context manager or decorator at the **route boundary** of each handler. It records the final outcome on every return path and returns the envelope to the response as `request_id`.
2. Instrument `generate_with_fallback` (or the generator chain) to emit a small `GenerationTrace`: attempted providers/models, per-attempt error class, fallback reason, and model tokens if available.
3. Trace the two starter GETs as `phase=starter`; trace the two chat POSTs as `phase=chat`; trace Ask with `harness_id=ask` or `project-recall` depending on the outcome; trace Game Lab with `phase=describe|plan|intent`.
4. Add `POST /api/assistance/feedback` keyed by `request_id` + `source`, upserting one thumb. No free text in v1.
5. Store traces in a separate SQLite database with a bounded queue and a daemon writer. Never let a write failure change the reply.
6. Keep raw child text out of the default record. Store hashes and lengths; make raw redacted text an explicit coach-review opt-in.
7. Leave T-017 as the offline safety/release gate. This map feeds it a dataset; it does not replace it.

## 11. Open decisions

These feed the next tickets:

- #198 — harness registry and version identity
- #199 — trace record and redaction
- #200 — capture seam, overhead, failure behavior
- #201 — on/off switch and coach control
- #202 — thumbs semantics and placement
- #203 — binary thumbs to accuracy/relevancy signal
- #204 — export and replay with T-017
- #205 — coach visibility and deletion
- #206 — success criteria and rollout
- #207 — prototype

## 12. Sources

- `src/bioglow/api/routes_assistance.py`
- `src/bioglow/api/routes_voice.py`
- `src/bioglow/api/routes_game_lab.py`
- `src/bioglow/api/deps.py`
- `src/bioglow/api/auth.py`
- `src/bioglow/api/rate_limit.py`
- `src/bioglow/api/errors.py`
- `src/bioglow/assistant_generator.py`
- `src/bioglow/orchestrator.py`
- `src/bioglow/context.py`
- `src/bioglow/answer_builder.py`
- `src/bioglow/curriculum_assistant.py`
- `src/bioglow/build_assistant.py`
- `src/bioglow/media/memory.py`
- `src/bioglow/config.py`
- `web/src/api.ts`
- `web/src/components/CurriculumAssistant.tsx`
- `web/src/components/BuildAssistant.tsx`
- `web/src/screens/Ask.tsx`
- `web/src/screens/GameLab.tsx`
