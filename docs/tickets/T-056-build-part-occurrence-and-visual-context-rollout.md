# T-056 — Expand build-part occurrence coverage and visual context

- **Milestone:** M3
- **Status:** Draft; owner approval required
- **Parent:** Proposed rollout under spec 0015
- **Depends on:** T-040, T-044, T-053, T-055
- **Spec:** [0015 — Corpus-Wide Content and Part Ontology Rollout](../spec/0015-corpus-wide-content-and-part-ontology-rollout.md); CORP-07..CORP-14, CORP-19..CORP-24

## Goal

Extend source-grounded part and build-step knowledge from the Bag 7 pilot to
production build instructions, while linking reliable text/step evidence to
visual build chunks without conflating instruction-derived context and visual
observation.

## Scope

- Inventory Book 1 and Book 2 text build steps and the paired scanned visual
  build guides. Add other build sources when typed, source-located step records
  are available.
- Populate reusable part concepts and contextual occurrences as separate
  layers; leave uncertain concept identity unresolved.
- Record actual part uses, function-in-build, actions, relations, and
  installation facts at their source steps.
- Add rationales only for explicit source purposes or coach/content-owner-
  reviewed explanations tied to exact evidence. Keep unsupported reasons
  absent/unknown.
- Crosswalk build steps to relevant sessions/outcomes using T-055 records only
  where evidence supports the connection.
- Populate typed visual-context links from visual content units to build steps,
  using the additive 0014 v1.1 contract delivered by T-055.
- Add instruction-derived context to associated visual chunks when page,
  step, region, or crop locators permit review. Preserve distinct source and
  review state. Project context deterministically without changing retrieval
  ranking or filters.

## Acceptance

- [ ] Every in-scope build source and step has an explicit coverage state and
  stable source locator.
- [ ] Occurrences represent parts actually used, not incidental mentions,
  anchors, or spatial references.
- [ ] Repeated quantities are grouped only when source evidence supports the
  count and shared action.
- [ ] Global concepts, contextual occurrences, function claims, and selection
  rationales remain distinct; unresolved identity does not erase occurrence
  evidence.
- [ ] Every emitted rationale is explicit source-stated or coach/content-owner
  reviewed and has an exact supporting span/step locator.
- [ ] Installation answers retain source-located actions and relations; no
  generalized step-free tips are added.
- [ ] Text-derived visual context is explicitly labelled and is not phrased as
  image observation without visual review.
- [ ] Each visual-context link resolves to a visual unit and source build step,
  and retains the visual-unit locator, build-step evidence locator, context
  kind, and review state.
- [ ] Visual projection preserves original chunk IDs/source fields and does
  not change T-013 ranking or filters.
- [ ] Uncertain text/visual matches and conflicts remain `needs_review`.
- [ ] Approved claims project deterministically through existing build-step
  retrieval units; unsupported claims stay suppressed and T-013 ranking stays
  unchanged.
- [ ] Step/session/outcome links are evidence-bearing; no session tags are
  added to global part concepts.
