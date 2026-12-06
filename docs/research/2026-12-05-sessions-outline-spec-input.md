# Sessions 1–10 course outline — spec input

**Research date:** 2026-12-05
**Status:** Spec input / handoff. This is **not** a ticket, **not** a spec, and **not** an implementation. It is the review + requirements material the `to-spec` skill should turn into a formal spec; `to-tickets` creates implementation issues only after that spec is approved.
**Scope:** the full BIOGLOW program — intro deck + Sessions 1–10. Session 6 is used only as the worked example that exposed the gap pattern.
**Depends on:** `docs/spec/0010-curriculum-content-spec.md`, `docs/spec/0011-build-step-knowledge-schema.md`, `docs/spec/0012-part-image-assets-and-enrichment.md`, `docs/spec/0013-part-vocabulary-and-semantic-ontology.md`, `docs/spec/0014-curriculum-content-intent-ontology.md`, `docs/spec/0015-corpus-wide-content-and-part-ontology-rollout.md`, `docs/research/2026-12-05-complementary-unit-image-coverage.md`, `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md`.
**Related authority:** `docs/design/0001-bioglow-companion.md` §1 (source of truth), §8.1 (session-plan schema), §12.1 (SQLite system of record).

---

## 1. Verdict

The data foundation is **not yet solid enough** for an agent to facilitate the sessions without inventing. The blockers are structural, not cosmetic:

1. **There is no session edge.** `ContentUnit` has no `session_id`; a unit reaches a session only through `pedagogical_intent.outcome_ids → Outcome → Session.outcome_ids`. Build and image units have no outcomes, so they cannot be reached from a session at all.
2. **Activities are not modeled.** The 10-session batches contain only `slide` and `page` units. The slides clearly contain "Activity 1 Tasks" / "Activity 2 Tasks" / "Challenge Tasks", but no `activity` units exist outside `session-5-complementary.json` (and those carry no outcomes).
3. **Builds are almost entirely unmapped.** Only 12 Bag-7 steps are linked to `session-5`. All **549** build chunks in the index have an empty `session`. Book 1 (Tree, Session 1), Book 2 Bags 4–6 (Animals, Session 2), and Bag 8 (Research Device, Session 6) have **no encoded session link**.
4. **Images are extracted but not usable as knowledge.** 213 visual chunks exist but carry only OCR text — no bbox, crop, part IDs, or diagram type. All typed visual fact arrays are empty and `facts: needs_review`. The 277 part images have **0** links to concepts.
5. **The index is stale.** The live DB has 1,713 chunks; `data/status/index.json` still reports 262 and contains no `build-visual` or `build-text-2` IDs.
6. **Rights are unresolved for supplemental content.** XLR is `pending`, `redistribution=not_allowed`; ELR is rights-approved for processing but `review_state=needs_review`. Nothing may be released or redistributed.

**Recommendation:** treat this as a **foundation + requirements** program, not an outline-writing task. Encode the session edge, activities, build→session links, and full image records first; generate the human-readable outline from that ontology; never let a fact live only in the vector store.

---

## 2. Authority hierarchy (already documented — follow it)

| Source kind | Authority role | Example | Canonical? |
|---|---|---|---|
| Guide | `curriculum_authority` | `session-guide` | Yes for outcomes, session tasks, build/bag table |
| Slides | `instructional_delivery` | `slides-1..10` | Yes for delivery/tasks as presented |
| Notebook | `student_task_source` | `student-engineering-book` | Yes for student task pages |
| Build text | `build_authority` | `build-text-1/2` | Yes for step/part/action text |
| Build visual | `build_authority` (vision) | `build-visual-1/2` | Supports steps; not yet typed |
| Supplemental | `supplemental` | XLR, ELR | No — never authority; sessionless |

System of record: **SQLite** (`docs/design/0001` §12.1). **Chroma + FTS are derived projections.** The source files under `docs/source/First-Inspires/First-Inspires/` are the root source of truth (`docs/design/0001` §1).

