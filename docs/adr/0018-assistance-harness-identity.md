# ADR-0018: Assistance harness identity and versioning

- **Status:** Accepted
- **Date:** 2026-12-11
- **Map:** #195 — Assistance evaluation, feedback, and trace map

## Context

The evaluation map needs traces that can be compared and replayed across prompt, model, and content changes. Today the companion has nine assistance entry points across five user-facing surfaces, but no request identity, harness identity, harness version, or component provenance. Only the two chat endpoints can call a model, and their provider metadata stops at `provider`; the model, attempted providers, fallback reason, and latency are discarded. `BuildPlan` is versioned, but an assistance run is not.

A trace must answer two different questions without conflating them:

1. Did the **behavior** change? Prompts, deterministic rules, provider policy, safety policy, or response shaping.
2. Did the **data** change? The curriculum bundle, retrieval index, or project memory the run read.

It must also stay comparable across laptops where different API keys and model overrides are active, and it must give deterministic, offline, and refused runs the same identity scheme as model-assisted runs.

## Decision

### Identity unit

Use five stable surface IDs:

- `slide-helper`
- `build-helper`
- `ask`
- `project-recall`
- `game-lab`

Each surface has one or more phases, and identity is the pair `(harness_id, phase)`:

| `harness_id` | phases |
|---|---|
| `slide-helper` | `starter`, `chat` |
| `build-helper` | `starter`, `chat` |
| `ask` | `answer` |
| `project-recall` | `answer` |
| `game-lab` | `describe`, `plan`, `intent` |

That yields nine versioned keys. Project recall is its own harness because its behavior path differs from the rest of Ask, not merely its outcome. Safety refusals belong to the owning harness with `status=refused`; there is no separate safety harness.

### Registry

The registry is checked in and reviewed like code. Each entry declares:

- immutable `harness_id` and `phase`
- HTTP method and route
- `kind`: `deterministic`, `model-assisted`, or `mixed`
- `status`: `active` or `retired`, plus `retired_at`
- owner role
- component map
- content dependencies

A release check enumerates every assistance route and fails on any missing or extra entry. Entries are never deleted, IDs and phases are never reused for different behavior, and retired entries remain resolvable for old traces.

### Version

A harness version is the SHA-256 of a canonical manifest: sorted-key UTF-8 JSON with no insignificant whitespace. It is displayed as `sha256:<12 hex>` and stored in full in the trace.

The manifest has named components:

- `prompt` — static prompt template IDs and source hashes
- `rules` — deterministic guide modules and declared constants
- `provider_policy` — declared provider order, model IDs, timeouts, token limits, and generation parameters
- `safety` — the shared safety policy
- `response` — the route's response-shaping policy

Shared components hash identically across entries. Safety is shared and included in every harness version: a safety change is a behavior change everywhere, so it bumps all nine keys.

The version hashes **declared defaults**, not the effective key set. Runtime provider and model overrides are recorded in the trace as `policy_overrides`, so one codebase keeps one version across laptops and CI.

Prompt templates are checked in with stable IDs. Only the static template source and its variable names are hashed; rendered prompts and child text are never part of a version.

Python behavior modules hash by normalized AST. Prompt and other text assets hash by normalized source text (LF line endings, trailing whitespace removed). `registry_schema_version` increments whenever the manifest format or hashing rules change.

### Separate identities

Do not fold these into `harness_version`:

- `code_revision` — the application revision the run executed
- `content_version` — the curriculum bundle, index, or project-memory snapshot the run read
- `registry_schema_version` — the registry and manifest format
- `trace_schema_version` — the trace record contract

### Exposure

Every successful assistance response carries:

- a body field `harness: { id, phase, version }`
- an `X-Bioglow-Harness` header with the short version

The same identity is written to the trace, exposed in the coach inspector, and reported by the health surface. Transport-level errors that produce no assistance output do not carry it.

Each trace embeds the full manifest snapshot plus `code_revision` and `content_version`, so replay does not depend on the registry retaining old state.

### Runs

Deterministic, offline, and refused runs use the owning harness identity. The trace records `generation_mode`, `model`, `fallback_used`, `fallback_reason`, and `status`; there is no `-deterministic` variant and no separate deterministic ID.

The canonical provider policy is free-first: `Groq → OpenRouter free → Gemini`. OpenAI is opt-in only through an explicit provider selection.

### Change rules

- Versions recompute automatically from the manifest; there is no manual bump.
- A release check asserts that every assisted route reports a version.
- The reviewer of a registry or component change owns the behavior change.
- The coach can switch capture on or off but cannot edit identity or versions.

## Consequences

- Traces from different machines, modes, and phases are directly comparable when their harness versions match.
- A prompt change produces a new version without a manual bookkeeping step.
- A safety change invalidates every harness version, which is intentional but noisy; the component map shows what moved.
- Old traces remain self-contained because they embed the manifest and content identity.
- Prompts must move out of inline f-strings into checked-in templates before the first version can be computed.
- A run with a policy override is only replayable when the trace's overrides are applied; the version alone is not sufficient.
- Adding or renaming a harness becomes a reviewed registry change with a release gate, not an incidental route edit.

## Considered options

- **Git SHA only.** Rejected: unrelated commits change identity and component-level comparison is lost.
- **Manual semver.** Rejected: it drifts without a bump rule the project will actually follow.
- **One version per surface.** Rejected: a starter text change would invalidate every chat trace.
- **Effective provider chain including active keys.** Rejected: the same code would version differently per laptop.
- **DB-backed registry.** Rejected: it is not diffable, not reviewed like code, and can drift silently.
- **Separate `safety_version`.** Rejected: it hides a real behavior change from the harness version.
