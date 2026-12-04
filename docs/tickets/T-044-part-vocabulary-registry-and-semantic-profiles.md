# T-044 - Part vocabulary registry and semantic profiles

- **Milestone:** M2
- **Status:** In Progress (owner waived the dependency gate for scoped registry work; #40 and #43 remain open)
- **GitHub issue:** [#44](https://github.com/tayo-boboa/boboalego/issues/44)
- **Parent:** T-040 / #40
- **Depends on:** T-040, T-043
- **Spec:** 0013; SPO-01..SPO-05, SPO-14
- **Estimate:** 1.5 days

## Goal

Create the project-scoped part vocabulary registry and reviewed semantic profiles for the 277 inventory elements, using only source-supported links to Book 1 and Book 2 concepts.

## Scope

- Store one `PartElement` per printed inventory element ID with quantity, page/bbox, native image reference, source hash, and explicit review state.
- Keep `PartElement`, reusable `PartConcept`, and `PartOccurrence` distinct.
- Normalize source wording and aliases from both text books; preserve Book 1/Book 2 provenance for the 112-concept union baseline.
- Populate supported category, colour, dimensions/qualifiers, geometry/interfaces, limitations, aliases, and Sprout/Builder descriptions. Keep unresolved fields explicit.
- Store Book 2 glossary/functional-part definitions with page provenance; do not infer official design IDs.
- Version the capability vocabulary and named affordance rules; keep rules `needs_review` until owner/coach approval, and suppress derived outputs when required inputs are unreviewed.
- Import stable `asset_id` references from T-043; do not duplicate image extraction or variants.
- Provide deterministic seed/import/rebuild and a review queue for unresolved or unreviewed fields.

## Deliverables

- Project-scoped vocabulary loader and registry data
- Semantic profile/rule data with provenance and review state
- Deterministic import/rebuild path and unresolved review report
- Tests at inventory, concept-link, claim-provenance, and rebuild boundaries

## Acceptance

- [x] SPO-01: every inventory element has project-scoped identity, quantity, native image reference, source page/bbox, source hash, and explicit review state.
- [x] SPO-02: part elements, reusable concepts, and step occurrences are distinct; inventory-only elements are retained unresolved rather than forced into text concepts.
- [x] SPO-03: supported profiles expose category, colour, dimensions/qualifiers, geometry/interfaces, limitations, aliases, and Sprout/Builder descriptions; unsupported values remain unknown/needs-review.
- [x] SPO-04: every populated semantic field carries claim type, review state, and provenance.
- [x] SPO-05: capability claims are generated only from enabled, versioned, reviewed rules and reviewed inputs; rule ID and input evidence are retained.
- [x] SPO-14: unchanged sources produce deterministic vocabulary records and rebuildable derived indexes without modifying source documents.
- [x] Inventory reconciliation is 277 unique elements / 761 pieces; Book 1 and Book 2 concept provenance remains project/book scoped.

## Dependencies and status

- #40 provides source-located part concepts/occurrences and Book 2 sub-build-aware records.
- #43 provides native image assets and stable `asset_id` references.
- Keep this issue unready until both dependencies close or the owner waives the gate.

## Out of scope

- Lift-mechanism answer/query slice and golden Q&A (T-045).
- Runtime vision or external catalog lookup.
- Automatic official LEGO design-ID inference.
- UI or Idea Lab integration.
- Approving the general affordance rules without owner/coach review.

## References

- `docs/spec/0013-part-vocabulary-and-semantic-ontology.md`
- `docs/research/2026-12-04-part-vocabulary-and-ontology.md`
- `docs/research/2026-12-04-book2-text-instructions.md`
- `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md`

## TDD evidence

- 15 focused tests cover loading, count/duplicate/rule validation, real-seed reconciliation, occurrence/concept separation, profile resolution, geometry/limitations, per-field claims, capability gating, review queue, and deterministic writing.
- Full suite: 148 passed, 1 skipped; Ruff clean; strict mypy clean.
- Real seed: 277 elements / 761 pieces; 112 text concepts plus 10 supplements = 122 registry concepts; 19 rules remain `needs_review`, so derived capabilities are suppressed.
- All 277 inventory elements remain unlinked to a reviewed concept and are queued for review; no unsupported identity match was forced.
