# T-048 — Define and validate the content ontology contract

- **Milestone:** M3
- **Status:** Done (loader + schema + tests complete; uncommitted)
- **GitHub issue:** [#53](https://github.com/tayo-boboa/boboalego/issues/53)
- **Parent:** T-047 / #52
- **Depends on:** None
- **Spec:** 0014; CIO-01, CIO-09, CIO-10

## What to build

Create a versioned JSON Schema and public JSON loader for the curriculum content ontology. A valid minimal ontology can be loaded into a usable graph; invalid data fails deterministically with clear validation errors. The contract covers source records, sessions and learning outcomes, source-located content units, pedagogical intent, assistant request intents, evidence and review states, visual regions, and the five agreed governance principles.

This ticket establishes the contract and validation seam; it does not populate the Session 5 corpus.

## Acceptance criteria

- [x] The versioned schema defines the ontology entities and relationships required by spec 0014.
- [x] The public loader accepts a minimal valid JSON fixture and returns a usable ontology graph.
- [x] Validation rejects missing/duplicate IDs, dangling references, missing slide primary intent, invalid controlled values, invalid provenance/review states, and malformed source locators.
- [x] Visual-region validation rejects invalid parentage and out-of-range or degenerate normalized bounds.
- [x] Governance mappings accept only autonomy, beneficence, transparency/explainability, accountability, and privacy/data protection, with the required concern/safeguard/review fields.
- [x] Unknown and needs-review states remain explicit; validation performs no network access.
- [x] Public-boundary tests cover valid and invalid input without coupling to private implementation details.

## Closeout evidence

- `src/bioglow/content_ontology.py` — public `load_content_ontology(path)` seam returning a frozen `ContentOntology` dataclass; raises `ContentOntologyError(ValueError)` with all validation problems. Includes the Guide-grounded `FacilitationPolicy`, per-unit facilitation moves, `Outcome.locator` provenance, source coverage, and slide → region → optional diagram validation.
- `src/bioglow/assets/content_ontology.schema.json` — versioned JSON Schema (draft 2020-12, `$id` …/1.0) documenting ontology, facilitation, coverage, and visual-unit constraints; loader remains authoritative for cross-record relationships.
- `tests/test_content_ontology.py` — 42 tests: minimal valid load, taxonomy/governance/facilitation rejection, ID/reference validation, visual-region bounds/parentage/outcome rules, provenance/locator, coverage, timing, and schema version.
- Full suite, Ruff, and strict mypy pass.

## Blocked by

None (can start immediately).
