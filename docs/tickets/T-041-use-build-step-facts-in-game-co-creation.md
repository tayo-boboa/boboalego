# T-041 — Use build-step facts in game co-creation

- **Milestone:** M5
- **Status:** Todo
- **GitHub issue:** [#41](https://github.com/tayo-boboa/boboalego/issues/41)
- **Parent:** T-024 / [#24](https://github.com/tayo-boboa/boboalego/issues/24)
- **Depends on:** T-022, T-013, T-040, T-048, T-073, T-075, T-077
- **Spec:** 0011 BKS-05..BKS-09; 0013 SPO-23, SPO-27; 0015 CORP-18,
  CORP-21; 0014A; 0015A
- **Related:** T-056/T-060 build ontologies; T-063/T-068/T-069 archive
  evidence; T-079 Session 5 complementary pilot; T-080 shared supplemental
  registry references
- **Content design:** [`docs/design/t041-game-co-creation-content-plan.md`](../design/t041-game-co-creation-content-plan.md)
- **Estimate:** TBD

## Goal

Ground the existing game co-creation flow in stored, source-located build-step
facts and approved part-selection rationale from the content ontology 1.3
artifacts. This is a data-consumption change only: it adds no game mechanics,
UI, scoring, assessment, or runtime vision.

The session-by-session content direction is documented in the linked design
plan. It contains ten candidate co-create flows and up to three coach-led lab
extensions. It is design content, not approval or a release payload; the T-041
acceptance criteria below remain authoritative.

## New content-ontology integration

T-041 must consume the current content contract rather than an older ad-hoc
shape:

- Load build content through the public `load_content_ontology(path)` seam.
  The build ontology artifacts (currently 1.1, forward-compatible with 1.3)
  provide typed `build_step` units, part/action/relation facts, source locators,
  and `visual_context_links`.
- Use the public `release_content_batch(ontology, consumer="child_game_suggestion")`
  seam for child-facing eligibility. Only eligible records may reach a game
  choice or prompt; every exclusion must retain its stable reason code.
- Preserve source evidence: page, step, chunk, source hash, and review state
  remain attached to every surfaced fact.
- Use a `PartSelectionRationale` only when its claim is `source_stated` or
  coach-reviewed. `derived`, `needs_review`, `unknown`, and `unresolved` reasons
  follow the existing ask-coach/omit path.
- Content ontology 1.3 audience, material, time, age, safety, source-use,
  delivery-lane, and game-profile fields are descriptive. They do not relax
  T-041's inventory-only, no-score, ≤20-minute, age-adjusted, child-choice
  rules.
- `supplemental_registry_refs` are metadata pointers only. T-041 must not load,
  inline, or surface the complementary registry's semantic units, page
  annotations, or regions. All six complementary source families remain
  excluded from `child_game_suggestion` by default.
- Visual regions and page annotations are not a licence to add new game
  mechanics. Any use of a visual region is limited to existing prompt/locate
  behavior already supported by the game flow.
- Existing 1.0–1.3 build/content records remain loadable. This ticket must not
  change T-013 ranking/filtering or the content-ontology loader contract.

## Scope

- Connect the existing co-creation flow to 1.3 build-step/part records and
  approved rationale.
- Add deterministic data-backed choices and factual prompts where records
  exist.
- Preserve the existing game flow: one question at a time, 2–3 choices, 3–5
  turns, inventory-only materials, session/Core Value alignment, 20-minute
  limit, age adjustment, save/WIP rules, and `extra` labeling.
- Suppress unsupported or ambiguous facts; keep them explicit rather than
  guessing.
- Keep runtime vision disabled and optional text generation separately visible
  and costed.
- Add regression coverage for 1.3 eligibility, rationale review states,
  supplemental-source exclusion, and legacy 1.0–1.2 compatibility.

## Content-design plan

The linked design draft defines one interactive co-create flow for each of
Sessions 1–10 and three optional lab candidates (Sessions 1, 5, and 6). It uses
the Guide outcomes and source locators, with four bounded turns, Sprout/Builder
variants, optional voice as an adapter, and no score or competition.

The lab candidates are **not release-ready**: available media is limited to
source-page/step references; native part-image files are absent in the current
workspace and the 277 inventory elements have no reviewed build-concept links.
Their part identities/image assets remain unresolved. Complementary/extended
sources are coach-only references, not child-facing content. T-041 must keep
the existing T-075 eligibility and inventory gates.

## Out of scope

- New game mechanics, UI, scoring, rankings, assessment, or progress
  judgement.
- Runtime vision, web access, or model calls for build facts.
- Using complementary or extended-learning records without separate approval
  and T-041 eligibility review.
- Inferring a crosswalk between a build step and a Guide outcome.
- Changing T-013 ranking/filtering or the source/manifest contracts.

## Acceptance criteria

- [ ] Build-related choices and factual prompts use retrieved, approved records
  for part, action, bag, page, step, or sequence queries when available.
- [ ] Factual prompts and answer keys retain a source record and page/step
  locator; unsupported or ambiguous facts are omitted or presented as unknown,
  not guessed.
- [ ] The game flow makes zero runtime vision-model calls. Any optional
  text-generation usage is independently visible/costed.
- [ ] Co-creation retains one question at a time, 2–3 choices, 3–5 turns,
  inventory-only materials, session/Core Value alignment, the 20-minute limit,
  age adjustment, save/WIP rules, and `extra` labeling for invented variations.
- [ ] No score, ranking, assessment, or child progress judgement is introduced.
- [ ] Deterministic/cached supported activities can run without a runtime model
  call; novel text generation is not represented as zero-cost.
- [ ] When an existing build-related game choice or factual prompt has an
  approved `PartSelectionRationale`, the co-creation flow may use its
  source-grounded reason and supported feature, preserving the occurrence,
  step, and evidence locator.
- [ ] Only `source_stated` or coach-reviewed rationale is child-facing;
  `derived`/`needs_review`, unknown, and unresolved claims are suppressed or
  follow the existing ask-coach path.
- [ ] Installation help continues to cite source-located step actions and
  relations; no generic unsupported installation tips or new game mechanics are
  added.
- [ ] The `child_game_suggestion` release seam returns only eligible 1.3
  records and emits explicit exclusions; no complementary-source unit enters
  T-041.
- [ ] `supplemental_registry_refs` and page/region annotations do not change
  T-041 behavior, mechanics, materials, age, time, safety, or scoring.
- [ ] Content ontology 1.0–1.3 build records still load and do not regress;
  T-013 ranking/filtering is unchanged.
- [ ] Tests cover approved vs suppressed rationale, source locators, missing
  evidence, supplemental exclusion, legacy compatibility, and deterministic
  cached activity behavior.
- [ ] Full suite, Ruff, and strict mypy pass.

## Blocked by

- T-022 / [#22](https://github.com/tayo-boboa/boboalego/issues/22) Ask/voice
  interaction prerequisite.
- T-013 / [#13](https://github.com/tayo-boboa/boboalego/issues/13) hybrid
  retrieval.
- T-040 / [#40](https://github.com/tayo-boboa/boboalego/issues/40) schema-first
  build-step records.
- T-073 / [#77](https://github.com/tayo-boboa/boboalego/issues/77) content
  ontology 1.3.
- T-075 / [#83](https://github.com/tayo-boboa/boboalego/issues/83) release seam.
- T-077 / [#81](https://github.com/tayo-boboa/boboalego/issues/81) coverage and
  determinism.