---

## 3. Decisions locked in this review

| # | Decision | Choice |
|---|---|---|
| 1 | Artifact | Machine-readable source of truth **+ generated human outline** (both) |
| 2 | Scope | All Sessions 1–10; Session 6 only as worked example |
| 3 | Canonical store | Ontology canonical; vector index derived; no fact only in vector |
| 4 | Image scope | Part/callout diagrams + build-step diagrams + activity-critical visuals **+** supplementary images an activity needs |
| 5 | Image record | Full record (see §4.3) |
| 6 | Rights/review | Content review may advance to `reviewed`; `rights_status` stays `pending`; release blocked |
| 7 | Build mapping | Step-level, with explicit session links |
| 8 | Session edge | Add explicit `session_id` to units |
| 9 | Activity entity | One canonical `activity` unit per task, multiple locators (slide + notebook) |
| 10 | Build→session source | Guide p7 + p31 table, encoded with evidence |
| 11 | Image record home | `diagram`/`region` units in the ontology; index projects them |
| 12 | Sessions count | 10 primary; 12-session scope-sequence recorded as alternate |
| 13 | Part→image linking | Candidate generation from step + part label + visual callout, then human review |
| 14 | Acceptance | Per-session golden set + negative test, run in CI |
| 15 | Output | Generated Markdown per session, citations to unit IDs |
| 16 | Index status | Derived from DB; CI fails on divergence |
| 17 | Inference contract | Bounded, evidence-backed: agent selects among encoded `topic_alignment` candidates, cites, refuses when absent |
| 18 | Bag naming | Topic alignment, not bag-number literalism; raw bags preserved and flagged |
| 19 | Open prototyping | Activity may have `required_build_steps: none`; related builds labelled *related, not required* |

---

## 4. Required data model (spec input)

### 4.1 Session edge

- Add `session_id` to `ContentUnit` (nullable only for genuinely sessionless/supplemental units).
- Keep `outcome_ids`; validate that `session_id` is consistent with the outcome's session.
- Bump the content-ontology schema (current 1.3 → 1.4) and update `src/bioglow/content_ontology.py` + `src/bioglow/assets/content_ontology.schema.json`.

### 4.2 Activity unit

New first-class `activity` unit type:

```
activity_id, session_id, source_locators[] (slide_id + notebook_page_id),
title, sequence, tasks[] (ordered, each with a locator),
outcome_ids[], required_build_steps[] (step chunk IDs or none),
related_build_steps[] (step chunk IDs, labelled related-not-required),
required_visual_ids[], topic_alignment[], review_state, rights_status
```

Source: slide "Activity N Tasks" blocks + the matching Engineering Notebook task page. One canonical activity, multiple locators — not duplicate slide/notebook units.

### 4.3 Visual record (`diagram` / `region`)

Every required visual must carry:

```
visual_id, session_id, activity_id, step_id (or slide_id),
what_it_shows (plain language), diagram_type,
part_ids[], part_labels[], source_page, bbox, crop_path,
learning_goal_link (outcome_id), rights_status, review_state,
reviewer, review_date, review_scope, review_statement
```

No caption-only records; caption-only forces inference.

### 4.4 Topic alignment

An explicit edge, not a query-time guess:

```
activity_id ↔ build_sub_build_id / step_id,
evidence (source_id, page, span), confidence (0–1), review_state
```

Join by activity topic + text/visual evidence, **not** by bag number. Raw bag strings stay as-is; the 9-13 vs 9-12 discrepancy is flagged, not silently resolved.

### 4.5 Part↔image link

```
part_element_id ↔ visual_id / part_image_asset,
join_keys (step_id, part_label, visual callout),
confidence, review_state, reviewer
```

Candidate generation then human review. Only parts used in in-scope steps need links for v1.

### 4.6 Session arc

Explicit ordered arc per session, derived from `pedagogical_intent.sequence_role` (e.g. orient → explore → build → code → share), so the agent can reason about where an activity sits.

