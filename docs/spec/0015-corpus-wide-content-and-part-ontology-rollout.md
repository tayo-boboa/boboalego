# 0015 — Corpus-Wide Content and Part Ontology Rollout

- **Status:** Draft; owner approval required before ticket activation
- **Version:** 0.2
- **Date:** 2026-12-05
- **Depends on:** 0002, 0003, 0004, 0010, 0011, 0013, 0014; T-010, T-040, T-044, T-048, T-053
- **Related:** T-052 / #57, T-054 / #59; T-041 / #41
- **Umbrella requirements:** FR-09, FR-10, FR-14, FR-20

## 1. Purpose

Specs 0013 and 0014 define the part-semantic and curriculum-content contracts.
Their populated data is currently a thin slice: Session 5 content and the Book 2
Bag 7 Lift Research Device. This rollout extends those contracts across the
declared BIOGLOW curriculum, build-instruction, visual, team-support, and
supplemental-link corpus.

The rollout makes reviewed, source-located records usable by downstream course
creation and game-suggestion work. It does not widen T-013's retrieval/ranking
scope or change T-041's existing game/co-creation constraints.

T-052 remains bounded by its approved contract/query work and Bag 7 pilot.
T-041 consumes that pilot under its existing constraints. Corpus-wide
annotation is separate follow-on work, divided into curriculum-content,
build/part, and external-link tracks.

## 2. Normative language

**MUST**, **MUST NOT**, **SHOULD**, and **MAY** are requirements for ingestion,
annotation, projection, and downstream agent/skill consumers.

## 3. Source boundary and authority

Start from `data/manifest.json` and the canonical link inventory. Maintain an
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

## 4. Data boundaries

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

## 5. Downstream agent/skill consumption contract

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

## 6. Coverage, release, and sequencing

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

## 7. Requirements and acceptance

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

## 8. Proposed ticket decomposition

These are draft local tickets only; create GitHub issues after owner approval.

T-055 owns the additive audience/schema seam; T-056 owns populated
visual-to-build-step context links and their deterministic visual projection.

| Draft | Workstream | Depends on |
|---|---|---|
| T-055 | Extend the content contract to 1.1 and expand first-party curriculum ontology coverage, audience labels, and session/outcome crosswalks | T-048, T-049, T-050, T-051 |
| T-056 | Expand build-part catalog/occurrence coverage and typed text-to-visual build context | T-040, T-044, T-053, T-055 |
| T-057 | Recover, snapshot, section, review, and govern the canonical link corpus | T-010, T-048; link-to-session alignment uses T-055 outcomes |

T-041 consumes the Bag 7 pilot as already planned. It is not a dependency that
blocks source inventory or candidate preparation. No draft ticket expands
T-013's retrieval scope.

## 9. Open items before implementation

| Item | Owner/action |
|---|---|
| Approve this rollout spec and the proposed ticket decomposition | Owner |
| Confirm/assign reviewers for each first-party team/coach source | Owner/content owner |
| Review link rights, relevance, and source approval before eligibility | Owner/content owner |
| Produce a fresh canonical-link and source inventory at implementation start | Implementing ticket |

## 10. Out of scope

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
