# T-057 — Recover and govern the canonical link corpus

- **Milestone:** M3
- **Status:** Draft; owner approval required
- **Parent:** Proposed rollout under spec 0015
- **Depends on:** T-010, T-048
- **Spec:** [0015 — Corpus-Wide Content and Part Ontology Rollout](../spec/0015-corpus-wide-content-and-part-ontology-rollout.md); CORP-01..CORP-02, CORP-05..CORP-06, CORP-15..CORP-20, CORP-22

## Goal

Make every canonical link a traceable, reviewable supplemental source candidate
for downstream course creation and game suggestions, while preventing
unapproved or changed web content from becoming an unsupported curriculum
fact.

## Scope

- Re-inventory the canonical link corpus and attempt recovery for every link,
  recording failures as unavailable rather than dropping them.
- Preserve canonical URL, retrieval time, immutable content hash, rights state,
  approval state, and source role.
- Split fetched pages into meaningful source-located sections where possible.
- Deduplicate equivalent URLs/content without losing aliases or citation
  history.
- Candidate fetching and review preparation may proceed in parallel with T-055.
  Integration as content-ontology 1.1 units uses its audience and provenance
  contract when available.
- Keep unapproved content candidate-only. Require human source approval,
  rights/provenance checks, and relevance review before downstream eligibility.
- Crosswalk approved sections to sessions/outcomes only when T-055 provides
  evidence; allow approved unlinked sections as supplemental material without
  claiming curriculum alignment.
- Treat a changed content hash as a new snapshot and re-review affected claims
  and mappings.

## Acceptance

- [ ] Every canonical URL has a current inventory record and a fetch/recovery
  result; failures remain visible with a reason.
- [ ] Every fetched section retains its canonical source, snapshot hash,
  retrieval time, rights/approval state, and locator.
- [ ] Unapproved sections are excluded from child-facing, T-041, and eligible
  suggestion inputs.
- [ ] Approved supplemental sections may be used for general suggestions, but
  are not presented as session/outcome aligned without a supported crosswalk.
- [ ] Link authority remains supplemental and never silently overrides the
  Guide.
- [ ] Changed snapshots preserve old citations and trigger review of affected
  claims/mappings.
- [ ] Link/source coverage states and exclusions are reportable; no
  corpus-complete claim is made while sources are unavailable or unreviewed.
- [ ] Downstream skills preserve source locators and audience/approval
  constraints.
