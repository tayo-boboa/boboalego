# 0018 — Ten-Session Course Outline Foundation

- **Status:** Approved for agent implementation
- **Version:** 0.1
- **Date:** 2026-12-05
- **GitHub issue:** [#102](https://github.com/tayo-boboa/boboalego/issues/102)
- **Depends on:** 0010, 0011, 0012, 0013, 0014, 0015, 0016, 0017, 0017A, 0017B; ADR-0006, ADR-0008, ADR-0009
- **Related:** T-041, T-052, T-073, T-078; proposed decomposition T-083–T-093
- **Scope:** Program intro and Sessions 1–10. Session 6 is the worked example that exposed the gap pattern; it is not the target.
- **Input evidence:** `docs/research/2026-12-05-sessions-outline-spec-input.md`

## Problem Statement

From a course designer's perspective, the content ontology describes validated slices — Session 5 and Book 2 Bag 7 — not the ten-session program they need to review and run. A unit reaches a session only through its outcomes. Build and image units have no outcomes, so they cannot be reached from a session at all. Activities are not modeled: the slides clearly contain "Activity 1 Tasks", "Activity 2 Tasks", and "Challenge Tasks", but no activity units exist. Only twelve Bag-7 steps are linked to Session 5, and every build chunk in the index has an empty session. Images are extracted but carry only OCR text, with no part IDs, crops, or diagram type. The status file reports a fraction of the live index, and supplemental rights are unresolved.

As a result, an agent asked to facilitate a session cannot reliably answer "what does Activity 2 build", "which image shows the sensor attached", or "which parts does step 5.2 use" without inventing an answer or refusing everything. A course designer cannot trust the outline to be complete, and cannot trust the vector store to be authoritative. The foundation is structurally incomplete, not cosmetically incomplete.

## Solution

Extend the existing content ontology additively to schema 1.4 so that the full ten-session program is represented and reachable:

- add an explicit `session_id` to units;
- add first-class `activity` units with slide and notebook locators;
- record required visuals as full `diagram`/`region` units;
- add an explicit `topic_alignment` edge between activities and build steps;
- encode the step-level build-to-session map from the Guide;
- extract deck and supplementary images locally;
- project all of it into the existing retrieval index, with status derived from the database;
- generate a human-readable Markdown outline per session, with citations, from the ontology.

The ontology remains the source of truth. The index remains a derived projection. No fact may live only in the vector store. The agent operates under a bounded-inference contract: it answers only from encoded units and chunks, cites IDs on every claim, selects among encoded `topic_alignment` candidates with confidence, and says "not in the sources" when the data is absent.

Rights and review stay gated. Content review may advance a record to `reviewed`; `rights_status` stays `pending` unless separately cleared with evidence. Nothing is released or redistributed.

## User Stories

1. As a course designer, I want every session to have an explicit session edge, so that I can traverse from a session to all of its content without relying on outcomes alone.
2. As a course designer, I want activity units with slide and notebook locators, so that the outline reflects what is actually delivered in each session.
3. As a course designer, I want required builds and related builds distinguished, so that open prototyping is not misrepresented as a guided build.
4. As a course designer, I want a step-level build-to-session map, so that I know exactly which build steps belong to which session.
5. As a course designer, I want every required visual recorded with what it shows and which parts it contains, so that the outline can point to the right image.
6. As a course designer, I want part-to-image links with confidence and review state, so that I can trust part references.
7. As a course designer, I want an explicit learning arc per session, so that the sequence of activities is visible at a glance.
8. As a course designer, I want a generated Markdown outline per session, so that I can review the course without reading raw ontology.
9. As a course designer, I want every outline section to cite unit IDs, so that I can trace a claim back to its evidence.
10. As a course designer, I want the twelve-session scope-sequence recorded as an alternate track, so that the ten-session program remains primary.
11. As a facilitator, I want to ask "what does Activity 2 build" and get the exact step IDs, so that I can prepare the right pieces.
12. As a facilitator, I want to ask "which image shows the sensor attached" and get the diagram unit, so that I can show the right visual.
13. As a facilitator, I want to ask "which parts does step 5.2 use" and get part labels and images, so that I can pre-sort pieces.
14. As a facilitator, I want the agent to say "not in the sources" when data is absent, so that I am never given an invented answer.
15. As a facilitator, I want the agent to show candidate alignments with confidence when more than one exists, so that I can choose.
16. As a facilitator, I want Session 6 open prototyping to show related builds without claiming they are required, so that I run the activity correctly.
17. As a facilitator, I want the Guide-versus-slide discrepancy over Bags 9–13 versus 9–12 flagged, so that I know it is unresolved.
18. As an AI agent, I want the ontology to be the source of truth, so that I never depend on vector-only facts.
19. As an AI agent, I want typed diagram and region records in the index, so that I can retrieve visuals, not just OCR text.
20. As an AI agent, I want build chunks to carry a session, so that session filters work.
21. As an AI agent, I want exact-ID golden tests, so that regressions are caught before they reach a session.
22. As an AI agent, I want a negative test per session, so that refusal behavior is enforced.
23. As a content reviewer, I want per-record review evidence with reviewer, date, scope, and statement, so that I can review at the right granularity.
24. As a content reviewer, I want no bulk "approve all" path, so that each claim is accountable.
25. As a content reviewer, I want review state and rights state separated, so that reviewing content does not accidentally approve release.
26. As a rights owner, I want XLR rights to stay pending and redistribution blocked, so that no unlicensed content is released.
27. As a rights owner, I want ELR review state to remain `needs_review` until reviewed, so that approval is explicit and evidenced.
28. As a build author, I want the Bag-7 coverage reason corrected, so that coverage reports are accurate.
29. As a build author, I want visual step gaps and OCR-flagged pages recorded, so that missing grounding is visible rather than hidden.
30. As an implementer, I want the schema change to be additive, so that schema 1.3 files remain loadable.
31. As an implementer, I want the index status derived from the database, so that stale status files are impossible.
32. As an implementer, I want continuous integration to fail on status divergence, so that drift is caught immediately.
33. As an implementer, I want the hardcoded `session=None` removed, so that build chunks get the correct session from the map.
34. As an implementer, I want deck image extraction to handle SVG, EMF, and WDP, so that image-bearing slides are not silently dropped.
35. As an implementer, I want unextractable supplementary sources recorded, so that gaps are explicit rather than hidden.
36. As a program owner, I want the outline generated and never hand-edited, so that it cannot drift from the ontology.
37. As a program owner, I want Session 5's schema 1.0 and 1.3 split reconciled, so that the pilot is consistent with the corpus.
38. As a program owner, I want the ten-session program to remain primary, so that the alternate track does not silently replace it.
39. As a team, I want the outline to reflect the real activity sequence, so that the session runs as designed.
40. As a reviewer, I want acceptance to run per session in continuous integration, so that the whole program is covered, not just Session 6.

## Implementation Decisions

### Normative language

- **MUST** and **MUST NOT** state requirements.
- **SHOULD** states a strong recommendation unless evidence justifies otherwise.
- **MAY** states an option.

### 1. Additive schema 1.4

The content ontology schema MUST move from 1.3 to 1.4 additively. Existing 1.3 documents MUST remain loadable without guessed session, activity, alignment, or visual data. New fields are optional at the schema level but required by the acceptance rules for in-scope records.

### 2. Session edge

- `ContentUnit` MUST gain an explicit `session_id`.
- `session_id` is nullable only for genuinely sessionless or supplemental units, and the record MUST carry an explicit reason.
- The loader MUST validate that `session_id` is consistent with the sessions named by the unit's `outcome_ids`. A mismatch is a validation error, not a silent override.
- Build and image units MUST be reachable from a session through `session_id`, not only through outcomes.

### 3. Activity units

A first-class `activity` unit type MUST exist. One canonical activity unit represents one task, with multiple locators rather than duplicate slide and notebook units.

An activity unit carries:

- `activity_id`, `session_id`;
- `source_locators` (at least one slide locator and, where present, the matching Engineering Notebook page locator);
- `title`, `sequence`;
- ordered `tasks`, each with its own locator;
- `outcome_ids`;
- `required_build_steps`, which MAY be empty;
- `related_build_steps`, labelled *related, not required*;
- `required_visual_ids`;
- `topic_alignment`;
- `review_state` and `rights_status`.

One canonical activity per slide "Activity N Tasks" block and per "Challenge Tasks" block. Activities MUST NOT be invented where the slide and notebook do not support them.

### 4. Visual records

Every required visual MUST be a full `diagram` or `region` unit, not a caption-only record. A caption-only record forces inference.

A visual record carries:

- `visual_id`, `session_id`, `activity_id`, and either a `step_id` or a `slide_id`;
- `what_it_shows` in plain language;
- `diagram_type`;
- `part_ids` and `part_labels`;
- `source_page`, `bbox`, `crop_path`;
- `learning_goal_link` (an `outcome_id`);
- `rights_status` and `review_state`;
- per-record review evidence: reviewer, date, scope, statement.

### 5. Topic alignment

`topic_alignment` MUST be an explicit edge, not a query-time guess. The edge connects an activity to a build sub-build or step and carries evidence (source, page, span), confidence between zero and one, and review state.

The join is by activity topic plus text or visual evidence, **not** by bag number. Raw bag strings MUST be preserved as-is. The Guide-versus-slide discrepancy (Bags 9–13 versus 9–12) MUST be flagged, not silently resolved.

### 6. Part-to-image links

A part-to-image link connects a part element to a visual or part-image asset. It carries the join keys (step ID, part label, visual callout), confidence, review state, and reviewer.

Links are generated as candidates and confirmed by human review. For the first version, only parts used in in-scope steps require links. The remaining part inventory stays explicitly queued, not silently omitted.

### 7. Session arc

Each session MUST carry an explicit ordered learning arc derived from `pedagogical_intent.sequence_role` (for example: orient, explore, build, code, share). The arc lets the agent reason about where an activity sits without re-deriving order from slide numbers.

### 8. Build-to-session map

The step-level build-to-session map from the Guide (the "Sessions at a Glance" page and the build/bag table) MUST be encoded with evidence:

- Tree builds to Session 1;
- Animal builds to Session 2;
- the lift build to Session 5;
- the research device build to Session 6;
- open prototyping to Sessions 6–7.

This map MUST be the single source that sets the session on build chunks. The hardcoded `session=None` in build ingestion MUST be removed. Where the Guide and slides disagree, both values are retained and the conflict is flagged.

### 9. Image extraction

- Deck images MUST be extracted for the intro and all ten sessions, including raster formats and SVG, EMF, and WDP.
- A host renderer is acceptable where the deck library cannot decode a format. A documented precedent already exists for the Session 7 pack.
- Supplementary images MUST be extracted where an activity needs them.
- Sources that cannot be extracted MUST be recorded with an explicit `not_extracted` state and a reason. Extraction is local-only; extraction is not redistribution.

### 10. Index projection and derived status

The retrieval index MUST remain a derived projection of the ontology.

- Build chunks MUST carry the session from the build-to-session map.
- Diagram and region units MUST be projected as typed records, not OCR-only text.
- `data/status/index.json` MUST be derived from the live database, not hand-maintained.
- Continuous integration MUST fail when the status file and the database diverge.
- No fact may exist only in the vector store. A rebuild from unchanged source snapshots MUST be deterministic.

### 11. Generated outline

- The human-readable outline MUST be generated by a script from the ontology.
- Output is one Markdown file per session plus an index.
- Every section MUST cite unit IDs.
- Generated files MUST NOT be hand-edited; regeneration is the only update path.
- The outline is internal only. It is not a UI and not a release artifact.

### 12. Bounded-inference contract

The agent MUST:

- answer only from encoded units and chunks;
- cite unit or chunk IDs on every claim;
- when multiple `topic_alignment` candidates exist, show the candidate and confidence and let the user choose;
- when nothing matches, say "not in the sources" and cite the nearest unit.

The agent MUST NOT invent an alignment, a part, a visual, or a step. Session 6 Activity 1 is the canonical refusal case: `required_build_steps` is empty and related builds are labelled *related, not required*.

### 13. Rights and review

- Content review MAY set `review_state` to `reviewed`.
- `rights_status` MUST stay `pending` unless separately cleared with evidence.
- Review evidence MUST be per record: reviewer, date, scope, statement. No bulk "approve all".
- XLR supplemental content stays `pending`, redistribution `not_allowed`, adaptation `permission_required`.
- ELR supplemental content stays `rights_state=approved`, `approval_state=approved_for_processing`, `review_state=needs_review` until reviewed.
- No public, course, family, or child-facing release and no image redistribution is authorized by this spec.

### 14. Scope and discrepancies

- The ten-session program is primary.
- The twelve-session `scope-sequence` is recorded as an alternate track and MUST NOT silently replace the primary program.
- The Bag-9–13 versus Bag-9–12 discrepancy is recorded, not inferred away.
- The Book 2 Bag-7 coverage reason MUST be corrected from "12 records" to the actual 41 Bag-7 `build_step` units.
- The Session 5 split across schema 1.0 and 1.3 MUST be reconciled into one consistent record set.

### 15. Requirements and acceptance

| ID | Requirement / acceptance |
|---|---|
| OUT-01 | Schema 1.4 is additive; schema 1.3 documents remain loadable without guessed data. |
| OUT-02 | Every in-scope unit has a `session_id` or an explicit sessionless reason. |
| OUT-03 | `session_id` is consistent with the unit's outcome sessions; mismatches fail validation. |
| OUT-04 | Every slide "Activity N Tasks" and "Challenge Tasks" block has one canonical activity unit with slide and, where present, notebook locators. |
| OUT-05 | Activities carry ordered tasks, outcome IDs, required and related build steps, required visuals, topic alignment, review state, and rights state. |
| OUT-06 | Open prototyping may have `required_build_steps` empty; related builds are labelled *related, not required*. |
| OUT-07 | Every required visual has a full diagram or region record with what it shows, parts, locator, crop, and review evidence. |
| OUT-08 | Topic alignment joins by topic and evidence, not bag number; raw bags are preserved and the discrepancy is flagged. |
| OUT-09 | Part-to-image links are candidate-generated with join keys, confidence, and review state; only in-scope parts are required for the first version. |
| OUT-10 | Each session has an explicit ordered learning arc from `sequence_role`. |
| OUT-11 | The step-level build-to-session map is encoded with evidence and is the single source of the session on build chunks; no hardcoded `session=None` remains. |
| OUT-12 | Deck images are extracted for the intro and all ten sessions, including SVG, EMF, and WDP. |
| OUT-13 | Supplementary images needed by an activity are extracted; unextractable sources carry an explicit `not_extracted` state and reason. |
| OUT-14 | The index projects diagram and region units, build chunks carry session, status is derived from the database, and continuous integration fails on divergence. |
| OUT-15 | A generated Markdown outline exists per session plus an index, cites unit IDs, and is never hand-edited. |
| OUT-16 | Each session has a golden set of five to eight exact-ID questions and a negative test, run in continuous integration. |
| OUT-17 | The agent cites IDs, selects among encoded candidates, and refuses when data is absent. |
| OUT-18 | Content review may reach `reviewed`; `rights_status` stays `pending`; release stays blocked. |
| OUT-19 | Review evidence is per record with reviewer, date, scope, and statement; no bulk approval. |
| OUT-20 | The ten-session program is primary; the twelve-session track is recorded as alternate. |
| OUT-21 | The Book 2 Bag-7 coverage reason is corrected from 12 to 41. |
| OUT-22 | The Session 5 schema 1.0 and 1.3 split is reconciled. |
| OUT-23 | No fact exists only in the vector store. |

## Testing Decisions

### Seams

Testing uses three seams: one new, two existing.

1. **Acceptance harness (new, highest seam).** One end-to-end test module loads the schema-1.4 ontology, builds the retrieval index from it, runs each session's golden set through the public retrieval seam, asserts exact unit and chunk IDs, runs the negative question and asserts refusal, generates the session outline, and asserts that every section carries citations. This is the seam that proves the feature from the user's point of view.
2. **Ontology load and validation (existing seam).** The public content-ontology loader validates session consistency, activity locators, complete visual records, resolvable topic-alignment targets, and the session arc. This localizes schema failures without rebuilding the index.
3. **Index projection (existing seam).** The public index build and retrieval seam proves that build chunks carry session, diagram and region units are projected, and the status file matches the live database. This localizes projection failures without running the full acceptance set.

### What makes a good test

- Tests assert observable behavior: exact IDs, citations, refusal, derived status, and release eligibility.
- Tests do not assert private parser helpers or internal class layout.
- Golden questions use the real encoded data and expect exact IDs, not fuzzy text.
- Negative questions assert refusal, not a nearest-guess answer.
- A test that passes because the answer is absent from the index is not sufficient; the expected record must be present and retrievable.

### Modules tested

- The content-ontology loader and its schema validation.
- The index builder and the public retrieval seam.
- The build-to-session map and build-chunk session projection.
- The outline generator, through its generated Markdown output.
- The review-evidence application path, through public review state and rights state.

### Prior art

- The content-ontology 1.3 loader tests and per-session ontology tests.
- The index and retrieval tests, including deterministic rebuild and filter behavior.
- The Session 5 visual-region and part-matching tests.
- The supplementary review-evidence and release-seam tests.

### Session 6 worked example (golden set)

1. Two Session 6 outcomes resolve to `outcome-6-1` and `outcome-6-2`.
2. What Activity 1 asks resolves to the Session 6 Activity 1 unit with `required_build_steps` empty.
3. What Activity 2 builds, in order, resolves to the thirteen Bag 8 step chunk IDs.
4. Which image shows the sensor attached resolves to the `p017-step07.1` and `p017-step07.2` diagram units.
5. Parts used in step 5.2 resolve to part labels and their part-image links.
6. The base model the frame attaches to resolves to the Lift Research Device (Bag 7), labelled *related, not required*.
7. Jobs discussed resolve to wildlife biologist and conservation scientist.
8. **Negative:** "What are the steps to build the tree in Session 6?" resolves to "not in the sources", because the tree is Session 1.

The same pattern MUST exist for every session before the outline is considered complete.

## Out of Scope

- Any public, course, family, or child-facing release, and any image redistribution.
- Changing source rights, approval policy, or the XLR and ELR rights posture.
- A UI, an interactive deck, or a renderer beyond the generated Markdown outline.
- Inferring missing intent, alignment, parts, visuals, or session links to reach a coverage number.
- Building out the twelve-session alternate track.
- Re-extracting higher-resolution part images; the existing native extraction remains the source.
- Rewriting source documents, slides, build instructions, or images.
- Replacing the relational system of record or adding RDF/OWL or a runtime reasoner.
- Changing existing retrieval ranking or filters beyond the projection described here.
- Approving or releasing supplemental content as a side effect of indexing it.

## Further Notes

### Proposed ticket decomposition

This spec is one issue. The implementation breakdown below is a proposal for the ticketing step; the ticketing skill creates the actual issues.

| Ticket | Title | Depends on |
|---|---|---|
| T-083 | Content ontology 1.4: `session_id`, `activity`, full `diagram`/`region`, `topic_alignment`, `session_arc` | — |
| T-084 | Encode build-to-session map and topic alignment; remove hardcoded `session=None` | T-083 |
| T-085 | Activity units for all sessions with slide and notebook locators | T-083 |
| T-086 | Deck image extraction, including SVG, EMF, and WDP, for intro and ten sessions | T-083 |
| T-087 | Full visual records for required diagrams on slides and build steps | T-083, T-086 |
| T-088 | Part-to-image candidate linking and review | T-083, T-087 |
| T-089 | Complete supplementary image extraction and the selection rule | T-083 |
| T-090 | Rebuild index, derived status, and visual projection | T-084, T-085, T-087 |
| T-091 | Golden-set acceptance harness per session plus negative | T-090 |
| T-092 | Generated session-outline Markdown | T-090 |
| T-093 | Per-record rights and review evidence workflow | — |

### Risks and open items

1. XLR rights are pending, so the outline can be built internally only.
2. Nine ELR sources (seven XLSX and two PPTX) have no host renderer and stay `not_extracted` until an activity needs them.
3. SVG, EMF, and WDP slide images need a renderer; the deck library cannot decode them.
4. Two hundred seventy-seven part links are a large review effort; the first version requires only parts used in in-scope steps.
5. The ten-versus-twelve-session question is resolved as ten primary, twelve alternate, but the alternate is not built here.
6. Bag naming (9–13 versus 9–12) is flagged, not resolved by inference.
7. Visual step gaps and OCR-flagged pages limit visual grounding and must be reported, not papered over.
8. The Session 5 split across schema 1.0 and 1.3 needs reconciliation.
9. The Book 2 Bag-7 coverage reason is inaccurate and must be corrected.
10. There are no crosswalks for XLR or ELR; any session attachment is a human decision, never inferred.

### Evidence paths

- Curriculum ontology: the intro-to-Session-3, Sessions 4–6–7, Sessions 8–10, Session 5, and Session 5 complementary records.
- Build ontology: Book 1 and Book 2 build ontologies, their occurrences, and the Bag 7 selection rationales.
- Build chunks: text and visual chunks for Book 1 and Book 2.
- Slide chunks: the intro and ten session chunk files.
- Guide source: the extracted Guide pages that carry the sessions-at-a-glance and build/bag tables.
- Part assets: the part manifest and the inventory-matching report.
- Index: the live SQLite index and its status file.
- Specs: 0010 through 0017B.
- Design: the BIOGLOW companion design, especially source-of-truth, plan-schema, and SQLite-record sections.
- Loader and schema: the content-ontology module and its JSON schema.
- Build ingest and deck ingest: the build-step and PPTX modules.
- Session 7 image precedent: the Session 7 spot-check pack.