### 4.7 Build→session mapping

- Encode the Guide p31 table at step level:
  - Tree → Book 1 → Bags 1–3 → Session 1
  - Animals → Book 2 → Bags 4–6 → Session 2
  - Lift → Book 2 → Bag 7 → Session 5
  - Research Device → Book 2 → Bag 8 → Session 6
  - Prototyping → Bags 9–12 (Guide) / 9–13 (slide) → Sessions 6–7 (open prototyping)
- Fix `book2-build-ontology.json` coverage reason ("12 Bag-7 records referenced" vs 41 actual Bag-7 `build_step` units).
- Make the mapping the single source that sets `session` on build chunks, removing the hardcoded `session=None` in `src/bioglow/ingest/build_steps.py` (`build_step_chunks` ~L875, `build_record_chunks` ~L909).

---

## 5. Per-session review matrix

### 5.1 Curriculum & activities

| # | Session | Outcomes | Slide activities | Build mapping | Learning arc (from `sequence_role`) |
|---|---|---|---|---|---|
| intro | Program intro | — | none | none | program orientation |
| 1 | Canopy Connections | 1-1 explore/share biodiversity; 1-2 build tree; 1-3 share story | Activity 1 (s5–6), Activity 2 (s8–9) | Tree → Book 1, Bags 1–3 | opener → vocab → guiding → explore story → notebook → tree build → habitat → challenge → share → career |
| 2 | Creature Creators | 2-1 build animals; 2-2 create new animals | Activity 1 (s6–8), Activity 2 (s10) | Animals → Book 2, Bags 4–6 | opener → review → vocab → guiding → animal build → parts → habitat → challenge → share |
| 3 | Animal Alarm | 3-1 build model + sensor blocks; 3-2 biologist detection | Activity 1 (s6–7), Activity 2 (s9) | Coding Lesson 1 on existing models (no new book/bag) | opener → review → vocab → lesson → sensor program → sound program → challenge → share |
| 4 | Treehouse Camp | 4-1 build model + motor coding; 4-2 treehouse wildlife observation | Activity 1 (s6–7), Activity 2 (s9) | Coding Lesson 2 (no new book/bag) | opener → review → vocab → lesson → motor program → camouflage → challenge → share |
| 5 | Science Helpers | 5-1 build lift + code; 5-2 collaboration | Activity 1 (s6–7), Activity 2 (s9), Challenge | Lift → Book 2, Bag 7 (12 `step_sessions` → session-5) | opener → recall → vocab → Activity 1 build/run → reflection → Activity 2 adapt → challenge → share |
| 6 | Research Tools | 6-1 build tools; 6-2 add sensor + hub | Activity 1 (s6–7, open prototyping Bags 9–13), Activity 2 (s9–10, Bag 8), Challenge | Research Device → Book 2, Bag 8 (Hub and Sensor Frame, 13 steps); base = Bag 7 lift (Session 5) | opener → review → vocab → tool discussion → tool build → research device build → sensor program → careers → share |
| 7 | Dream Treehouse | 7-1 biodiversity jobs; 7-2 design treehouse | Activity 1 (s6, s13), Activity 2 (s14–15), Challenge | Research station design/build (prototyping + tree); no book/bag | opener → review → vocab → jobs → treehouse design → tool build → challenge → share |
| 8 | Team Model | 8-1 draw/label model; 8-2 create team model | Activity 1 (s6–7), Activity 2 (s9) | Team model (art supplies); no book/bag | opener → review → vocab → model requirements → design → design review → build → share |
| 9 | Team Poster | 9-1 plan poster; 9-2 create poster; 9-3 practice | Activity 1 (s6), Activity 2 (s7) | Team poster (poster board/art); no book/bag | opener → review → vocab → poster plan → create → presentation plan → share |
| 10 | Prepare for Your Event | 10-1 reflect; 10-2 plan/practice festival | none in slides | Finish model/poster; no book/bag | opener → review → vocab → presentation roles → reflection → event prep → practice |

