# T-051 — Add Session 5 visual regions and ontology schematic

- **Milestone:** M3
- **Status:** Done — visual annotations coach-signed-off as `reviewed`
- **GitHub issue:** [#56](https://github.com/tayo-boboa/boboalego/issues/56)
- **Parent:** T-047 / #52
- **Depends on:** T-049
- **Spec:** 0014; CIO-06, CIO-07, CIO-13

## What to build

Represent pedagogically meaningful Session 5 slide panels and diagrams as stable child visual regions, link them to the outcomes they support, and deliver a human-readable schematic of the ontology and visual hierarchy. The UI overlay is separate from the source image.

## Acceptance criteria

- [x] Meaningful panels/diagrams have stable IDs, valid parent links, visual roles, coach-reviewed messages, source locators, review state, and outcome links or an explicit no-direct-outcome rationale.
- [x] Regions use normalized slide-relative bounds in `[0, 1]`; invalid, degenerate, or out-of-bounds geometry fails loader validation.
- [x] Decorative visuals can be identified without an invented message.
- [x] Source slide images remain unchanged; border style and rendering are not stored as ontology facts.
- [x] A human-readable schematic shows source relationships, slide → region → optional diagram hierarchy, and separate UI overlays.
- [x] Visual-region annotations validate through the public ontology loader.

## Closeout evidence

- `data/ontology/session-5.json` contains **9 visual units** across Slides 3, 4, 5, 6, 7, and 9:
  - outcome-linked examples: slide 3 lift photo, slide 6 lift model, slide 9 tree model and scientist figures;
  - explicit no-direct-outcome annotations for the rainforest-globe vocabulary visual, the Core Values panel/diagram, and the notebook response-area illustration;
  - one decorative slide-5 character with no invented message;
  - one nested hierarchy: slide 4 → innovation panel region → lightbulb diagram.
- Every visual unit has a stable ID, parent, slide locator, PPTX shape name, chunk ID, normalized source bbox, separate overlay bounds, and a review state.
- The coach reviewed and signed off all nine visual annotations; their unit `review_state` is `reviewed`. Source outcome text remains traceable to Guide evidence.
- The source PPTX SHA-256 remains `95ea0ac4151b6e1c97c4b4485c8cf14f74c7996f7d29867d6362e718b3a389bf`; no source image or slide was modified.
- `docs/spec/diagrams/0014-session-5-visual-regions.md` documents the selected regions, hierarchy, outcome links, explicit no-direct mappings, decorative handling, and separate UI overlay layer.
- Loader validation now enforces slide → region → optional diagram parentage, same-slide locators, source-shape locator fields, visual bounds, meaningful-message/outcome requirements, and explicit no-direct-outcome rationale.
- `tests/test_session_5_visual_regions.py` — 13 tests through the public loader, including reviewed-state assertions, exact normalized bounds from the source lift image, and verification that the original PPTX hash is unchanged.
- Full suite, Ruff, strict mypy, and Draft 2020-12 schema validation pass.

## Blocked by

- T-049 — Map Session 5 slides to Guide outcomes and teaching intent. (done)
