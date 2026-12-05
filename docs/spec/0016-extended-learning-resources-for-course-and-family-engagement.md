# 0016 — Extended Learning Resources for Course and Family Engagement

- **Status:** Approved for ticketing; implementation is gated by #68–#73 and source approval
- **Version:** 0.2
- **Date:** 2026-12-05
- **Research basis:** [`docs/research/2026-12-05-extended-learning-resources-spec-input.md`](../research/2026-12-05-extended-learning-resources-spec-input.md) and [`docs/research/2026-12-05-extended-learning-resources-evidence-register.json`](../research/2026-12-05-extended-learning-resources-evidence-register.json)
- **Depends on:** 0010 Curriculum Content; 0014 Curriculum Content Intent Ontology; 0015 Corpus-Wide Content and Part Ontology Rollout
- **Related:** T-041 / #41; T-048 / #53; T-061 / #67
- **Umbrella requirements:** FR-09, FR-10, FR-14, FR-20

## 1. Problem

The repository now contains 57 additional extended-learning resources spanning
mentor guidance, family engagement, Six Bricks activities, archived FIRST
guidebooks, games, worksheets, and templates. They may help improve facilitator
practice and offer optional learning activities, but they are not yet in the
tracked source manifest, their rights and approval are unknown, and the course
ontology has no explicit caregiver audience or suitable supplemental-source
kind.

Using these files without a source-grounded contract risks treating archived
season content as BIOGLOW curriculum, turning external developmental claims
into BIOGLOW outcomes, presenting an optional family activity as required, or
passing unreviewed mentor or game material into child-facing co-creation.

## 2. Goal and boundaries

Define how the extended resources may inform coach-facing course design,
optional learner activities, and voluntary family engagement while preserving
the Team Session Guide as curriculum authority and the current T-041 game
contract.

This spec does **not** authorize source ingestion, rights changes, child-facing
release, edits to the Guide/slides/Notebook, changes to T-041, or
implementation. Ticket publication is not source approval. All resource uses
remain candidates until the owner/content owner approves the source, audience,
interpretation, rights, and intended use.

## 3. User stories

1. As a course designer, I want to find mentor practices that help coaches
   listen, include, and support learner agency, so that facilitation improves
   without replacing the BIOGLOW Guide.
2. As a coach, I want optional activity candidates to identify their source,
   audience, materials, and unknowns, so that I can decide whether they fit my
   team and available time.
3. As a family member, I want family engagement to be a welcome option rather
   than a requirement, so that learners can participate fully when a caregiver
   is unavailable.
4. As a source reviewer, I want archived FIRST sessions and missions to retain
   their original context, so that comparative examples are not mistaken for
   current BIOGLOW curriculum.
5. As a curriculum reviewer, I want external learning-skill claims attributed
   to their source, so that they are not presented as BIOGLOW outcomes or
   guaranteed effects.
6. As a child-facing game designer, I want extended resources excluded unless
   separately approved and compatible with the existing T-041 rules, so that
   outside resources do not silently change the game.
7. As an ontology maintainer, I want caregiver/family audience and
   supplemental-resource modeling gaps made explicit, so that the loader does
   not mislabel these sources as `coach`, `learner`, or curriculum authority.
8. As an owner, I want every resource and meaningful unit accounted for with
   provenance and review status, so that partial review is not presented as
   approval or corpus completeness.

## 4. Implementation decisions

### 4.1 Source corpus and authority

The research baseline contains 57 files: 48 PDFs, 7 spreadsheets, and 2
PowerPoint decks. No byte-identical hashes were found within this folder, and
none of its current file hashes appear in `data/manifest.json`. Related-format
and content-overlap groups are recorded in the evidence register; they are not
deduplicated merely because their titles or content are similar.

Each resource and derived unit must retain:

- stable source ID and exact repository-relative path;
- immutable source hash and aliases, if later established;
- source format and appropriate locator (page, slide, sheet, card, session, or
  mission);
