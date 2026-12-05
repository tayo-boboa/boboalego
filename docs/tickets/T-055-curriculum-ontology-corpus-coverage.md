# T-055 — Expand first-party curriculum ontology coverage

- **Milestone:** M3
- **Status:** Draft; owner approval required
- **Parent:** Proposed rollout under spec 0015
- **Depends on:** T-048, T-049, T-050, T-051
- **Spec:** [0015 — Corpus-Wide Content and Part Ontology Rollout](../spec/0015-corpus-wide-content-and-part-ontology-rollout.md); CORP-01..CORP-06, CORP-12, CORP-19..CORP-20, CORP-23

## Goal

Extend the approved 0014 content ontology from the Session 5 pilot to all
in-scope first-party curriculum sessions and content units, including Team and
coach-facing sources, while retaining source authority, audience, evidence,
and explicit coverage gaps.

## Scope

- Inventory the Guide, intro and Sessions 1–10 slide decks, notebook,
  facilitator transcripts, Team/coach guides, and designated supporting
  curriculum sources.
- Deduplicate identical files by content hash while retaining canonical
  aliases.
- Populate all in-scope sessions, Guide outcomes, slide units, and relevant
  cross-source units using the existing 0014 schema and taxonomies.
- Extend the content ontology additively to version 1.1 with source- and
  unit-level audience values (`coach`, `learner`, `mixed`): source value is the
  default and reviewed unit values may override it. Preserve 1.0 loading;
  legacy records without audience remain `unknown` and are not child-facing
  eligible.
- Give each slide the existing required primary pedagogical intent. Annotate
  other unit types only where evidence or review supports the field.
- Crosswalk content units to Guide outcomes when supported; retain explicit
  gaps and conflicts.
- Keep Team/coach material audience-labelled and separate from child-facing
  curriculum facts.
- Produce source/unit coverage suitable for incremental, per-session release.

## Acceptance

- [ ] Every in-scope first-party source is inventoried with hash, source role,
  audience, rights/approval state, aliases, and coverage state.
- [ ] The version 1.1 schema and loader validate audience values at source and
  unit level; source defaults, explicit reviewed unit overrides, and unknown
  fallback are deterministic.
- [ ] Existing 1.0 ontology records continue to load without inferred audience;
  unknown-audience units are excluded from child-facing use.
- [ ] Every slide in each in-scope deck has the required 0014 pedagogical intent
  and a supported outcome relationship or explicit no-direct-outcome state.
- [ ] Other source units have only evidence-supported annotations and retain
  stable locators and review states.
- [ ] Team/coach material remains coach-facing.
- [ ] Source conflicts and unsupported mappings remain visible; no outcome is
  inferred from proximity.
- [ ] Duplicate sources do not produce duplicate evidence units.
- [ ] Each releasable session batch passes loader, locator, provenance,
  crosswalk, and audience-policy tests.
- [ ] Coverage distinguishes covered, not applicable, unavailable, and needs
  review; partial coverage is not labelled corpus-complete.
- [ ] T-013 ranking/filtering and T-041 constraints are unchanged.
