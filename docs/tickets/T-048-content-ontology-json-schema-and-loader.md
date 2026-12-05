# T-048 — Define and validate the content ontology contract

- **Milestone:** M3
- **Status:** In Progress (0014 contract complete; 0015 v1.1 extension active)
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
- [ ] Version 1.1 accepts explicit source/unit audience and typed
  visual-context links; version 1.0 remains loadable without inferred audience.
- [ ] The public eligibility/release seam filters source approval, audience,
  claim/review state, and supported crosswalks, with visible suppression
  reasons for both consumer uses.
- [ ] Session 5 and Bag 7 pilot records pass through the seam without changing
  T-013 ranking or T-041 constraints.

## Closeout evidence

- `src/bioglow/content_ontology.py` — public `load_content_ontology(path)` seam returning a frozen `ContentOntology` dataclass; raises `ContentOntologyError(ValueError)` with all validation problems. Includes the Guide-grounded `FacilitationPolicy`, per-unit facilitation moves, `Outcome.locator` provenance, source coverage, and slide → region → optional diagram validation.
- `src/bioglow/assets/content_ontology.schema.json` — versioned JSON Schema (draft 2020-12, `$id` …/1.0) documenting ontology, facilitation, coverage, and visual-unit constraints; loader remains authoritative for cross-record relationships.
- `tests/test_content_ontology.py` — 42 tests: minimal valid load, taxonomy/governance/facilitation rejection, ID/reference validation, visual-region bounds/parentage/outcome rules, provenance/locator, coverage, timing, and schema version.
- Full suite, Ruff, and strict mypy pass.
- The 0015 extension and batch release seam remain open for implementation.

## Blocked by

None (can start immediately).