- source role, rights state, approval state, inferred/declared audience and
  audience confidence;
- source extraction method and visual-review status;
- explicit disposition and review state.

The Team Session Guide remains authoritative for BIOGLOW session outcomes,
sequence, and curriculum alignment. Extended resources are supplemental
candidates. Archived FIRST Team Meeting Guides, Engineering Notebooks, and
Robot Game Rulebooks preserve their own season/division intent and may be used
for comparison only. Similar wording or shared skill labels do not establish a
BIOGLOW crosswalk.

No source enters the approved manifest or downstream retrieval merely because
it is present under `docs/source/`. Owner review must establish provenance,
rights/permission, source role, audience, and intended use before ingestion or
release.

### 4.2 Meaningful units and semantic intent

Every file receives an inventory/disposition record. Semantic annotations use
meaningful units, not every PDF page or spreadsheet cell. Examples include:

- mentor practices/tips;
- family prompts and activity choices;
- named Six Bricks activities, cards, and skill/topic sections;
- archived session topics, meeting activities, and robot-game missions;
- puzzle/layout/template series with the variants and locators preserved;
- reference, answer-key, cover, and non-instructional units explicitly marked
  as reference-only or not applicable.

Use the 0014 semantic distinctions and controlled intent values where they fit.
For each applicable unit, retain:

- `what`: what the source activity or practice offers;
- `how`: how it engages or instructs its audience;
- `sequence_role`: its position in its own source sequence, when stated;
- learner and/or coach action;
- source audience and confidence;
- source evidence, locator, extraction method, and review state;
- source-stated skill claim separated from candidate interpretation;
- supported assistant request intents, only where the source supports them;
- candidate BIOGLOW application and alignment state, separately from source
  intent.

Use the existing pedagogical-intent taxonomy only when a controlled value
accurately describes the source unit. Leave intent absent/not applicable for
templates, answer keys, indexes, or other reference-only units rather than
inventing a new pedagogical taxonomy. Annotation is candidate work until
human-reviewed; `extracted` or candidate mappings are not equivalent to
`reviewed`.

The current research register lists 548 meaningful unit/series records plus 57
per-file group records. These counts are research-derived coverage indicators,
not an approved production ontology or a claim that every visual detail has
been interpreted. The research identifies 24 residual non-instructional pages
and incomplete visual review for 52 resources; these gaps remain visible.

### 4.3 Audience and source-kind contract gaps

Content ontology 1.1 supports `coach`, `learner`, and `mixed`. It does not have
a `caregiver` audience. Family-intended resources therefore remain
`unknown` for eligibility until the owner decides how to model caregiver
audience. They MUST NOT be relabeled `mixed` merely to make them eligible.
Family participation MUST remain optional.

The 1.1 source-kind taxonomy also lacks a clear value for the cross-format
extended-learning collection. This spec proposes an additive 1.2 contract
review that considers:

- audience value `caregiver` (or an owner-approved equivalent);
- a supplemental source kind for materials not accurately described as Guide,
  slides, notebook, transcript, build, link, or vision;
- source-default and reviewed unit-override semantics, retaining `unknown` for
  legacy or unreviewed records.

This is a proposal, not an approved schema migration. No caregiver-directed
content may be released until audience modeling and any consumer boundary are
approved. If the owner declines the additive value, family resources remain
unknown-audience and ineligible for audience-gated release.

### 4.4 Coach/facilitator practices

Facilitator and mentor practices are the first review priority. Candidate
practices may inform coach notes, facilitation prompts, reflection cues, and
inclusion options around existing BIOGLOW sessions. They do not replace the
Guide-grounded facilitation policy or silently become learner-facing facts.

Each adopted practice must cite its exact source unit, retain its intended
audience, and be reviewed for fit with BIOGLOW philosophy, age groups, and
existing session flow. Recommendations should preserve learner choice,
collaboration, and participation without assuming a diagnosis, communication
style, or required family support.

