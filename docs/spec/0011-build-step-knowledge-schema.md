# 0011 — Build-Step Knowledge Schema and Reuse

- **Status:** Owner-approved; implementation issues created
- **Version:** 1.0
- **Date:** 2026-12-03
- **Depends on:** 0002 §§4.2, 5–7; 0003 §§4–6, 8–9; 0010 §§6, 8–10; ADR-0003
- **Related:** T-008, T-009, T-013, T-016, T-018, T-024

## Problem Statement

The scanned build books are currently specified to produce a prose vision
caption for every step. Captions are not a normalized representation of the
parts and relationships that a child or study guide needs to ask about. They
may repeat explicit text and diagram labels, make part reuse difficult, and
create a recurring vision-model dependency if image analysis is done at runtime.

The text build instructions and scanned diagrams already contain step markers,
part callouts, sequence, and spatial relationships. LegoRAG needs reusable,
source-located build facts that can support retrieval and future study guides
and games, while retaining the original page/crop as evidence.

## Solution

Make a source-located, typed build-step record the required ingestion output.
Represent source-supported part taxonomy, part occurrences, actions, and
relations explicitly. Preserve OCR text and original images, and record
provenance and uncertainty per fact.

Vision is optional and targeted at ingestion time: use it only for unresolved
image-grounded fields or sampled QA. No build-step, study-guide, or game
runtime path may call a vision model. Future study guides and games may consume
the stored approved records without adding new game mechanics or UI scope.

## User Stories

1. As a child asking about a build step, I want to find the required parts and
   their source instructions, so that I can build from evidence rather than a
   guessed caption.
2. As a child learning step order, I want to retrieve what comes before and
   after a step, so that I can understand the build sequence.
3. As a child making a study guide, I want part, action, and placement facts
   linked to their source page or crop, so that I can check the answer.
4. As a child co-creating a game, I want the companion to offer source-grounded
   part and step choices, so that the game connects to what we are learning.
5. As a coach, I want every extracted fact to identify whether it came from
   source text, OCR, or a visual observation, so that I can review uncertain
   build guidance.
6. As a coach, I want ambiguous part references to remain unknown or unresolved,
   so that the companion does not invent an exact part identity or placement.
7. As a coach, I want to run build retrieval and prepared activities with
   vision disabled, so that runtime vision usage and its cost are zero.
8. As a club operator, I want any optional text-generation costs separated from
   vision and one-time ingestion costs, so that usage is visible and budgeted.
9. As a child using Build Mode, I want the original page beside structured step
   details, so that I can verify the extracted information visually.
10. As a child using a study guide or game, I want unsupported or ambiguous
    details to be marked rather than presented as facts, so that I know when to
    check the source or ask my coach.

## Implementation Decisions

### Build knowledge concepts

- A **step** is a source-located unit with document/book, bag, page, step,
  substep where present, and source order.
- A **part concept** is a normalized source term in the part taxonomy. Store
  source wording and aliases. An external canonical LEGO part identifier is
  optional and must not be inferred from appearance alone.
- A **part occurrence** is one or more instances of a part concept used in a
  particular step. Store count and attributes only when explicit or reviewed.
- An **action** records what the step instructs the builder to do.
- A **relation** links a step, action, part occurrence, or prior assembly using
  a controlled predicate such as `uses`, `placed_on`, `attached_to`,
  `left_of`, `behind`, `precedes`, or `within_group`. Spatial qualifiers retain
  the source's frame (for example, “in front of you”); they are not converted
  to invented 3-D coordinates.

### Evidence and uncertainty

- Every populated fact and relation carries provenance: canonical document ID
  and hash, page, source text span or diagram bbox/crop, extraction method, and
  review state.
- Distinguish source-stated text, OCR-extracted text, visual observations,
  unknown values, and values needing review.
- Preserve unresolved references such as “this piece” or “the previous piece”;
  do not create a confident part or relation node without evidence.
- The raw OCR text and original page/crop remain available. Retrieval text may
  be a deterministic verbalization of the typed facts, with locators retained.
- Vision may be used for targeted visual extraction or QA during ingestion, but
  a general caption is not required for every step.

### Runtime and downstream reuse

- Querying parts, actions, bags, pages, steps, and order uses stored records and
  text/metadata retrieval; it does not call a vision model.
- Future guides and games consume retrieved, approved records and preserve
  fact-level source citations. Build facts and curriculum objectives remain
  separate unless a source-backed mapping exists.
