# T-051 — Add Session 5 visual regions and ontology schematic

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#56](https://github.com/tayo-boboa/boboalego/issues/56)
- **Parent:** T-047 / #52
- **Depends on:** T-049
- **Spec:** 0014; CIO-06, CIO-07, CIO-13

## What to build

Represent pedagogically meaningful Session 5 slide panels and diagrams as stable child visual regions, link them to the outcomes they support, and deliver a human-readable schematic of the ontology and visual hierarchy. The UI overlay is separate from the source image.

## Acceptance criteria

- [ ] Meaningful panels/diagrams have stable IDs, valid parent links, visual roles, reviewed messages, source locators, evidence state, and outcome links.
- [ ] Regions use normalized slide-relative bounds in `[0, 1]`; invalid, degenerate, or out-of-bounds geometry fails loader validation.
- [ ] Decorative regions can be identified without an invented message.
- [ ] Source slide images remain unchanged; border style and rendering are not stored as ontology facts.
- [ ] A human-readable schematic shows source relationships, slide → region → optional diagram hierarchy, and separate UI overlays.
- [ ] Visual-region annotations validate through the public ontology loader.