### 4.5 Optional learner activities and family engagement

Specific activities may be considered as optional supplemental course
content—not as core BIOGLOW outcomes—only after per-unit review of:

- source approval, rights, intended audience, and evidence;
- actual materials and compatibility with BIOGLOW team inventory;
- source-stated age/time requirements, or explicit unknown where absent;
- physical, sensory, language, accessibility, room, and supervision needs;
- whether the activity duplicates or conflicts with an existing BIOGLOW
  activity or source.

Six Bricks skill labels and claims (for example memory, perceptual, literacy,
numeracy, physical, and social-emotional skills) remain source-attributed design
lenses. They MUST NOT be presented as BIOGLOW learning outcomes or promised
effects without Guide evidence and coach/content-owner review.

Family engagement is a first-class design strand but MUST NOT be required for a
learner to complete a session or game. Caregiver-facing activities require an
approved caregiver audience model and explicit optional framing. Family
resources are not direct child-game inputs by default.

The family PowerPoint has text extraction but no visual review in the research
baseline. No image meaning, diagram interpretation, or visual instruction may
be asserted from its extracted text alone.

### 4.6 Archived and reference-only resources

Archived FIRST resources preserve the intent, sequence, and rules of their
original season/division. They may support comparative research, but they MUST
NOT:

- define BIOGLOW outcomes or session sequence;
- be labeled BIOGLOW-aligned based on keyword or topic similarity;
- introduce archived scoring, game, event, or materials rules into BIOGLOW;
- become child-facing without a separate approved relevance and audience
  review.

Sudoku grids/solutions, indexes, blank templates, posters, and forms receive
the appropriate reference or series intent. Correctness, difficulty, audience,
and classroom fit remain unknown until reviewed.

### 4.7 Course and T-041 consumption

Course-authoring tools may consider only approved, rights-permitted, reviewed
units, with their supplemental source role and audience visible. Any
Guide/outcome crosswalk requires direct evidence or human review and remains
absent/unknown otherwise.

T-041 remains bounded to its existing game flow. Extended resources MUST NOT be
sent to child-game suggestions by default. A specific unit may be proposed for
T-041 only after separate source, rights, audience, evidence, and learner
appropriateness review, and only if it preserves:

- inventory-only materials and the existing `Extra idea`/`extra` label;
- age, time, safety, and accessibility requirements;
- child choice, existing turn/co-creation constraints, and no-scoring/no
  progress-judgement rules;
- source citations and the distinction between BIOGLOW curriculum and
  supplemental material.

No new game mechanic, UI, assessment, scoring, family requirement, or runtime
resource lookup is authorized by this spec.

### 4.8 Pilot candidates and evaluation

Session 1 and Session 10 are candidate pilot contexts, not approved pilots:

- Session 1 may be reviewed for coach practices supporting team formation,
  discovery, and participation.
- Session 10 may be reviewed for voluntary family connection and presentation
  reflection.

Any approved pilot must retain the Guide sequence and identify its supplemental
status. Evaluate coach usability and observable learner participation and
reflection; do not score learners or judge progress. Family participation is
optional. Broader rollout requires owner/content-owner review of evidence,
audience, rights, accessibility, and any proposed Guide crosswalk.

## 5. Requirements and acceptance

