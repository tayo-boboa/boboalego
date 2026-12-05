# T-052 — Part-selection rationale and session-linked build use

- **Milestone:** M3
- **Status:** Done (contract and consumer seam; game-flow integration stays in T-041 / #41)
- **GitHub issue:** [#57](https://github.com/tayo-boboa/boboalego/issues/57)
- **Spec:** [0013 — Part Vocabulary and Semantic Ontology](../spec/0013-part-vocabulary-and-semantic-ontology.md), version 0.2 addendum; SPO-17..SPO-27
- **Depends on:** T-040, T-044, T-045 (existing typed build, registry, and lift-slice work)
- **Blocks:** T-013 hybrid retrieval
- **Estimate:** TBD

## What to build

Let a child or coach ask why a particular part occurrence is used in a build step, what supported feature makes it suitable, and which curriculum session/outcome the step supports. Keep this selection rationale distinct from a part's general capability and its function-in-build. Preserve source evidence, uncertainty, and installation instructions at their original build steps.

## Acceptance criteria

- [x] A `PartSelectionRationale` is a distinct, evidence-bearing claim linked to a contextual part occurrence and build step.
- [x] Rationale claims reference supported attributes/capabilities/function claims when available; unresolved part concepts do not erase source-located evidence.
- [x] Incidental part mentions and anchors do not receive invented selection reasons; repeated quantities are grouped only when the source supports it.
- [x] Build-step-to-session links retain evidence; occurrences inherit session use through their step; no session tag is added to a global part concept.
- [x] Existing version 0.2 vocabulary seeds remain loadable; version 0.3 accepts the additive rationale and session-link collections.
- [x] Bag 7 lift rationale and session links use production source evidence; the T-045 fixture is test reference only.
- [x] Only source-stated or coach-reviewed claims are surfaced to children and T-041; unknown, derived-unreviewed, and needs-review claims are suppressed.
- [x] A deterministic text/metadata projection exposes approved claims through the existing build-step retrieval path without changing T-013 ranking or filters.
- [x] T-041 can consume the approved records through the public batch seam without new game mechanics or changed co-creation constraints. Actual game-flow integration remains tracked in T-041 / #41.

## Progress

The versioned contract (T-053 / #58), the consumer query layer, and the Bag 7 retrieval projection (T-054 / #59) are implemented.

- `explain_part_selection(registry, occurrence_id)` returns approved rationale, referenced function claims, inherited session IDs, and source evidence.
- It suppresses `unknown`, `unresolved`, `needs_review`, `unverified`, and derived-unreviewed claims, reporting each suppression with a reason.
- Unresolved concept identity does not suppress occurrence-level source evidence; a capability alone never becomes a reason.
- `project_selection_rationales(registry, chunks)` projects approved Bag 7 rationale text and metadata into the existing build-step retrieval units without changing ranking or filters.
- `release_content_batch(..., consumer="child_game_suggestion", vocabulary=registry)` now withholds rationales and function claims when their occurrence is not eligible, so T-041 cannot receive a reason for an unusable part.
- Bag 7 evidence includes source-supported repeated grouping: the four green 1L pins share one occurrence and one rationale because the source names the four-hole action.
- Actual T-041 game-flow integration remains tracked in T-041 / #41; no new mechanics or constraint changes were added here.

## Blocked by

- T-040 — Schema-first build-step records.
- T-044 — Part vocabulary registry and semantic profiles.
- T-045 — Lift mechanism semantic reasoning slice.
