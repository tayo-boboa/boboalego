# 0015 — Corpus-Wide Content and Part Ontology Rollout

- **Status:** Approved for ticketing; implementation is tracked by #60 and its child issues
- **Version:** 0.3
- **Date:** 2026-12-05
- **GitHub issue:** [#60](https://github.com/tayo-boboa/boboalego/issues/60)
- **Depends on:** 0002, 0003, 0004, 0010, 0011, 0013, 0014; T-010, T-040, T-044, T-048, T-053
- **Related:** T-052 / #57, T-054 / #59; T-041 / #41
- **Umbrella requirements:** FR-09, FR-10, FR-14, FR-20

## Problem Statement

From a course designer’s perspective, the ontology currently describes a
validated slice—Session 5 and Book 2 Bag 7—not the broader curriculum and build
corpus they need for course creation and game suggestions. Important material
is distributed across slides, team guides, notebooks, transcripts, text and
visual build instructions, and linked sources. Its authority, intended
audience, review state, and relationships are not yet consistently available
to downstream consumers.

As a result, a downstream skill may miss useful source context, treat
supplemental material as curriculum, infer why a part was selected, mistake
text-derived context for visual observation, or surface content that has not
been approved for its audience.

## Solution

Extend the existing content and part ontology contracts through a staged,
source-grounded rollout. Build an explicit source and unit inventory, preserve
authority and audience, connect content/build/visual units only with
reviewable evidence, and keep unsupported mappings or reasons explicitly
unknown.

Provide one public batch eligibility/release boundary for downstream course
creation and child-facing game suggestions. It returns eligible,
source-located records for the requested consumer and visible exclusions or
gaps. It does not replace existing loaders, retrieval ranking, or T-041 rules.

Keep T-052 bounded to its contract/query work and Bag 7 pilot. T-041 consumes
that pilot first; corpus-wide population proceeds as separate curriculum,
build/part, and link workstreams.

## User Stories

1. As a course designer, I want all in-scope sessions represented, so that I
   can create courses from the complete curriculum rather than one pilot.
2. As a course designer, I want each slide’s pedagogical intent and supported
   Guide outcome recorded, so that lesson plans reflect the curriculum.
3. As a coach, I want team guides and Team Resources included with their
   intended audience, so that planning guidance is available without being
   mistaken for learner-facing curriculum.
4. As a downstream skill, I want explicit source and unit audience labels, so
   that I do not infer child eligibility from a document title or source type.
5. As a learner, I want child-facing suggestions to use only approved,
   audience-eligible claims, so that unreviewed content is not presented as
   fact.
6. As a course designer, I want duplicate source files represented once with
   their aliases preserved, so that duplicated material does not appear to be
   independent evidence.
7. As a course designer, I want linked sources available as supplemental
   material after approval, so that useful extended content can inform course
   creation.
8. As a reviewer, I want each linked page divided into traceable sections, so
   that I can approve relevant content without approving an entire page by
   implication.
9. As a maintainer, I want changed linked pages stored as new snapshots, so
   that existing citations continue to identify the content originally
   reviewed.
10. As a course designer, I want approved supplemental material usable even
    when it has no session link, so that useful content is not discarded or
    falsely labelled curriculum-aligned.
11. As a part educator, I want a reusable part catalog kept distinct from
    contextual part occurrences, so that a part’s general properties are not
    confused with its role in one build step.
12. As a child, I want to learn what a part does in the actual build, so that I
    can understand the source-supported function of this occurrence.
13. As a coach, I want actual part use and installation facts attached to their
    source steps, so that build guidance can be checked against instructions.
14. As a child, I want to know why a particular part was selected only when
    the source or a reviewed explanation supports the reason, so that the
    assistant does not invent a purpose.
15. As a coach, I want reviewed explanations to cite the exact supporting
    steps and spans, so that multi-step reasoning can be audited.
16. As a learner, I want unresolved part identity kept separate from valid
    occurrence evidence, so that an unknown catalogue match does not erase
    what the instructions say.
17. As a coach, I want repeated parts grouped only when the source supports
    their shared count and action, so that quantities are not fabricated.
18. As a course designer, I want build steps linked to all evidenced sessions
    and outcomes, so that relevant curriculum connections can be found without
    forced alignment.
19. As a learner, I want a missing outcome or session link to remain explicit,
    so that mechanical steps are not assigned an unrelated lesson goal.
20. As a visual-content designer, I want visual units connected to matching
    build steps when both locators support the link, so that visual retrieval
    has precise instructional context.
21. As a learner, I want instruction-derived visual context distinguished
    from what was actually observed in an image, so that captions do not claim
    more than the visual evidence shows.
22. As a reviewer, I want conflicts between visual and textual sources kept
    visible, so that uncertain mappings are reviewed instead of silently
    reconciled.
23. As a course-authoring skill, I want approved primary and supplemental
    records with their authority visible, so that I can draft traceable course
    suggestions.
24. As a child-facing game-suggestion skill, I want approved claims filtered
    by audience and existing T-041 constraints, so that suggestions remain
    safe, inventory-bounded, age-appropriate, and non-evaluative.
25. As a downstream skill, I want each eligible record to retain its claim ID
    and source locator, so that generated suggestions can be traced to evidence.
26. As an operator, I want approved source batches releasable incrementally,
    so that completed sessions can be used without implying all sources are
    complete.
27. As a coach, I want coverage reports to distinguish covered, not applicable,
    unavailable, and needs-review content, so that gaps remain visible without
    forcing claims.
28. As a maintainer, I want unchanged source snapshots to produce deterministic
    records, so that rebuilding does not alter source evidence.

## Implementation Decisions

### Normative language

**MUST**, **MUST NOT**, **SHOULD**, and **MAY** are requirements for ingestion,
annotation, projection, and downstream agent/skill consumers.

### Source boundary and authority

Start from the tracked source manifest and canonical link inventory. Maintain an
explicit source registry that records source identity, content hash, source
kind, rights state, approval state, authority role, and canonical aliases.
Identical files are one source with multiple aliases, not separate evidence.
The Supporting-Material-Index duplicate of the multimedia-connections PDF is
the known example.

The initial in-scope source classes are:

| Source class | Authority/use |
|---|---|
| Team Session Guide | Curriculum authority for outcomes, session intent, and sequence |
| Session slide decks (intro and Sessions 1–10) | Instructional delivery; each slide uses the existing 0014 intent contract |
| Team/coach guides and designated Team Resources | Coach-facing guidance; not silently converted to student curriculum facts |
| Engineering Notebook | Student task and learner-work prompts |
| Facilitator-video transcripts | Spoken delivery, with source time locators |
| Text build instructions and typed build-step records | Build authority for part uses, actions, relations, and source-stated purposes |
| Scanned visual build instructions and other curriculum visuals | Visual evidence and context, with page/region/crop locators and review state |
| Designated supporting curriculum material | Supplemental source; its authority and intended audience are declared individually |
| Canonical linked sources | Supplemental candidates only; eligible for downstream use after source-level approval and relevance/rights review |

Do not treat every repository file as curriculum. A source must be in the
manifest or canonical-link inventory and explicitly assigned an in-scope role.
Source-specific authority remains visible; supplementary sources do not
silently override the Guide.

The known link-corpus baseline is 99 canonical links, 0 approved, and 8 fetch
failures. Re-inventory current state at implementation time; this baseline is
not a substitute for a fresh report.

### Data boundaries

### 4.1 Curriculum content

- Populate all in-scope first-party curriculum sessions and source units, not
  only Session 5.
- Reuse 0014's content-unit types, controlled intents, source roles, review
  states, and coverage statuses. Do not invent a parallel taxonomy.
- Extend the 0014 content contract additively to version 1.1 with machine-
  readable `audience` metadata on sources and units. Allowed values are
  `coach`, `learner`, and `mixed`. A source value is the default; a unit may
  override it only when evidence or review supports the distinction. If neither
  value is present, the effective audience is `unknown`.
- Load existing 1.0 records unchanged. Their audience is `unknown` unless
  explicitly reviewed; do not infer a learner audience from source type or
  title. Unknown- and coach-audience units are not eligible for child-facing
  use. `learner` and `mixed` do not by themselves approve a claim; normal
  source, claim, and review gates still apply.
- Slides receive the structured pedagogical intent required by 0014. Other
  unit types receive pedagogical, assistant, facilitation, and outcome links
  only when their source or an approved review supports those fields.
- Outcomes remain Guide-sourced. A unit with no evidenced outcome link remains
  explicitly unmapped/no-direct-outcome; proximity to a slide or session is
  insufficient.
- Team/coach material remains audience-labelled and coach-facing.

### 4.2 Part concepts and build occurrences

- Cover the reusable part catalog and the actual part occurrences in Book 1
  and Book 2 production build steps. Add other build sources when usable,
  source-located step records exist.
- Keep global `PartConcept`/`PartElement` properties separate from contextual
  `PartOccurrence`, `FunctionClaim`, and `PartSelectionRationale` records.
- Create an occurrence only for a part actually selected/used in a step;
  mentions, anchors, and spatial references alone do not establish use.
- Leave concept identity unresolved when mapping is uncertain. This does not
  invalidate occurrence-level source evidence.
- Record use/function and installation facts at their source step. Group
  repeated parts only when the source supports the shared action and count.
- Create a selection rationale only when the instruction states the purpose or
  a coach/content owner reviews a traceable explanation. A reviewed rationale
  MUST cite the exact supporting source spans/steps. Unsupported reasons remain
  absent or explicitly unknown; a general capability is not a selection reason.
- Only `source_stated` or reviewed claims may be surfaced to children or T-041.
  Derived claims require reviewed inputs and review before child-facing use.

### 4.3 Session/outcome crosswalks

- Crosswalk every in-scope content unit and build step to all relevant
  sessions/outcomes for which source or reviewed evidence exists.
- Links are evidence-bearing and may be many-to-many.
- Do not infer a link from matching words, nearby units, or book proximity.
- Keep unsupported or unresolved mappings explicit. A build step need not be
  forced into a session outcome.
- Occurrences inherit session use through their step; never attach session IDs
  to global part concepts.

### 4.4 Visual context

- Extend the content ontology additively with typed `visual_context_links`
  between a visual content unit and a source build step. Each link retains both
  unit/step IDs, the visual-unit locator, the build-step evidence locator,
  context kind, and review state. Context kinds distinguish
  `instruction_derived` from `visual_reviewed`.
- Link visual chunks/regions to source steps or content units only when the
  page, slide, region, crop, or other locator makes the match reviewable.
- Text-derived context MAY enrich an associated visual retrieval unit, but
  MUST be labelled as instruction-/text-derived and retain its own source
  locator. It MUST NOT be phrased as an observed visual fact without visual
  review.
- Preserve visual observation, instruction-derived context, and reviewed
  interpretation as distinct evidence.
- If visual and text evidence conflict, preserve both and mark the mapping or
  interpretation `needs_review`; do not reconcile silently.
- Any text/metadata projection into an existing visual retrieval unit MUST
  preserve its original ID, source fields, and evidence, and MUST NOT alter
  ranking or filters.
- Source images and source build instructions remain unchanged.

### 4.5 Linked and supplemental content

- Inventory and attempt recovery of every canonical link, including links not
  referenced by Session 5. Failed fetches remain visible as unavailable.
- Preserve immutable source snapshots with canonical URL, retrieval time,
  content hash, rights state, approval state, and source-located meaningful
  sections.
- Store link content as section-level units where possible, not one
  free-floating claim for an entire page.
- Unapproved link sections are candidate/review material only. They MUST NOT
  enter child-facing answers, T-041 use, or eligible suggestion context.
- Approved and relevant unlinked sections MAY inform general course/game
  suggestions as supplemental material, but MUST NOT be described as
  session-aligned without a supported crosswalk.
- A changed source creates a new snapshot. Re-review affected claims and links;
  keep old evidence attached to its original hash.

### Downstream agent/skill consumption contract

Downstream skills and generators MUST:

1. Consume normalized ontology/retrieval records, not use unreviewed source
   files as if they were approved facts.
2. Check source approval, rights, authority role, claim type, review state, and
   audience before using a record. If audience is `unknown`, do not use the
   record in child-facing output.
3. Preserve claim IDs and source locators in traceable outputs.
4. Keep Guide outcomes authoritative; label reviewed interpretation and
   supplemental material as such.
5. Treat missing rationale, unresolved identity, unavailable sources, and
   `needs_review` as gaps—not invitations to infer.
6. Keep course-authoring use distinct from child-facing game suggestions.
   Coach-facing course creation MAY use approved primary material and approved
   supplemental material with its role visible.
7. For child-facing game suggestions, use only approved source-stated or
   reviewed claims and retain T-041's existing inventory/material, age, time,
   safety, `Extra idea`, no-scoring, and co-creation constraints.
8. Never invent mechanics, learning outcomes, pedagogical intent, visual
   observations, part-selection reasons, or curriculum alignment.
9. Keep T-013 ranking, filtering, and retrieval behavior unchanged.

Extraction and model assistance MAY prepare candidates. Neither may approve
its own output. Coaches/content owners approve curriculum interpretations and
crosswalks; external links additionally require provenance, rights, relevance,
and source approval.

### Batch eligibility and release seam

The public consumer boundary accepts a normalized source batch, the loaded
content ontology and part vocabulary, and a consumer audience/use
(`course_authoring` or `child_game_suggestion`). It returns:

- eligible source-located records for that consumer;
- excluded records with stable reason codes, including unapproved source,
  disallowed/unknown audience, unsupported claim state, unresolved evidence,
  or missing crosswalk where one is required;
- explicit source/unit coverage states and provenance needed for review.

The boundary MUST enforce the decisions in this spec consistently across
content, build, visual-context, and linked-source records. Existing loaders
remain responsible for contract validation; the new seam composes their
validated records and applies consumer eligibility. The implementation may
choose its module/API name, but the externally observable behavior is stable.

Course-authoring may receive approved coach-facing and supplemental material
with its role labelled. Child game suggestions may receive only learner/mixed
audience records with approved source and claim states; coach-only and unknown
audience content is excluded. Both outputs preserve locators and explain
suppression.

### Coverage, release, and sequencing

- Maintain explicit inventories of sources, extracted units, build steps,
  occurrences, visual links, and crosswalks.
- Use 0014 coverage states (`covered`, `not_applicable`, `unavailable`,
  `needs_review`) with a reason and unit references where applicable.
- Completion means every in-scope source/unit is accounted for. It does **not**
  mean every unit has an outcome link, part rationale, concept mapping, or
  approved claim.
- Internal authored curriculum and build sources are the first broad-coverage
  milestone. Link recovery/review proceeds as a parallel candidate-source
  track.
- Release approved batches incrementally after that batch passes source
  inventory, locator, review, crosswalk, and consumer-policy checks. Do not
  imply corpus-wide completeness from a partial release.
- The pilot remains a validation fixture, not a coverage proxy for other
  sessions or books.

### Requirements and acceptance

| ID | Requirement / acceptance |
|---|---|
| CORP-01 | The source registry accounts for every in-scope source, hash, authority role, audience, rights/approval state, and canonical alias. |
| CORP-02 | Duplicate source files resolve to one canonical evidence source while retaining aliases. |
| CORP-03 | All in-scope curriculum slide decks and designated first-party content sources have explicit unit coverage and review state. |
| CORP-04 | Slides use 0014's required pedagogical intent; other content units receive only evidence-supported intent, outcome, and facilitation annotations. |
| CORP-05 | Team/coach sources remain coach-facing and do not silently become child-facing curriculum claims. |
| CORP-06 | Guide outcomes remain authoritative; source conflicts are retained and unresolved mappings are not silently reconciled. |
| CORP-07 | All in-scope text build instructions have a step/occurrence coverage report; only actually used parts become occurrences. |
| CORP-08 | Global part identity/properties remain distinct from step-specific occurrence, function, and rationale claims. |
| CORP-09 | Unresolved concept identity does not erase source-located occurrence, use, or installation facts. |
| CORP-10 | Rationale claims are created only from explicit source purpose or a coach/content-owner-reviewed explanation with exact evidence. Unsupported reasons remain absent/unknown. |
| CORP-11 | Repetition/count grouping is supported by the source; incidental mentions and anchors do not become selected occurrences. |
| CORP-12 | Step/session/outcome crosswalks are evidence-bearing, may be many-to-many, and leave unsupported links absent. |
| CORP-13 | Visual context links use stable locators and keep visual observations separate from text-derived context and reviewed interpretation. |
| CORP-14 | Visual/text conflicts and uncertain mappings remain `needs_review`; source media is never rewritten. |
| CORP-15 | Every canonical link is inventoried and recovery attempted; unavailable links and unapproved sections remain ineligible for downstream factual use. |
| CORP-16 | Link sections retain canonical URL, retrieval time, hash, rights/approval, and section locator; changed hashes trigger re-review without invalidating old citations. |
| CORP-17 | Approved unlinked supplemental sections may inform general suggestions but are not represented as session/outcome-aligned. |
| CORP-18 | Course-authoring and child-facing game-suggestion consumers enforce their distinct audience, approval, and evidence rules. |
| CORP-19 | Coverage reports account for all source units using explicit states; no requirement forces a rationale or outcome mapping for every unit. |
| CORP-20 | Approved batches can be released independently; reports never present partial annotation as complete-corpus coverage. |
| CORP-21 | T-013 ranking/filters and T-041 game/co-creation constraints remain unchanged. |
| CORP-22 | Rebuilds from unchanged source snapshots are deterministic, preserve provenance, and do not mutate source assets. |
| CORP-23 | Content ontology 1.1 adds explicit source/unit audience metadata (`coach`, `learner`, `mixed`) with source-default/unit-override semantics; 1.0 remains loadable with audience unknown unless reviewed, and unknown audience is ineligible for child-facing use. |
| CORP-24 | Typed visual-context links connect visual units to source build steps with both locators, context kind, review state, and exact evidence; the visual projection preserves original source fields and retrieval behavior. |

### Ticket decomposition

The approved work is tracked as child issues of #60. Existing work is reused:

- #53 / T-048 owns the additive ontology 1.1 contract and batch
  eligibility/release seam.
- #55 / T-050 Session 5 data and #59 / T-054 Bag 7 data are validation inputs,
  not duplicate work.
- #10 provides the existing link snapshot/approval process.
- #41 / T-041 consumes eligible records in the existing game flow.
- #52 / T-047 and #57 / T-052 remain unchanged as parent issues.

| Ticket | Workstream | Blocked by |
|---|---|---|
| T-055 / #62 | Intro and Sessions 1–3 content batches | #53 |
| T-056 / #65 | Book 1 build occurrences and visual context | #53 |
| T-057 / #61 | Canonical link candidate recovery and sectioning | None |
| T-058 / #63 | Sessions 4 and 6–7 content batches | #53 |
| T-059 / #64 | Sessions 8–10 content batches | #53 |
| T-060 / #66 | Book 2 build occurrences outside the Bag 7 pilot | #53 |
| T-061 / #67 | Approved link sections in course suggestions | #53, #61 |

T-041 / #41 also receives the batch-seam integration as an addition to its
existing acceptance criteria. No ticket changes T-013 ranking or expands
T-041's game rules.

### Open items before implementation

| Item | Owner/action |
|---|---|
| Confirm/assign reviewers for each first-party team/coach source | Owner/content owner |
| Review link rights, relevance, and source approval before eligibility | Owner/content owner |
| Produce a fresh canonical-link and source inventory at implementation start | Implementing ticket |

## Testing Decisions

- Test observable behavior at the single public batch eligibility/release
  boundary. Supply representative combinations of source authority, approval,
  audience, claim/review state, crosswalk, and visual context; assert eligible
  outputs and explicit suppression reasons.
- Keep contract compatibility tests at the public content-ontology and
  vocabulary loaders. Existing 1.0 content ontology records and 0.2 vocabulary
  seeds remain loadable without guessed audience, rationale, or session data.
- Test that an approved coach-facing batch is usable for course-authoring but
  not child game suggestions; that an unapproved link is excluded; and that an
  approved unlinked supplemental section is usable only with supplemental
  labeling.
- Test part occurrence/rationale behavior through public explanation and
  projection seams: actual-use boundaries, unresolved identity, exact
  evidence, unsupported-reason suppression, deterministic projection, and
  unchanged retrieval ranking/filtering.
- Test visual-context links through the batch boundary: both locators resolve,
  instruction-derived context is not emitted as visual observation, and
  conflicts remain `needs_review`.
- Test snapshot changes preserve old citations and prevent a changed snapshot
  from inheriting old approval without review.
- Good tests assert consumer-visible records, citations, release eligibility,
  and suppression reasons, not private parser helpers or internal class layout.
- Prior art includes the public content-ontology loader and Session 5
  cross-source tests; the part-vocabulary loader, `explain_part_selection`,
  Bag 7 pilot tests, and deterministic rationale projection tests; typed
  build-step record tests; and link snapshot/approval-queue tests.

## Out of Scope

- Replacing or silently migrating the 0013/0014 schemas.
- Inferring unsupported intent, selection rationale, outcome alignment, or
  visual meaning to reach a coverage percentage.
- Publishing unapproved links or review-pending claims to child-facing
  consumers.
- Changing source rights or approval policy.
- Changing T-013 ranking/filtering or adding part-specific ranking.
- Changing T-041 mechanics, materials, age, time, safety, scoring, or
  co-creation constraints.
- Rewriting source documents, build instructions, images, slides, or videos.
- Requiring RDF/OWL, a new runtime reasoner, or a new system of record.

## Further Notes

- This spec extends, but does not silently replace, approved contracts 0013 and
  0014. Content ontology 1.1 remains additive and content ontology 1.0 remains
  loadable.
- The source inventory currently includes 11 slide decks (intro plus Sessions
  1–10), text and scanned visual build guides, team/coach material, notebooks,
  and facilitator videos. Re-inventory at implementation time.
- The known link baseline is 99 canonical links, 0 approved, and 8 fetch
  failures; these counts require a fresh inventory before execution.
- A known duplicate supporting-material index and multimedia-connections PDF
  should resolve to one canonical evidence source with aliases preserved.
- T-055–T-061 are published under #60. Their blocker edges control when work
  can start.
- T-041 consumes the Bag 7 pilot under existing constraints; this rollout does
  not change its game rules or T-013 ranking/filtering.
- This spec does not bypass ticket blockers or source approval. No unapproved
  source or claim is eligible for downstream use.