| ID | Requirement / acceptance |
|---|---|
| ELR-01 | A source inventory accounts for all 57 in-scope files with exact path, hash, format, source role, audience/confidence, rights/approval state, disposition, and visual-review state. |
| ELR-02 | Related formats/content retain separate source identity and locators unless content-hash identity is proven; aliases and variant relationships remain explicit. |
| ELR-03 | Every file has a coverage/disposition record; every meaningful unit is represented or an explicit residual/not-applicable gap is reported. Partial annotation is never described as complete visual review. |
| ELR-04 | Meaningful-unit annotations reuse 0014 what/how/sequence/learner-action distinctions and controlled intents where valid; reference-only units do not receive invented intent. |
| ELR-05 | Source intent, source skill claims, extracted evidence, human interpretation, candidate BIOGLOW application, and reviewed BIOGLOW alignment remain distinct fields/states. |
| ELR-06 | Archived FIRST content remains comparative-only and has no BIOGLOW outcome/session link without direct evidence and coach/content-owner review. |
| ELR-07 | Coach/facilitator recommendations are coach-facing, source-located, and do not replace the Guide or existing facilitation policy. |
| ELR-08 | Optional activities are individually reviewed for rights, audience, actual inventory/materials, age/time, accessibility, and safety; unknowns remain explicit. |
| ELR-09 | Family engagement is first-class but optional; no caregiver participation is required to complete BIOGLOW content or a game. |
| ELR-10 | The caregiver audience and supplemental source-kind gaps are resolved by an approved additive ontology decision before family-source ingestion or release; absent approval, family audience remains unknown/ineligible. |
| ELR-11 | Six Bricks skill/development claims remain source-attributed and are not represented as BIOGLOW outcomes or promised effects without Guide/owner review. |
| ELR-12 | Course-authoring suggestions preserve source identity, locator, audience, rights/approval, review state, and supplemental labeling; curriculum alignment is asserted only when supported. |
| ELR-13 | Extended resources are excluded from T-041 child-game suggestions by default; any later candidate must pass the existing T-041 constraints without changing mechanics or scoring policy. |
| ELR-14 | Session 1 and Session 10 pilots remain candidates until approved; evaluation is formative and non-scoring, with family participation optional. |
| ELR-15 | Rebuilds of the resource inventory and annotations are deterministic and do not modify source files. |

## 6. Testing decisions

- Validate source and unit IDs, hashes, aliases, locators, audience values,
  rights/approval state, and meaningful-unit coverage at the public loaders.
- Test legacy ontology compatibility and any additive 1.2 audience/source-kind
  schema version before ingestion. Unknown audience remains ineligible for
  child-facing release.
- At the public batch-release seam, test course-authoring vs child-game gates
  for coach, learner, mixed, caregiver, unknown, unapproved, and
  needs-review records.
- Assert source locators, claims, audience, and supplemental labeling survive
  course-authoring release.
- Test that archived material, Six Bricks skill claims, and family activities
  do not become BIOGLOW outcomes or Guide-aligned content without reviewed
  evidence.
- Test optional activities with unknown inventory/materials, age/time, safety,
  accessibility, and family availability; unknowns must remain visible and
  must not be guessed.
- Verify T-041 receives no unapproved, caregiver-only, unknown-audience, or
  non-inventory material; existing mechanics and no-scoring constraints remain
  unchanged.
- Test deterministic inventory/annotation rebuilds without source mutation.

## 7. Approved ticket and issue mapping

Spec 0016 and this ticket breakdown were approved by the owner on 2026-12-05.
The rollout tickets are published as children of #68 / T-062, which is a child
of #60. Implementation is still gated by source approval, rights, audience, and
review states.

