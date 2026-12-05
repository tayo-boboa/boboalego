# T-047 — Curriculum content intent ontology and Session 5 pilot

- **Milestone:** M3
- **Status:** Done — reworked by T-079 / [#86](https://github.com/tayo-boboa/boboalego/issues/86)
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

- [x] CIO-01..CIO-14 in spec 0014 pass.
- [x] Every Session 5 slide has a primary pedagogical intent and a Guide outcome link or explicit reviewed no-direct-outcome rationale.
- [x] Loader rejects invalid identifiers, references, taxonomies, provenance, review states, and visual geometry.
- [x] Unapproved external snapshots are excluded from eligible pilot content.
- [x] T-013 consumes this contract without expanding its retrieval scope.

## Closeout evidence

- T-048 / #53: versioned schema, public loader, and 0015 1.1 extension with audience, visual-context links, and the batch release seam.
- T-049 / #54: all 12 Session 5 slides mapped to the two Guide outcomes or explicit no-direct-outcome rationale.
- T-050 / #55: 27 cross-source core units plus 9 visual units covering Guide, slides, Engineering Notebook page 16, five transcript windows, and eight Book 2 Bag 7 build steps. The `link` coverage state is explicitly `unavailable` because zero links are approved.
- T-051 / #56: reviewed visual regions/diagram, decorative suppression, immutable source hash check, and the human-readable schematic.
- Loader tightening: source identity/hash, outcome source references, unit-type locators, and ordered transcript bounds are validated by `tests/test_content_ontology.py`.
- `tests/test_session_5_schematic.py` verifies every source, outcome, and visual unit is documented, and that pedagogical intent, assistant request intent, overlay data, and unchanged source media remain distinct.
- Full suite, Ruff, and strict mypy pass. Session 5 remains schema version 1.0 and loads unchanged under the 1.1-compatible loader.
- **Rework (T-079 / #86):** a new 1.3 pilot instance,
  `data/ontology/session-5-complementary.json`, keeps Session 5 as authority
  and adds the six complementary source families, nine snapshots, 63 semantic
  registry units, 141 page units, and 103 page-parented region units as
  supplemental, source-only records. See `0014A`. The approved
  `session-5.json` is not rewritten.