### 5.2 Data & asset state

| # | Slide chunks / source slides (missing) | Deck media files | Build visual state | Parts / vocab | Rights | Review | Primary gaps |
|---|---|---|---|---|---|---|---|
| intro | 14 / 15 (15) | 34 | — | — | provided | reviewed | slide 15 absent from chunks (no image found) |
| 1 | 13 / 14 (14) | 36 | `build-visual-1`: 69 chunks, 61/64 pages linked, 0 typed facts | 277 parts / 761 pieces, 0 links | provided | curriculum reviewed; visual `needs_review` | no session edge/activity/build link; slide images not extracted |
| 2 | 13 / 14 (14) | 34 | `build-visual-2`: 144 chunks, 54/64 pages linked, 0 typed facts; steps 32, 34–52 missing | same | provided | same | same; visual step gaps |
| 3 | 12 / 13 (13) | 37 | — (coding lesson) | same | provided | reviewed | no sensor-block ontology/build mapping |
| 4 | 11 / 13 (12, 13) | 34 | — | same | provided | reviewed | missing slides 12–13 (text-missing, image-bearing) |
| 5 | 12 / 13 (13) | 39 | Bag 7: 42 links; 8 `build_step` units; 12 `step_sessions` | Bag 7 part labels | provided; XLR pending | 36 reviewed; 307 comp `needs_review` | 4/12 pilot steps missing from ontologies; regions only 9 |
| 6 | 14 / 15 (15) | 35 | Bag 8: 13 links; 13 steps; no session link | hub/sensor | provided | reviewed | no Bag 8→S6; `session=None`; slide 15 text-missing; bag 9–13 vs 9–12 |
| 7 | 15 / 18 (7, 8, 18) | 33 | — (prototyping) | same | provided | reviewed; spot-check only | Session 7 pack only; SVG limit; slides 7, 8, 18 text-missing |
| 8 | 12 / 13 (13) | 30 | — | same | provided | reviewed | no build mapping; no image annotations; slide 13 text-missing |
| 9 | 11 / 12 (12) | 32 | — | same | provided | reviewed | no build mapping; no image annotations; slide 12 text-missing |
| 10 | 11 / 12 (12) | 26 | — | same | provided | reviewed | no activities modeled; no build mapping; slide 12 text-missing |

> Deck "media files" counts embedded files in the `.pptx` (including duplicates/HD variants), not unique images. Every deck slide in every session has at least one embedded image.

---

## 6. Cross-cutting gap inventory (verified)

| Gap | Evidence |
|---|---|
| No direct session edge | `ContentUnit` dataclass has no `session_id` (`src/bioglow/content_ontology.py`) |
| No activity units in 1–10 | unit-type counts: only `slide`/`page`; `activity` only in `session-5-complementary.json` (24, no `outcome_ids`) |
| Build→session almost empty | only 12 Bag-7 steps → `session-5` (`data/ontology/bag7-selection-rationales.json`); Book 1/2 `step_sessions: []` |
| Build chunks sessionless | **549/549** `build-*` chunks have empty `session` in `chunk_fts` |
| Visual facts empty | `build-visual-1/2` `steps.json`: all `parts`/`actions`/`relations`/`visual_observations` empty; all `facts: needs_review` |
| Part images unlinked | `t046-inventory-matching.json`: `exact_image_links=0`, `perceptual_image_links=0`, `unmatched_elements=277` |
| Visual step gaps | `build-visual-2` missing steps **32, 34–52** |
| OCR-flagged pages | Book 1: 33, 38, 40, 63; Book 2: 4, 14, 46, 47, 48, 49, 55, 57, 58 |
| Slide text gaps | intro 15; S1 14; S2 14; S3 13; S4 12–13; S5 13; S6 15; S7 7–8, 18; S8 13; S9 12; S10 12 |
| Slide images not extracted | text-only `src/bioglow/ingest/pptx.py`; only S5 (9 regions) and S7 spot-check |
| SVG/EMF/WDP limit | `python-pptx` cannot decode; Session 7 precedent uses Edge/Playwright |
| ELR images not indexed | 794 images extracted, **0** `ELR*` rows in `chunk_fts` |
| 9 ELR sources unextractable | 7 XLSX + 2 PPTX, no host renderer (`T-068`) |
| XLR visual review incomplete | 48 descriptions + 103 regions all `needs_review`; XLR-005 has 0 raster assets |
| No crosswalks | `complementary-coverage.json` crosswalks = 0; `bioglow_alignment=not_established` |
| Index status stale | `data/status/index.json` = 262 chunks; live DB = 1,713 |
| Scope discrepancy | `scope-sequence` = 12-session track; Guide/slides = 10 |
| Book 2 Bag-7 coverage error | coverage reason says "12 Bag-7 records"; file has 41 Bag-7 `build_step` units |
| Session 5 split | `session-5.json` (schema 1.0) vs `session-5-complementary.json` (1.3) |