| Ticket | Workstream | Dependency / merge target |
|---|---|---|
| [T-062 / #68](https://github.com/tayo-boboa/boboalego/issues/68) | Extended-resource rollout parent and scope coordination | Child of #60 |
| [T-063 / #70](https://github.com/tayo-boboa/boboalego/issues/70) | Source inventory, provenance, rights, and approval states for the 57 files | Parent #68; owner gate for source approval |
| [T-064 / #69](https://github.com/tayo-boboa/boboalego/issues/69) | Additive content-ontology 1.2 audience/source-kind contract review | Parent #68; owner decisions on `caregiver` and `supplemental` |
| [T-065 / #71](https://github.com/tayo-boboa/boboalego/issues/71) | Coach/mentor semantic units and archived FIRST comparative material | Blocked by #70, #69 |
| [T-066 / #73](https://github.com/tayo-boboa/boboalego/issues/73) | Optional learner activity/Six Bricks semantic units and fit review | Blocked by #70, #69 |
| [T-067 / #72](https://github.com/tayo-boboa/boboalego/issues/72) | Family-engagement semantic units and optional-family design | Blocked by #70, #69 |

Use the existing Session Plan Generator #15 / T-015 as the course-authoring
integration point. Its approved amendment is recorded in
`docs/tickets/T-015-session-plan-generator.md`; #15 now depends on #70, #69, and
the applicable units from #71, #73, and #72. Do not create a duplicate
course-plan consumer issue.

Do not reopen or duplicate completed ontology, curriculum, or link issues:

- #53 / T-048 is the completed 1.1 contract baseline; T-064 / #69 is a new
  additive extension rather than a reopening.
- #61 / T-057 and #67 / T-061 cover canonical linked sources, not this local
  extended-resource folder.
- #62–#66 are completed first-party curriculum/build batches and remain
  unchanged.
- #41 / T-041 remains the existing build-fact game consumer. It is not expanded
  by this spec; any later candidate resource requires a separate approved scope
  change that preserves all current constraints.

Do not duplicate the completed 0014/0015 loader or release seams. T-064 may
extend them only through the approved schema ticket. No T-013 ranking or filter
changes are in scope.

## 8. Open items before implementation

| Item | Proposed default | Owner/reviewer |
|---|---|---|
| Rights/provenance and attribution for each selected source | No ingestion or reuse until verified | Owner |
| Caregiver audience value | Add `caregiver` additively; otherwise keep family units unknown | Owner/content-ontology reviewer |
| Supplemental source kind | Add an additive source kind rather than relabeling these materials as Guide or slides | Owner/content-ontology reviewer |
| Ticket decomposition and #15 merge | Approved 2026-12-05; published as #68–#73 and amended into #15 | Owner |
| Exact resource subset for pilot | Start with mentor tips, selected Workshop Cards, and voluntary family resources | Coach/content owner |
| Session 1/10 pilot | Treat both as candidates; approve only after explicit crosswalk and safety/accessibility review | Owner/coach |
| Visual review for family and B-Line decks | No visual claims until a renderer/reviewer is available | Owner/content owner |
| Activity fit | Verify inventory, age, time, safety, and accessibility for each activity | Coach/content owner |
| T-041 use | Exclude extended materials by default; review any specific candidate separately | Owner/T-041 reviewer |

## 9. Out of scope

- Rewriting the Guide, slides, Engineering Notebook, or source resources.
- Treating external/archived content as BIOGLOW curriculum authority.
- Automatic source approval, rights assignment, intent approval, or outcome
  crosswalk generation.
- Required family participation or a caregiver-facing runtime product.
- Importing Six Bricks claims as verified BIOGLOW developmental outcomes.
- Adding activities or materials to the BIOGLOW inventory without approval.
- Changing T-041 mechanics, UI, inventory constraints, age/time/safety rules,
  scoring, progress judgement, or co-creation flow.
- Changing T-013 ranking, filtering, or retrieval behavior.
- Production implementation or issue creation before owner approval.

## 10. Further notes

- This spec is grounded in the source register and dossier. Ticket publication
  does not approve any source, audience, semantic intent, rights state, or
  Guide alignment; those remain subject to the listed review gates.
- The research baseline found 57 files, 548 meaningful unit/series records,
  57 per-file grouping records, 24 residual non-instructional pages, and
  incomplete visual review for 52 resources. Counts should be revalidated at
  implementation start.
- Related files with no identical hash remain distinct sources. Do not merge
  activity cards, related formats, puzzle series, or archived guidebooks based
  on title similarity.
- T-041’s existing game constraints remain authoritative.
