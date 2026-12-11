# T-014 - Intent router and context builder

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#14](https://github.com/tayo-boboa/boboalego/issues/14)
- **Depends on:** T-013
- **Spec:** 0003 §2, §3; SAF-06
- **Estimate:** 0.5 day

## Goal

Route requests and assemble child-scoped context.

## Scope

- Rule-first intent classification with model fallback.
- Profile, session, materials, open items, recent projects.
- Profile text as a personalization query.
- Cross-child isolation.

## Deliverables

- `src/bioglow/orchestrator.py`
- `src/bioglow/context.py`
- `tests/test_context.py`

## Acceptance

- [x] Golden-set intents classify correctly.
- [x] Context never includes another child's data.
- [x] Context budget stays under 10,000 tokens (owner override; ticket default
      was 6,000).
- [x] Unknown intent falls back to question.

## Closeout evidence

- `src/bioglow/orchestrator.py` adds rule-first `classify_intent()` for the five
  spec 0003 §2 intents, session-number extraction, and a `ModelIntentClassifier`
  that is consulted only when the rules tie or return nothing. The free-first
  chain is Groq, OpenRouter free, then Gemini; `BIOGLOW_ASSISTANT_PROVIDER=off`
  keeps routing deterministic.
- `src/bioglow/context.py` builds one child-scoped `ContextBundle` with profile,
  session, materials, open items, recent projects, and approved kid-visible
  chunks. Open items and projects are filtered by `member_id`; a member from
  another team is rejected.
- Profile interests, age band, and mode form an additional personalization
  query against the same retrieval filters.
- `MAX_CONTEXT_TOKENS = 10_000`, each chunk is capped at `1_200` tokens, and at
  most `12` chunks are kept. `_fit_budget` drops session, projects, open items,
  material detail, and finally profile until the rendered bundle fits.
- `route_request()` joins the intent decision to the scoped context so callers
  cannot assemble a context for a different child.
- `/api/voice/ask` now routes through `route_request()`, uses the active member
  and team, passes the routed session to `answer_question()`, derives the age
  mode from the child profile when the client omits it, and returns the routed
  `intent` for observability.
- `tests/test_context.py` covers the golden intents, unknown-to-question
  fallback, rule/model ambiguity, session extraction, cross-child isolation,
  visitor privacy, profile personalization, the 10,000-token budget, a 200-token
  stress budget, and `route_request()`.
- `ruff` and scoped strict `mypy` pass.
