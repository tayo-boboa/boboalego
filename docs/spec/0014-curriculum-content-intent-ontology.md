# 0014 — Curriculum Content Intent Ontology

- **Status:** Approved; implementation issue [#52](https://github.com/tayo-boboa/boboalego/issues/52)
- **Version:** 0.1
- **Date:** 2026-12-04
- **Depends on:** 0002, 0003, 0005, 0007, 0010, 0011, 0013; ADR-0010
- **Related:** T-013 (hybrid retrieval consumes this contract; it does not own ontology design)
- **Umbrella requirements:** FR-09, FR-10, FR-14, FR-19, FR-20

## Problem Statement

BIOGLOW’s curriculum is distributed across the Team Session Guide, slide decks, the Engineering Notebook, build instructions and records, facilitator-video transcripts, and approved external links. These sources carry different kinds of authority and evidence. The current content model can locate source chunks, but it does not consistently express what a slide is teaching, how it teaches it, where it sits in the session’s progression, what learners are expected to do, or how an image region contributes to a learning outcome.

Without a shared content ontology, the course-design and UI/UX work cannot reliably distinguish curriculum intent from assistant behavior, source facts from reviewed interpretations, or a full slide from a diagram/panel within that slide. Retrieval work risks encoding these decisions ad hoc.

## Solution

Define a versioned, machine-readable content ontology and validate it through a public JSON loader. Use the ontology to connect source-located content units to Guide-sourced session outcomes, structured pedagogical intent, sequence and pacing evidence, meaningful visual regions, and separately modeled assistant request intents.

The first populated vertical slice is Session 5, **Science Helpers**. It covers the full slide deck and its corresponding Guide material, the explicitly referenced Engineering Notebook activity, the session video transcript, relevant source-located build records, and approved related links. Deliver a JSON Schema, a populated Session 5 JSON instance, and a human-readable visual ontology schematic. Annotation beyond this pilot is staged and must not be represented as complete.

This is a prerequisite content contract for T-013, not an expansion of T-013’s hybrid-retrieval implementation scope.

## User Stories

1. As a course designer, I want every session’s learning outcomes represented from the Guide, so that plans and learning materials can be traced to the curriculum authority.
2. As a course designer, I want each slide to state its primary pedagogical intent, so that the purpose of every slide is explicit.
3. As a course designer, I want intent to record what is taught, how it is taught, the unit’s role in progression, and the learner action, so that a label alone does not flatten the teaching design.
4. As a course designer, I want slide-to-outcome links, so that I can see how the session’s delivery supports its intended learning.
5. As a course designer, I want sequence and transition relationships between content units, so that pacing and progression across slides are understandable.
6. As a course designer, I want source-stated durations separated from reviewed timing estimates, so that editorial estimates are not mistaken for curriculum facts.
7. As a course designer, I want the Team Session Guide’s philosophy, outcomes, and sequence distinguished from slide/video delivery, so that source authority remains clear.
8. As a learner, I want meaningful diagrams and slide panels connected to the learning outcome they support, so that visual emphasis reinforces the lesson rather than obscuring it.
9. As a UI/UX designer, I want stable IDs and normalized bounds for slide regions, so that the interface can highlight selected panels without modifying original media.
10. As a UI/UX designer, I want visual-region data separated from border styling and rendering, so that overlays can change without rewriting curriculum annotations.
11. As a course designer, I want decorative visuals distinguishable from instructional visuals, so that annotations do not invent messages for decoration.
12. As a curriculum reviewer, I want source-stated text distinguished from reviewed interpretations of slide or diagram meaning, so that inference is not represented as a source fact.
13. As a coach, I want unknown, ambiguous, and `needs_review` values preserved explicitly, so that the ontology never fills gaps by guessing.
14. As a learner, I want assistant request intents mapped separately from educator pedagogical intents, so that a request such as “explain” does not overwrite what the slide was designed to teach.
15. As a retrieval designer, I want content to advertise supported assistant request intents, so that future routing can use the ontology without conflating query behavior and curriculum design.
16. As a course designer, I want content units to retain their source-specific structure—document, page/slide, build step, transcript window, or link section—so that annotations can be checked in context.
17. As a curriculum reviewer, I want source conflicts recorded rather than silently reconciled, so that differences between the Guide, delivery materials, and supplemental sources remain visible.
18. As a product designer, I want FIRST Vision to inform course-level intent, so that the learning experience reflects the program’s purpose without forcing a Vision tag onto every slide.
19. As an AI product reviewer, I want the selected EDUCAUSE principles attached to relevant assistant/data flows and safeguards, so that governance decisions can be reviewed where they apply.
20. As an AI product reviewer, I want the ontology to track only the agreed principles—autonomy, beneficence, transparency/explainability, accountability, and privacy/data protection—so that it does not imply adoption of unselected principles.
21. As an implementer, I want a JSON loader to reject malformed IDs, unresolved references, invalid controlled values, and out-of-bounds visual regions, so that invalid ontology data cannot silently reach downstream systems.
22. As a retrieval implementer, I want T-013 to consume the versioned content contract, so that retrieval remains focused on ranking and filtering rather than inventing curriculum semantics.
23. As a course owner, I want Session 5 exercised across source types before broad annotation, so that the model is validated against real cross-source relationships.
24. As a course owner, I want the pilot’s exact coverage and review state documented, so that a single-session pilot is not mistaken for full-curriculum annotation.

## Implementation Decisions

### 1. Source authority and alignment

The ontology records provenance and role; it does not replace, rewrite, or merge the sources.

| Source | Ontology role |
|---|---|
| Team Session Guide | Curriculum authority for session outcomes, philosophy, and intended sequence |
| Session slides | Instructional delivery; every slide receives a primary pedagogical intent |
| Facilitator-video transcript | Spoken delivery and explanation, linked to the applicable session and source time range |
| Engineering Notebook | Student task prompts and learner-produced work prompts |
| Build instructions and build records | Authority for source-located parts, actions, and build steps; curriculum outcome links require evidence |
| Approved link snapshots | Supplemental evidence only; approval and rights state remain authoritative |
| FIRST Vision | Program-level north star that informs course intent; not a mandatory per-slide classification |

Use the official FIRST Vision as the program-level purpose: transforming culture so science and technology are celebrated and young people dream of becoming science and technology leaders. The Guide helps express the FIRST philosophy in the course’s session goals and progression. Preserve each source’s own statements and provenance. When sources disagree, store a conflict or unresolved mapping; do not silently let delivery content override the Guide.

Map Guide-sourced learning outcomes to slides and meaningful visual regions where supported. A slide that has no direct outcome relationship (for example, a purely administrative transition) must carry an explicit reviewed `no_direct_outcome` state and rationale rather than an invented mapping.

### 2. Content units and relationships

The ontology supports source-appropriate units:

- document/source record;
- page or slide;
- build step;
- transcript segment or contiguous transcript window;
- approved link section;
- slide panel/region;
- optional diagram or image region nested within a panel.

Use stable IDs and explicit parent/child references. The visual hierarchy is `slide → panel/region → optional diagram/image`. A slide may have no child regions when it is not meaningfully segmented. A two-section or four-quadrant slide may be represented as two or four regions. If a region contains multiple images, annotate the region as one unit by default; split images only when they convey distinct instructional meaning or require separate highlighting.

The high-level ontology relationship is:

```mermaid
flowchart TD
    Vision[FIRST Vision] --> Purpose[Course-level purpose]
    Guide[Team Session Guide] --> Session[Session]
    Purpose --> Session
    Session --> Outcome[Guide-sourced learning outcome]
    Session --> Units[Source-located content units]
    Slides[Slides] --> Units
    Notebook[Engineering Notebook] --> Units
    Transcript[Video transcript] --> Units
    Build[Build records] --> Units
    Links[Approved link snapshots] --> Units
    Units --> Intent[Pedagogical intent: what / how / sequence / learner action]
    Units --> OutcomeLink[Outcome relationship or explicit no-direct-outcome]
    Units --> Assistant[Supported assistant request intents]
    Units --> Facilitation[Facilitation moves]
    Stance[Guide-grounded facilitator stance] --> Facilitation
    Units --> Evidence[Source locator, provenance, review state]
    Units --> Region[Optional panel / visual region]
    Region --> Diagram[Optional meaningful diagram or image]
    Region --> Geometry[Normalized overlay geometry]
    Governance[Assistant feature or data flow] --> Principles[Five selected governance principles]
```

The UI consumes region geometry to render a separate overlay; it does not write borders into source media.

Every slide has exactly one primary pedagogical-intent value and may have zero or more secondary values. Each pedagogical intent record separately carries:

- **what** the unit teaches, retaining source terms and linking to one or more Guide-sourced outcomes where supported;
- **how** it teaches, with a source-grounded or explicitly reviewed description of the instructional approach;
- **sequence role**, plus source order and explicit preceding/following or transition relationships where known;
- **learner action**, describing what the learner is asked or expected to do.

The controlled primary/secondary pedagogical-intent values are:

`orient_recall`, `define_explain`, `prompt_discussion`, `demonstrate`, `build_code`, `practice_apply`, `design_create`, `reflect_share`, and `logistics_safety_cleanup`.

The intent value is not a substitute for the structured fields above. Retain source wording where available; do not invent objectives or learner actions.

### 3. Pacing and sequence

Represent explicit source timing with its source locator and evidence state. Store any estimated timing in a separate reviewed editorial field, with reviewer and rationale. Never serialize an estimate as a source-stated duration.

Sequence data preserves source order and may link units with a transition note or reviewed relationship. When pacing or transition intent is not stated and has not been reviewed, leave it unknown or `needs_review`; do not infer timing from slide count or transcript length.

### 4. Visual interpretation and overlay data

Create a child visual unit only when a panel, diagram, or image carries a distinct pedagogical meaning or requires independent highlighting. A meaningful visual unit records:

- stable region ID and parent slide/region ID;
- visual role, such as process, example, map, callout, or finished result;
- reviewed description of what the visual communicates;
- source locator, including page/slide and bounding box or crop reference;
- explicit links to relevant session learning outcomes;
- evidence and review state.

Decorative visuals may be marked `decorative` with no invented visual message. A diagram interpretation is a reviewed interpretation, not a source-stated fact unless the source itself states that meaning.

Store bounds normalized to the source slide coordinate space with origin at the top-left and values in the inclusive range 0–1. Bounds must have positive width and height and remain within the slide. The UI may render a border or other overlay from this geometry, but styling/rendering is not ontology data. Preserve and display original source media unchanged.

### 5. Separate pedagogical and assistant intent

Pedagogical intent describes the educator’s instructional purpose. Assistant request intent describes the kinds of learner requests a content unit can support. They are separate fields and may have a many-to-many mapping.

The initial assistant request-intent vocabulary is:

`explain`, `locate`, `guide_procedure`, `summarize`, `prompt_reflection`, `brainstorm`, and `compare`.

Assistant request intents are routing metadata, not content facts, learner goals, or replacements for T-014’s runtime intent classifier.

### 5.1 Facilitation approach

The assistant adopts the Guide’s facilitator stance rather than acting as an answer-giver. The Team Session Guide defines the coach’s role as guiding and supporting the team while letting children take ownership of their learning, asking open-ended questions, providing tools or resources when needed, encouraging collaboration and turn-taking, modeling and celebrating Core Values, stepping in only when needed, and encouraging sharing and reflection (Guide pp4, 9).

Model facilitation separately from pedagogical intent and assistant request intent:

- a program-level `facilitation` policy with `stance: facilitator`, controlled `moves`, controlled `avoid` behaviors, Guide evidence, and review state;
- optional per-unit `facilitation_moves` selecting the moves appropriate to that content.

Controlled facilitation moves:

`ask_open_ended_question`, `guide_not_tell`, `let_team_lead`, `provide_resources_when_needed`, `encourage_collaboration`, `model_core_values`, `celebrate_progress`, `keep_team_focused`, `step_in_when_needed`, `prompt_reflection`, `encourage_sharing`.

Avoid behaviors: `give_answer`, `take_over`, `solve_for_child`.

Facilitation data guides assistant behavior; it is not a curriculum fact. Content without a selected move stays absent rather than being guessed.

### 6. Ethical governance mapping

Track only these EDUCAUSE AI Ethical Guidelines principles:

- autonomy;
- beneficence;
- transparency/explainability;
- accountability;
- privacy/data protection.

Treat the EDUCAUSE guidelines as adapted design guidance, not FIRST policy or curriculum authority. Attach principle mappings to relevant assistant features, data flows, or review decisions—not to every slide. Each mapping records the concern, safeguard, owner/reviewer, and review state. Do not add justice, nondiscrimination/fairness, or risk/benefit assessment as tracked categories in this ontology version.

### 7. Evidence, uncertainty, and rights

Every source-derived or reviewed annotation retains source identity/hash and a source locator appropriate to the source: page/slide and text span or bbox, build step, transcript time range, or link section. Record whether a value is source-stated, extracted, or reviewed; keep review state explicit.

Unknown, ambiguous, unsupported, or unavailable values remain `unknown`, `unresolved`, `uncategorized`, or `needs_review` as appropriate. Do not replace them with guessed labels. Supplemental link content is eligible only when its existing approval and rights gates permit use. The ontology does not grant new rights or approval.

### 8. Versioned JSON contract and public seam

Deliver a versioned JSON Schema and JSON data format. Use a single public loader/validator, `load_content_ontology(path)`, as the first implementation seam. It parses and validates the JSON contract and returns a usable ontology graph or a descriptive validation failure.

The loader must reject:

- missing or duplicate stable IDs;
- dangling source, parent, outcome, sequence, and evidence references;
- missing primary intent on any slide;
- invalid controlled taxonomy values or malformed review/evidence states;
- invalid source locators or malformed timestamps where applicable;
- visual bounds outside `[0, 1]`, zero/negative dimensions, or regions without valid parentage;
- classified or reviewed interpretations without required provenance.

Validation is deterministic and has no network side effects. Keep JSON as the source artifact; do not require an RDF/OWL runtime or reasoner. Coverage reporting and programmatic schematic rendering are separate follow-on capabilities and are not required seams for the first implementation slice.

### 9. Session 5 pilot and deliverables

Populate a cross-source pilot for Session 5, **Science Helpers**, containing:

- the complete Session 5 slide deck, with a primary pedagogical intent on every slide;
- corresponding Guide outcome, philosophy, and sequence material;
- the Engineering Notebook activity explicitly referenced for this session;
- the Session 5 facilitator-video transcript with time-based locators;
- relevant source-located build records, if this session uses them;
- related approved link snapshots only.

The pilot includes the source registry, stable unit IDs, evidence locators, relationships, and explicit coverage/review states. If a source type has no relevant item, record that fact rather than fabricating a unit. Do not include unapproved link snapshots as eligible supplemental content.

Top-level `coverage` entries declare each source kind’s status—`covered`, `not_applicable`, `unavailable`, or `needs_review`—with a reason and optional unit references. A source kind with no approved or applicable content (for example, no approved related links) is recorded as `unavailable`/`not_applicable` instead of being omitted or filled with unapproved material.

The first specification implementation produces:

1. the versioned JSON Schema;
2. the populated Session 5 ontology JSON;
3. a human-readable visual schematic of the ontology and region hierarchy;
4. loader validation tests and pilot validation.

The schematic is a design artifact for course and UI/UX discussions. A deterministic renderer/API for generating it is follow-on work.

## Testing Decisions

- Test observable behavior through `load_content_ontology(path)`, not private parsing or validation helpers.
- A good test proves that valid JSON loads into a usable graph and invalid external input fails with a useful, stable validation error; it does not couple to internal class layout.
- Test missing/duplicate IDs, dangling references, absent slide intent, invalid controlled values, invalid provenance/review states, malformed source locators, and out-of-bounds/degenerate visual geometry.
- Validate the Session 5 JSON against the same public loader used for consumer data. Assert complete slide coverage, Guide outcome linkage or explicit no-direct-outcome state, valid source locators, and separate source-stated versus reviewed annotations.
- Test that a pedagogical intent and assistant request intent can coexist without one overwriting or satisfying the other.
- Test that a source-stated duration and a reviewed estimate remain distinguishable.
- Test that child regions resolve to the right parent and outcome, preserve normalized geometry, and do not alter or duplicate source image data.
- Test governance mappings against the five selected principles and reject unselected principle IDs.
- Prior art: T-012’s ingestion QA tests exercise public gate behavior and atomic publish; T-040 build-record tests validate source-located records and explicit uncertainty; T-044/T-045 tests separate typed semantic claims and review state; T-010/T-011 fixtures provide link-approval and transcript-locator examples.

## Acceptance Criteria

| ID | Criterion |
|---|---|
| CIO-01 | A versioned JSON Schema defines source records, content units, outcomes, pedagogical intent, assistant request intent, evidence, review state, visual regions, and governance mappings |
| CIO-02 | The schema preserves source-specific authority and provenance; source conflicts are explicit rather than silently resolved |
| CIO-03 | Every slide in the Session 5 deck has exactly one primary pedagogical-intent value and the required structured intent fields |
| CIO-04 | Every Session 5 slide links to one or more Guide-sourced outcomes or carries an explicit reviewed `no_direct_outcome` state with rationale |
| CIO-05 | Sequence and pacing distinguish source-stated information from reviewed editorial estimates; unknowns remain explicit |
| CIO-06 | Meaningful visual regions support stable IDs, parent relationships, visual role/message, evidence, outcome links, and normalized bounds in `[0, 1]` |
| CIO-07 | Decorative visuals can be represented without an invented message; source media is not modified by overlay metadata |
| CIO-08 | Pedagogical intent and assistant request intent are separate controlled fields and may coexist on a unit |
| CIO-09 | Governance mappings accept only the five selected principles and retain concern, safeguard, reviewer/owner, and review state |
| CIO-10 | `load_content_ontology(path)` accepts the valid Session 5 JSON and rejects missing/duplicate IDs, dangling references, invalid taxonomies, missing slide intent, invalid provenance, and invalid region bounds |
| CIO-11 | The Session 5 pilot covers the full deck and the corresponding Guide, referenced Notebook task, video transcript, relevant build records, and approved related links, while declaring unavailable/non-applicable sources explicitly |
| CIO-12 | Unknown, ambiguous, unapproved, or unreviewed content is not promoted to a supported fact or silently included as approved supplemental material |
| CIO-13 | A human-readable visual ontology schematic documents source relationships, unit hierarchy, intent layers, and the slide-region-overlay distinction |
| CIO-14 | T-013 remains scoped to hybrid retrieval and consumes this versioned contract rather than defining curriculum ontology |
| CIO-15 | The ontology records a Guide-grounded facilitator stance with controlled moves and avoid behaviors, plus optional per-unit facilitation moves, kept separate from pedagogical intent and assistant request intent |
| CIO-16 | The pilot declares source coverage explicitly, recording unavailable or non-applicable sources (such as unapproved links) with a reason and excluding them from eligible units |

## Out of Scope

- Implementing hybrid retrieval, RRF ranking, runtime query classification, or T-014 intent routing.
- Annotating every session or every source item beyond the Session 5 pilot.
- Replacing the existing part vocabulary/semantic ontology or build-step schema.
- Inferring learning outcomes, pedagogical intent, diagram meaning, or timing without source evidence or review.
- Changing source rights, approval, visibility, or ingestion policy.
- Modifying source slide/PDF/image/video assets.
- UI border style, overlay interaction design, or a production UI implementation.
- A programmatic schematic renderer or content coverage-reporting API in the first implementation slice.
- RDF/OWL export, ontology reasoners, or a new database/system of record.
- Applying EDUCAUSE principles as FIRST policy or mapping the principles to every curriculum unit.

## Further Notes

- The Team Session Guide is the curriculum authority; `GLOSSARY.md` uses **Guide** for this source.
- The expected inventory includes 11 slide decks (intro plus Sessions 1–10), 152 slides, a 32-page Guide, a 32-page Engineering Notebook, 11 facilitator videos with 509 transcript segments, and approved link snapshots. These are source-inventory counts, not a claim that every item is already annotated or approved.
- T-013 is GitHub issue #13, **Hybrid retrieval with RRF**. This ontology is a separate prerequisite and must not change that issue’s retrieval scope.
- The FIRST Vision is cited as program context. EDUCAUSE’s 2025 AI Ethical Guidelines are higher-education guidance adapted for design review; they are not represented as FIRST requirements.