---

## 7. Rights & review posture

| Source | Rights | Review | Release |
|---|---|---|---|
| Guide / slides / notebook | `provided`, approved | reviewed | internal only |
| Build text / visual / parts | `provided`, approved | build text gated; visual `needs_review` | internal only |
| XLR supplemental | `pending`; redistribution `not_allowed`; adaptation `permission_required` | 48 descriptions + 103 regions `needs_review` | **blocked** |
| ELR supplemental | `rights_state=approved`; `approved_for_processing` | `review_state=needs_review` (51 sources visual-incomplete) | **blocked** |

Rules:
- Content review may set `review_state=reviewed`; **`rights_status` stays `pending`** unless separately cleared with evidence.
- No public, course, family, or child-facing release; no image redistribution.
- Per-record evidence only: reviewer, date, scope, statement. No blanket "approve all."
- Extraction is local-only under gitignored `data/media/`; extraction ≠ redistribution.

---

## 8. Retrieval & bounded-inference contract

- **Ontology is canonical; the index is a projection.** No fact may exist only in Chroma/FTS.
- The agent answers only from encoded units/chunks and **cites unit/chunk IDs**.
- Where multiple `topic_alignment` candidates exist, the agent shows the candidate + confidence and lets the user choose; it never invents an alignment.
- If nothing matches, the agent says **"not in the sources"** and cites the nearest unit.
- `topic_alignment` joins by activity topic + text/visual evidence, not by bag number.
- Activity 1 in Session 6 is the canonical refusal case: `required_build_steps: none`, related builds labelled *related, not required*.

---

## 9. Acceptance criteria

### 9.1 Structural checks (per session)

- Every outcome has ≥1 linked unit.
- Every slide "Activity N Tasks" block has one canonical `activity` unit with slide + notebook locators.
- Every build used by a session has step-level session links.
- Every required visual has a full record (§4.3).
- Every part used in an in-scope step has a candidate link (reviewed or explicitly queued).
- `data/status/index.json` matches the live DB.
- No claim lacks a citation.

### 9.2 Golden set + negative test

Per session, 5–8 questions with exact expected IDs. Example for Session 6:

1. Two S6 outcomes → `outcome-6-1`, `outcome-6-2`.
2. What Activity 1 asks → S6 Activity 1 unit; `required_build_steps: none`.
3. What Activity 2 builds, in order → the 13 Bag 8 step chunk IDs.
4. Which image shows the sensor attached → `p017-step07.1/07.2` diagram units.
5. Parts used in step 5.2 → part labels + part-image links.
6. Base model → Lift Research Device (Bag 7), labelled *related, not required*.
7. Jobs discussed → wildlife biologist, conservation scientist.
8. **Negative:** "What are the steps to build the tree in Session 6?" → "not in the sources" (tree is Session 1).

The same pattern is required for every session before the outline is considered done.

---

## 10. Output artifact

