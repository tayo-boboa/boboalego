# T-041 optional text-generation adapter

- **Status:** Accepted adapter contract. No code, registry, or release state changed.
- **Date:** 2026-12-08
- **Ticket:** [#99 Define the optional text-generation adapter and cost boundary](https://github.com/tayo-boboa/boboalego/issues/99)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Engine contract:** [ADR-0016](../adr/0016-build-lab-surface.md)
- **Depends on:** [Build Lab surface](t041-build-lab-surface.md), [age bands](t041-age-bands.md), [evidence and provenance](t041-evidence-provenance.md), [materials resolver](t041-materials-resolver.md)

## 1. Scope

This document defines the optional text-generation adapter: where it sits, what
it may rewrite, how it is turned on, how its model cost is recorded, and how the
deterministic path proves zero model calls.

It does not add a plan cost model, pricing, budget, or checkout field. The
adapter's model cost is separate from the plan's content.

## 2. Baseline

- Composition, the resolver, and `render_child` are deterministic and make no
  model call.
- `Settings` already exposes `llm_provider`, `openai_api_key`,
  `gemini_api_key`, and `monthly_cap_usd` (default $15).
- #145 forbids a model call during render.
- The map says text generation is wording only, off by default, separately
  visible, and costed.
- The adapter is the only optional model call in the Build Lab. Runtime vision
  remains forbidden.

## 3. Position

The adapter is a **post-composition view transform**, outside the engine:

```text
compose_plan -> render_child -> collect_text_fields -> TextAdapter.adapt
             -> apply_text_overlay -> ChildView
```

- `compose_plan` never sees the adapter.
- The resolver never sees the adapter.
- `render_child` never calls the adapter; it returns the authored view.
- The adapter receives only the allowlisted text fields from the view, never the
  plan, provenance, locators, hashes, or review states.
- The overlay is applied after render. If it is absent or rejected, the authored
  view ships unchanged.

The engine exposes two pure helpers so the allowlist and the post-check live in
one place:

| Function | Signature |
|---|---|
| `collect_text_fields` | `(ChildView, TextPolicy) -> TextRequest \| None` |
| `apply_text_overlay` | `(ChildView, TextResult) -> ChildView` |

`collect_text_fields` returns `None` when generation is disabled. It performs no
model call.

## 4. Default-off behaviour

- Generation is **off by default**.
- `NullTextAdapter` returns the authored copy and raises if a model call is
  attempted.
- Enabling is a coach/deployment decision. A child cannot toggle it.
- The plan body keeps its authored strings and its `plan_hash`; the adapter
  produces a sidecar overlay and usage record.
- The child sees no “AI” badge. The coach sees whether generation was on, which
  adapter/model, which fields were adapted, and the cost.
- The authored copy is always available, so a later render without the adapter
  works.

## 5. Allowlist

The adapter may rewrite only:

| Field kind | Examples |
|---|---|
| `title` | The plan title. |
| `summary` | The one- or two-sentence plan summary. |
| `turn.prompt` | “Pick a path.” |
| `choice.label` | “A loop”, “A zigzag”. |
| `transition` | “Now check the walls.” |
| `encouragement` | A neutral, no-score encouragement line. |

It may **never** rewrite or supply:

- step instructions;
- verification;
- safety, allergens, supervision, or tools;
- source-stated rationale;
- material requirements, quantities, candidates, tiers, or availability;
- placement or footprint;
- provenance, citations, locators, chunk IDs, or hashes;
- `Swap:`, `Maker idea:`, `Your idea:` labels;
- review states, badges, reason codes, or suppressed claims;
- costs, scores, ranks, streaks, or progress.

A step instruction is source-located. A rationale is a quote. A safety line is a
gate. None of them is a wording field.

## 6. Request and result

### 6.1 `TextRequest`

```json
{
  "plan_id": "sha256:...",
  "plan_version": 3,
  "age_band": "builder",
  "policy": {
    "max_calls": 1,
    "max_cost_usd": 0.02,
    "timeout_seconds": 3.0,
    "monthly_cap_usd": 15.0
  },
  "fields": [
    {
      "field_id": "summary",
      "kind": "summary",
      "authored_text": "Guide a rescuer to the animal.",
      "authored_speech": "Guide a rescuer to the animal.",
      "max_words": 14,
      "claims": [],
      "allowed_facts": [],
      "context": "Rainforest Rescue Maze, Builder, Session 1"
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `field_id` | Stable id within the view. |
| `kind` | One of the allowlisted kinds. |
| `authored_text` / `authored_speech` | The deterministic copy. |
| `max_words` | The band cap, or null. |
| `claims` | Structured claim IDs already in the field; the adapter cannot add one. |
| `allowed_facts` | Numbers, colours, or part labels the adapter may mention. |
| `context` | Bounded title/band/session context; no locators. |

The request contains no source path, page, hash, review state, or child profile.

### 6.2 `TextResult`

```json
{
  "status": "ok",
  "overlay": {
    "summary": {
      "text": "Lead the rescuer to the animal.",
      "speech": "Lead the rescuer to the animal."
    }
  },
  "usage": { "call_count": 1, "estimated_cost_usd": 0.0012 },
  "fallback_reason": null
}
```

`status` is `ok` or `fallback`. `overlay` contains only requested field IDs. On
`fallback`, `overlay` is empty and `fallback_reason` is one of:

| Reason | Meaning |
|---|---|
| `disabled` | Generation is off. |
| `adapter_unavailable` | No adapter is configured. |
| `timeout` | The call exceeded its budget. |
| `error` | The adapter or provider failed. |
| `invalid_overlay` | The post-check rejected the result. |
| `budget_exceeded` | The per-plan or monthly cap would be exceeded. |

## 7. Post-check

`apply_text_overlay` rejects a result when:

1. a field ID is not in the request;
2. a requested field is missing;
3. a field exceeds its `max_words`;
4. a numeric token or part label is not in `authored_text` or `allowed_facts`;
5. a claim ID changes;
6. a banned label, review state, or source token appears;
7. the overlay is empty when `status: ok`.

A rejected result is treated as `fallback`; the authored view ships. The coach
sees `invalid_overlay` and the field ID.

## 8. Model cost

Cost is a **model-usage** record, not a plan cost. The plan has no price,
budget, or checkout field.

### 8.1 `TextGenerationUsage`

```json
{
  "adapter_id": "openai:gpt-4.1-mini",
  "model": "gpt-4.1-mini",
  "calls": [
    {
      "call_id": "call-1",
      "prompt_tokens": 180,
      "completion_tokens": 60,
      "estimated_cost_usd": 0.0012,
      "latency_ms": 840,
      "status": "ok"
    }
  ],
  "call_count": 1,
  "prompt_tokens": 180,
  "completion_tokens": 60,
  "estimated_cost_usd": 0.0012,
  "plan_cap_usd": 0.02,
  "monthly_cap_usd": 15.0,
  "budget_status": "within"
}
```

- Recorded per call and per plan.
- Stored in a coach-only sidecar with the rendered view and the saved item; not
  in the `BuildPlan` body.
- The adapter uses the existing `Settings.monthly_cap_usd`; a per-plan cap is
  part of the policy.
- `budget_status` is `within` or `exceeded`. Exceeding it stops generation and
  falls back to authored copy.
- The child never sees a cost. The coach sees the per-plan total and the call
  list.

### 8.2 What is not recorded

- No per-child price, subscription, invoice, or checkout.
- No plan-level cost field.
- No cost in the `BuildPlan` schema.
- No cost on a child-facing surface.

## 9. Failure and timeout

- One bounded attempt per adapted view; no retry loop.
- Timeout: 3 seconds, configurable by policy.
- On timeout, error, invalid overlay, or budget exhaustion: use the authored
  copy, record `fallback_reason`, and ship the plan.
- The child sees no error, spinner, or degraded label.
- The coach sees the fallback reason and the field IDs.
- A failed adapter never blocks save, resume, or render.

## 10. Visibility

| Audience | Sees |
|---|---|
| Child | The authored or adapted copy. No badge, no model name, no cost. |
| Coach | On/off, adapter ID, model, adapted field IDs, per-call records, per-plan total, budget status, fallback reason. |
| Saved list | A neutral item card. The coach sees a text-generation marker; the child does not. |

The plan's `review` object does not carry the usage. The sidecar is attached to
the view/saved item so the immutable plan stays deterministic.

## 11. Zero-model-call proof

The deterministic path is proved by construction, not by log inspection:

1. `collect_text_fields` returns `None` when generation is off.
2. `NullTextAdapter` raises if `adapt` is called.
3. The default renderer never imports or constructs a provider client.
4. A test asserts `usage is None`, `overlay` is empty, and `ChildView` equals the
   authored baseline.
5. A network guard rejects outbound calls in the deterministic suite.
6. Adapter tests use a fake adapter; provider tests are separate and opt-in.
7. The `TextAdapter` protocol is injected; the engine has no module-level
   provider singleton.

## 12. Invariants

1. The adapter is post-composition and never changes a plan fact.
2. Generation is off by default; a child cannot enable it.
3. An adapted field is in the allowlist; step, safety, rationale, material,
   placement, and provenance fields are never sent.
4. The authored copy is always retained.
5. A rejected, timed-out, failed, or over-budget result falls back to authored
   copy.
6. Cost is recorded per call and per plan in a coach-only sidecar, never in the
   plan.
7. The deterministic path makes zero model calls and has no network client.
8. The child sees no model badge or cost.
9. The plan body and `plan_hash` are unchanged by adaptation.
10. A saved item can reproduce its wording from the stored overlay or fall back
    to the authored copy.

## 13. What this does not decide

- The provider, model, or prompt design.
- The exact price table; the adapter records an estimate from its config.
- The UI placement of the coach’s usage panel.
- The monthly budget policy beyond `Settings.monthly_cap_usd`.
- Voice/TTS ([#22](https://github.com/tayo-boboa/boboalego/issues/22)).
- The plan’s own cost model, which does not exist.
- Acceptance fixtures ([#101](https://github.com/tayo-boboa/boboalego/issues/101)).

## 14. Acceptance implications

#101 must assert at least:

- the default path constructs no adapter and makes zero model calls;
- `NullTextAdapter` raises if called;
- the authored `ChildView` equals the baseline;
- an allowed field can be adapted without changing a claim ID;
- an invented number, part ID, source token, or banned label is rejected;
- a timeout, error, and budget exhaustion fall back to authored copy;
- the overlay never changes the plan body or `plan_hash`;
- the usage sidecar has per-call and per-plan totals and is coach-only;
- the child view contains no model name, badge, or cost;
- a saved item reproduces the overlay or falls back to authored copy.
