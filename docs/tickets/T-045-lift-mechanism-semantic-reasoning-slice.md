# T-045 - Lift mechanism semantic reasoning slice

- **Milestone:** M3
- **Status:** In Progress (owner waived the dependency gate for the scoped lift fixture; #40/#44/#43 remain open)
- **GitHub issue:** [#45](https://github.com/tayo-boboa/boboalego/issues/45)
- **Parent:** T-040 / #40
- **Depends on:** T-040, T-044, T-043
- **Spec:** 0013; SPO-06..SPO-13, SPO-15
- **Estimate:** 1.5 days

## Goal

Prove the four-layer model—intrinsic description, capability, function-in-build, and idea use—on the Book 2 lift mechanism before scaling semantic reasoning to the full inventory.

## Scope

- Use the hand-curated, source-located Bag 7 `Lift Research Device` fixture plus Bag 8 colour-sensor endpoint until Book 2 parser/sub-build records are ready.
- Model 9 concepts, 13 occurrences, and the source-grounded chain: hub → motor → 12T gear → 20T gear → 8T gear → rack → scissor → platform; colour sensor → hub.
- Keep capabilities on concepts, occurrence attributes/function claims on occurrences, and suggestions in a separate `idea_starter` layer.
- Derive capability claims only through approved named rules; retain limitations and rule/input provenance.
- Answer the 12 golden Q&A cases from `docs/research/2026-12-04-thin-slice-lift-mechanism-spec-input.md`, including cautious substitution, inventory-bounded `Extra idea`, and ask-coach fallback.
- Use stored records only at runtime; no vision or web calls.

## Deliverables

- Lift semantic fixture and causal relation graph with source evidence
- Capability/function claim query and answer contract
- Golden Q&A tests for all 12 cases
- Deterministic fixture/rebuild and unknown/review-state tests

## Acceptance

- [x] SPO-06: every function-in-build claim is attached to an occurrence and cites its source step/span; no function is inferred from capability alone.
- [x] SPO-07: the full ordered lift causal chain and sensor-to-hub link are stored with source evidence per edge.
- [x] SPO-08: queries distinguish intrinsic description, capability, function-in-build, and idea use; results retain the matching claim type.
- [x] SPO-09: inherited from T-043's `select_part_image` tests; no T-045 answer path adds image variants.
- [x] SPO-10: substitution answers compare reviewed capabilities and limitations and never guarantee the model will work.
- [x] SPO-11: idea uses are inventory-bounded, carry `idea_starter`, display **Extra idea**, and are never presented as build facts.
- [x] SPO-12: unknown/unreviewed required evidence is suppressed and follows the ask-coach path.
- [x] SPO-13: the semantic runtime uses stored records only, with zero vision and web calls.
- [x] SPO-15: all 12 lift-slice golden questions pass with expected claim types, citations, limitations, labels, or refusal.
- [x] The fixture is deterministic and rebuildable; removing a required review state suppresses the dependent capability/function answer.

## Dependencies and status

- #40 provides typed build records, source locators, and sub-build-aware occurrence identity.
- #44 provides the vocabulary registry and approved affordance rules.
- #43 provides native image references where the fixture displays a part image.
- Keep this issue unready until #40 and #44 close or the owner waives the gate.

## Out of scope

- Full 277-part description completion or all five Book 2 sub-builds.
- Book 2 ingestion/parser repairs; the source-located fixture is replaced when #40 provides supported records.
- Dynamic Idea Lab UI or new game mechanics; #41 consumes approved semantic records.
- Guaranteed substitutions, physical build verification, or runtime vision/web lookup.

## References

- `docs/spec/0013-part-vocabulary-and-semantic-ontology.md`
- `docs/research/2026-12-04-thin-slice-lift-mechanism-spec-input.md`
- `docs/research/2026-12-04-part-vocabulary-and-ontology.md`
- `docs/research/2026-12-04-book2-text-instructions.md`

## TDD evidence

- 6 focused tests cover fixture loading/validation, the ordered hub-to-platform trace, all 12 golden answers, deterministic answers, reviewed-rule suppression, and deterministic fixture write.
- Full suite: 154 passed, 1 skipped, 15 subtests; Ruff and strict mypy clean.
- Fixture: 9 concepts, 13 occurrences, 8 causal edges, 9 reviewed test rules, 12 golden questions.
- The fixture rules are reviewed test data only. Production affordance rules remain `needs_review` until owner/coach approval; the answerer suppresses them.
- SPO-09 is inherited from T-043's selector tests; T-045 adds no image variant path. No runtime vision or web calls are made.