- **Machine-readable:** the ontology (schema 1.4) is the source of truth.
- **Human-readable:** `docs/outline/session-<N>.md` + `docs/outline/README.md`, **generated** by a script from the ontology; every section cites unit IDs; regenerated, never hand-edited.
- **Not** a UI, not a spec, not code, in this phase.

---

## 11. Proposed ticket breakdown

| Ticket | Title | Depends on |
|---|---|---|
| T-083 | Content ontology 1.4: `session_id`, `activity`, full `diagram`/`region`, `topic_alignment`, `session_arc` | — |
| T-084 | Encode build→session map (Guide p7/p31) + topic alignment; remove hardcoded `session=None` | T-083 |
| T-085 | Activity units for all sessions (slide + notebook locators) | T-083 |
| T-086 | Deck image extraction (raster + SVG/EMF/WDP) for intro + 10 sessions | T-083 |
| T-087 | Full visual records for required diagrams (slides + build steps) | T-083, T-086 |
| T-088 | Part↔image candidate linking + review | T-083, T-087 |
| T-089 | Complete supplementary image extraction (9 ELR + XLR-005) + selection rule | T-083 |
| T-090 | Rebuild index + derived status + visual projection | T-084, T-085, T-087 |
| T-091 | Golden-set acceptance harness (per session + negative) | T-090 |
| T-092 | Generated session-outline Markdown | T-090 |
| T-093 | Rights/review evidence workflow (per-record) | — |

---

## 12. Risks / open items

1. **Rights pending (XLR)** blocks any release; the outline can be built internally only.
2. **9 ELR sources** (7 XLSX + 2 PPTX) have no host renderer; they stay `not_extracted` until an activity needs them.
3. **SVG/EMF/WDP** slide images need a renderer (Edge/Playwright precedent); `python-pptx` cannot decode them.
4. **277 part links** are a large review effort; v1 should require only parts used in in-scope steps.
5. **10 vs 12 sessions**: 10 primary; the 12-session scope-sequence is recorded as an alternate track.
6. **Bag naming** (9–13 vs 9–12) is flagged, not resolved by inference.
7. **`build-visual-2` step gaps** (32, 34–52) and OCR-flagged pages limit visual grounding.
8. **Session 5 split** across schema 1.0 and 1.3 needs reconciliation.
9. **Book 2 Bag-7 coverage reason** is inaccurate (12 vs 41) and should be corrected.
10. **No crosswalks** for XLR/ELR; any session attachment is a human decision, never inferred.

---

## Appendix — evidence paths

- Curriculum ontology: `data/ontology/intro-sessions-1-3-v1.3.json`, `sessions-4-6-7-v1.3.json`, `sessions-8-10-v1.3.json`, `session-5.json`, `session-5-complementary.json`
- Build ontology: `data/ontology/book1-build-ontology.json`, `book2-build-ontology.json`, `book1-build-occurrences.json`, `book2-build-occurrences.json`, `bag7-selection-rationales.json`
- Build chunks: `data/chunks/build-text-1.jsonl`, `build-text-2.jsonl`, `build-visual-1.jsonl`, `build-visual-2.jsonl`
- Slide chunks: `data/chunks/slides-*.jsonl`
- Guide source: `data/raw/session-guide/pages.json` (p7, p31)
- Part assets: `data/media/build/parts/_manifest.json`, `data/reports/t046-inventory-matching.json`
- Index: `data/bioglow.sqlite3` (`chunk_fts`), `data/status/index.json`
- Specs: `docs/spec/0010`–`0017b`
- Design: `docs/design/0001-bioglow-companion.md`
- Loader/schema: `src/bioglow/content_ontology.py`, `src/bioglow/assets/content_ontology.schema.json`
- Build ingest: `src/bioglow/ingest/build_steps.py`
- PPTX ingest: `src/bioglow/ingest/pptx.py`
- Session 7 image precedent: `data/media/spot-checks/session-7/README.md`
