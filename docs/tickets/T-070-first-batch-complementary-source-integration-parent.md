# T-070 — First-batch complementary-source integration (parent)

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#76](https://github.com/tayo-boboa/boboalego/issues/76)
- **Parent:** Spec 0017; related T-062 / [#68](https://github.com/tayo-boboa/boboalego/issues/68) (closed)
- **Spec:** [0017 — First-Batch Complementary-Source Integration and Ontology 1.3](../spec/0017-first-batch-complementary-source-integration.md)
- **Research:** [Spec input](../research/2026-12-05-first-batch-complementary-source-spec-input.md); [first-batch review](../research/2026-12-05-first-batch-source-review.md); [landscape](../research/2026-12-05-complementary-learning-resource-landscape.md)

## Goal

Coordinate the governed integration of six complementary source families into
the existing source-register, semantic-unit, content-ontology, crosswalk, and
release seams without changing T-041, T-013, or existing approved records.

## Child tickets

- T-071 / [#79](https://github.com/tayo-boboa/boboalego/issues/79) — Source-family/snapshot register 1.1 and loader.
- T-072 / [#78](https://github.com/tayo-boboa/boboalego/issues/78) — Semantic-unit register 1.1 with structured profiles.
- T-073 / [#77](https://github.com/tayo-boboa/boboalego/issues/77) — Content ontology 1.3 additive fields and compatibility.
- T-074 / [#80](https://github.com/tayo-boboa/boboalego/issues/80) — Separate crosswalk register.
- T-075 / [#83](https://github.com/tayo-boboa/boboalego/issues/83) — Release seam for course, family, and child-game consumers.
- T-076 / [#82](https://github.com/tayo-boboa/boboalego/issues/82) — Populate the six source families and 63 candidate units.
- T-077 / [#81](https://github.com/tayo-boboa/boboalego/issues/81) — Coverage, deterministic rebuild, and full tests.

## Existing issue merge targets

- **#15 / T-015 Session Plan Generator:** merge course-authoring consumption of
  approved complementary units into #15. Do not create a duplicate
  course-plan consumer ticket.
- **#41 / T-041:** unchanged. Complementary units are excluded from child game
  suggestions by default; no household/printed/device material enters T-041.
- **#13 / T-013:** unchanged. No ranking, filter, or retrieval-algorithm work.
- **#53 / T-048, #69 / T-064, #71 / T-065, #73 / T-066, #72 / T-067, #75 / T-069:**
  closed baselines. This spec is additive; do not reopen or duplicate them.
- **#68 / T-062:** closed. Do not reopen; T-070 is the new parent.

## Acceptance

- [ ] Each child ticket has one reviewable deliverable and source-located
  acceptance tests.
- [ ] Existing 1.0 source/semantic registers and 1.0–1.2 content ontology
  documents remain loadable.
- [ ] Rights, storage, audience, review, and approval gates are explicit; no
  source or unit is auto-approved.
- [ ] All six source families are excluded from child-game release by default.
- [ ] Course/family release labels supplemental material and keeps family
  participation optional.
- [ ] No source file, `data/manifest.json`, T-013 ranking, T-041 mechanics, or
  existing approved spec is modified.
- [ ] Issues are created only after owner approval of this decomposition.

## Execution waves

- **Wave 1:** T-071.
- **Wave 2:** T-072.
- **Wave 3:** T-073, T-074.
- **Wave 4:** T-075, T-076.
- **Wave 5:** T-077.

## Blocked by

- Spec 0017 owner approval for ticketing (received 2026-12-05).
- Source rights/content review and audience review remain separate gates before
  any source or unit is approved.
