# T-048 — Define and validate the content ontology contract

- **Milestone:** M3
- **Status:** Done (0014 contract, 0015 v1.1, 0017 v1.3, 0014A page → region)
- **GitHub issue:** [#53](https://github.com/tayo-boboa/boboalego/issues/53)
- **Parent:** T-047 / #52
- **Depends on:** None
- **Spec:** 0014; 0015 CORP-23, CORP-24

## What to build

Create a versioned JSON Schema and public JSON loader for the curriculum content ontology. A valid minimal ontology can be loaded into a usable graph; invalid data fails deterministically with clear validation errors. The contract covers source records, sessions and learning outcomes, source-located content units, pedagogical intent, assistant request intents, evidence and review states, visual regions, and the five agreed governance principles.

This ticket establishes the contract and validation seam. The Session 5
cross-source data remains in T-050; the Bag 7 rationale data remains in T-054.

## Scope added from spec 0015

- Extend the contract additively to version 1.1 with source and unit audience
  values `coach`, `learner`, and `mixed`. A unit may override the source
  default only when reviewed. Existing 1.0 records load with audience
  `unknown`; unknown audience is not child-facing.
- Add typed `visual_context_links` between visual content units and build
  steps. Keep both locators, context kind, and review state.
- Add one public batch eligibility/release seam for course-authoring and
  child-game consumers. It returns eligible source-located records and explicit
  suppression reasons.
- Validate the seam using the existing Session 5 and Bag 7 records. Do not
  duplicate either pilot.

## Acceptance criteria

- [x] The versioned schema defines the ontology entities and relationships required by spec 0014.
- [x] The public loader accepts a minimal valid JSON fixture and returns a usable ontology graph.
- [x] Validation rejects missing/duplicate IDs, dangling references, missing slide primary intent, invalid controlled values, invalid provenance/review states, and malformed source locators.
- [x] Visual-region validation rejects invalid parentage and out-of-range or degenerate normalized bounds.
- [x] Governance mappings accept only autonomy, beneficence, transparency/explainability, accountability, and privacy/data protection, with the required concern/safeguard/review fields.
- [x] Unknown and needs-review states remain explicit; validation performs no network access.
- [x] Public-boundary tests cover valid and invalid input without coupling to private implementation details.
- [x] Version 1.1 accepts explicit source/unit audience and typed
  visual-context links; version 1.0 remains loadable without inferred audience.
- [x] The public eligibility/release seam filters source approval, audience,
  and claim/review state, with visible suppression reasons for both consumer
  uses. Crosswalks remain optional, as agreed.
- [x] Session 5 and Bag 7 pilot records pass through the seam without changing
  T-013 ranking or T-041 constraints.

## Closeout evidence

- `src/bioglow/content_ontology.py` — public `load_content_ontology(path)` seam returning a frozen `ContentOntology` dataclass; raises `ContentOntologyError(ValueError)` with all validation problems. Includes the Guide-grounded `FacilitationPolicy`, per-unit facilitation moves, `Outcome.locator` provenance, source coverage, and slide → region → optional diagram validation.
- 0015 extension — additive audience on sources/units with unit → source → `unknown` resolution; typed `visual_context_links` with both locators, `instruction_derived` / `visual_reviewed` kind, review state, and exact evidence; public `release_content_batch(ontology, *, consumer, source_ids=None, vocabulary=None)` returning eligible records, excluded records with stable reason codes, and coverage.
- `src/bioglow/assets/content_ontology.schema.json` — versioned JSON Schema (draft 2020-12, `$id` …/1.1) documenting ontology, audience, visual-context links, facilitation, coverage, and visual-unit constraints; loader remains authoritative for cross-record relationships.
- `tests/test_content_ontology.py` — 54 tests: minimal valid load, taxonomy/governance/facilitation rejection, ID/reference validation, source identity/hash, unit-type locators, transcript bounds, visual-region bounds/parentage/outcome rules, provenance/locator, coverage, timing, audience resolution, and visual-context-link validation.
- `tests/test_content_batch.py` — 18 tests: audience gating, source approval, review/claim suppression, occurrence-gated rationale/function release, source-batch scoping, coverage, visual-context release, and part occurrence/rationale/function-claim release.
- `tests/test_content_batch_pilot.py` — 6 integration tests over the real 1.0 Session 5 ontology and Bag 7 vocabulary, including legacy unknown-audience exclusion, deterministic release, and the T-041 consumer record set.
- Full suite, Ruff, and strict mypy pass.
- The extension is additive: `data/ontology/session-5.json` remains version 1.0 and loads with audience `unknown`.

## 1.3 and registry readiness (T-079 / 0014A)

No further contract rework is needed to consume the complementary registry:

- The schema `$id` is `.../1.3` and already defines the supplemental source
  fields, structured profiles, source use, delivery lane, snapshot IDs, and
  page/region unit types.
- The loader now also accepts `page → region` parentage and page-based visual
  locators, without changing slide → region behavior.
- `data/ontology/session-5-complementary.json` validates against the JSON
  Schema with **zero errors** and loads through the public loader.
- The registry remains a separate source-of-truth register. The pilot merges it
  by reference: six family sources, nine snapshot sources, 63 semantic units,
  141 page units, and 103 region units. Merging the registry file itself into
  the content ontology would duplicate governance state and is not required.
- The 1.3 schema and loader support the batch; the remaining release action is
  a branch merge/push, not another contract change.

## Blocked by

None (can start immediately).