- Version the build-record contract separately from generic chunker behavior;
  schema changes require a rebuild of derived retrieval indexes.
- This spec enables future activities; it does not add new game mechanics,
  screens, or generation features. Existing rules still apply: inventory-only
  materials, session/Core Value alignment, 20-minute limit, age adjustment, no
  scoring or progress judgement, and `extra` labeling for invented variations.
- Pre-authored templates, deterministic sequencing/matching/quiz cards, and
  cached packs can run without a runtime model call. Dynamic text generation
  is optional and its cost is separate from vision usage.
- No runtime vision calls is a build-content guarantee; it does not prohibit
  unrelated vision uses elsewhere in the product, such as project-video
  processing.

## Testing Decisions

- Test observable behavior at ingestion and retrieval boundaries, not private
  parser helpers.
- On a manually reviewed, representative page sample, verify step/order
  locators, part/action/relation extraction, source provenance, and explicit
  unknown/review states. Report field-level precision and recall; no
  unsupported populated fact may pass review.
- Verify every accepted part fact/relation can be traced to source text or a
  diagram locator and that ambiguous references are not silently resolved.
- With the vision adapter disabled, build-step retrieval and stored-record
  study-guide/game flows must still work; assert zero runtime vision calls.
- Verify any optional text-generation call is independently observable and
  budgeted. Verify pre-authored/cached activities work with no runtime model
  call.
- Prior art: the T-008 OCR worker tests cover page locators, OCR confidence,
  missing pages, and deterministic artifacts; the retrieval golden set and
  grounding-validator tests cover source retrieval and claim support; T-009's
  fake-captioner fixtures demonstrate provider injection but do not validate
  extraction quality on the real source corpus.

## Acceptance Criteria

| ID | Criterion |
|---|---|
| BKS-01 | Every detected step produces a stable, source-located step record, including page-level fallback records when no step marker is found |
| BKS-02 | Source-supported part concepts, occurrences, actions, and relations are represented separately; unsupported official part IDs or inferred attributes are not emitted as facts |
| BKS-03 | Every populated fact/relation carries document hash, page, text-span or diagram locator, extraction method, and review state |
| BKS-04 | Missing or ambiguous fields and relation endpoints are explicit `unknown`/`unresolved`/`needs_review`; they are not silently guessed |
| BKS-05 | Representative part, action, bag, page, step, and sequence queries retrieve the matching stored records with source locators |
| BKS-06 | Build Mode and build-backed retrieval, study-guide, and game flows work with vision disabled and make zero runtime vision calls |
| BKS-07 | Pre-authored or cached study-guide/game activities can run with no runtime model call; optional text generation is accounted separately |
| BKS-08 | Vision is not required for every step; any visual extraction is targeted ingestion-time enrichment or QA, stored separately from source text |
| BKS-09 | Activities using build facts cite approved records, preserve existing curriculum/material/time constraints, and do not add scoring or progress judgement |
| BKS-10 | Build-record schema/version changes invalidate and rebuild derived indexes without changing source documents |

## Out of Scope

- Part-level 3-D reconstruction, metric placement, or automatic verification
  of a child's physical LEGO build.
- Inferring official LEGO part IDs, colour, or counts where source evidence is
  absent or ambiguous.
- New game mechanics, UI, scoring, rankings, child assessment, or progress
  tracking.
- Runtime vision for build-step search, Build Mode, study guides, or games.
- Changing rights, source approval, curriculum, safety, inventory, or
  copyright rules.
- Removing unrelated vision features such as project-video processing.

## Further Notes

- This amendment supersedes the requirement for a caption on every scanned
  build step in 0002 §4.2/§5, 0005 Build Mode, 0008 OCR QA, and 0010 §8. It
  retains image/crop evidence and targeted ingestion-time visual extraction.
- T-009's parent issue body remains unchanged and still says “100% of steps
  have a caption.” Child issue [#40](https://github.com/tayo-boboa/boboalego/issues/40)
  implements this approved amendment without editing the parent issue.
- T-024 remains the implementation home for game co-creation. It should consume
  typed build records when available, but this spec does not expand its
  mechanics or UI scope. Child issue
  [#41](https://github.com/tayo-boboa/boboalego/issues/41) covers that reuse.
- The research basis and source-by-source observations are recorded in
  `docs/research/2026-12-03-legorag-vision-caption-need.md`.
