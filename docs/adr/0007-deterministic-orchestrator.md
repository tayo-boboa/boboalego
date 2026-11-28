# ADR-0007: Deterministic orchestrator, not a multi-agent framework

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

The product serves four children, including pre-readers, with a p95 target of a spoken answer in under five seconds. Tasks are short and schema-bound: generate a session plan, answer a grounded question, co-create a game, recall a project. The owner asked whether this should be a multi-agent setup with an orchestrator such as LangChain DeepAgents.

## Decision

Use a **deterministic pipeline** with typed state and fixed edges:

1. Guardrail
2. Intent router
3. Context builder (profile, session state, materials, open items)
4. Hybrid retriever
5. Structured generator (one schema per intent)
6. Grounding validator
7. Output moderator and TTS

Specialists are prompts plus schemas, not autonomous agents. Bounded loops are allowed only inside the plan generator (retrieve–draft–validate, max two retries) and the coach view (tool-calling for regenerate/pack operations).

No DeepAgents, CrewAI, or AutoGen in v1. LangGraph is not required; a plain Python `run_pipeline()` with Pydantic contracts is sufficient. LangGraph may replace the orchestration layer later without changing retrieval, prompts, or schemas.

## Consequences

- One model call in the normal path keeps latency and cost predictable.
- A single guardrail choke point makes the child-safety boundary testable.
- Failures map to a pipeline node, which keeps the golden-set evaluation actionable.
- Less "emergent" behavior; every branch must be designed and tested.
- If the product later needs open-ended research or long-horizon planning, the orchestrator interface allows a graph or agent runtime to be introduced behind it.
