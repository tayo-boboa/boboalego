# T-047 — Curriculum content intent ontology and Session 5 pilot

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#52](https://github.com/tayo-boboa/boboalego/issues/52)
- **Depends on:** T-005, T-010, T-011, T-040
- **Blocks:** T-013 content retrieval implementation
- **Spec:** [0014 — Curriculum Content Intent Ontology](../spec/0014-curriculum-content-intent-ontology.md); CIO-01..CIO-14
- **Estimate:** TBD

## Goal

Create a versioned cross-source curriculum ontology that captures learning outcomes, pedagogical intent, sequence/pacing evidence, assistant request-intent support, and source-located visual regions. Validate the design with the Session 5 Science Helpers pilot.

## Scope

- Define the versioned JSON Schema and content ontology JSON contract.
- Implement the public `load_content_ontology(path)` loader/validator.
- Populate Session 5 across its full slide deck, corresponding Guide material, referenced Notebook task, video transcript, relevant build records, and approved related links.
- Include a human-readable ontology/visual-region schematic.
- Preserve source authority, review/provenance, rights/approval, and explicit unknown states.
- Keep pedagogical intent distinct from assistant request intent.
- Keep visual region geometry separate from UI overlay rendering and preserve original source images.

## Deliverables

- JSON Schema and populated Session 5 JSON instance.
- Loader and public-boundary validation tests.
- Human-readable ontology schematic.
- Session 5 pilot validation report or equivalent test evidence.

## Acceptance

- [ ] CIO-01..CIO-14 in spec 0014 pass.
- [ ] Every Session 5 slide has a primary pedagogical intent and a Guide outcome link or explicit reviewed no-direct-outcome rationale.
- [ ] Loader rejects invalid identifiers, references, taxonomies, provenance, review states, and visual geometry.
- [ ] Unapproved external snapshots are excluded from eligible pilot content.
- [ ] T-013 consumes this contract without expanding its retrieval scope.
