# 0010 — Curriculum Content Specification

- **Status:** Complete — ready for tickets
- **Version:** 1.1
- **Date:** 2026-12-03
- **Depends on:** design §2, §4, §10; spec 0002, 0003, 0011; ADR-0010
- **Umbrella requirements:** FR-09, FR-10, FR-14, FR-19

## 1. Principle

The Guide is the curriculum authority. This spec defines the **contract** for plans, extensions, and ideas. It does not replace or rewrite the Guide's content. Every generated statement about a session must trace to a source chunk.

## 2. Session map

Ten sessions. Titles are fixed by the index and Guide. Objective, vocabulary, and activity details are extracted from the named source; the plan generator must not invent them.

| # | Title | Known anchors | Primary sources |
|---|---|---|---|
| 1 | Canopy Connections | Biodiversity, canopy, habitat; build the tree model; wildlife biologist career | `slides-1`, `session-guide` |
| 2 | Creature Creators | Camouflage, behaviours; build animals; create a new animal | `slides-2`, `session-guide` |
| 3 | Animal Alarm | Detect, program, sensor; Animal Alarm lesson; record an animal sound | `slides-3`, `session-guide` |
| 4 | Treehouse Camp | Rainforest layers and habitats | `session-guide`, `slides-4`, index resources |
| 5 | Science Helpers | Scientists and canopy researcher Margaret Lowman | `session-guide`, `slides-5`, index resources |
| 6 | Research Tools | Zoologist; research and information tools | `session-guide`, `slides-6`, index resources |
| 7 | Dream Treehouse | Design a dream treehouse | `session-guide`, `slides-7` |
| 8 | Team Model | Build and explain the Team Model | `session-guide`, `slides-8` |
| 9 | Team Poster | Create and explain the Team Poster | `session-guide`, `slides-9` |
| 10 | Prepare for Your Event | Reflect, plan the presentation, Engineering Notebook page 27 | `session-guide`, `slides-10` |

The reviewing event is not a session; it follows Session 10.

**Known source discrepancy:** `scope-sequence` mentions 12 sessions and a 12-hour skill-building track; the Guide and slides define 10. Preserve both; plans use 10. Do not silently renumber.

## 3. Plan contract

Default duration: 75 minutes. Configurable per run.

Required fields (see `0001` §7.3):

| Field | Rule |
|---|---|
| `session` | 1–10 |
| `title` | Exact Guide title |
| `objective` | "I can…" statements from the slides or Guide |
| `vocabulary` | Terms and definitions from the session |
| `materials` | From the Guide and the team inventory |
| `timeline` | Intro, activity 1, activity 2/challenge, share, clean-up |
| `minutes` | Sum exactly to the requested duration |
| `differentiation` | One Sprout adaptation and one Builder adaptation |
| `audio_script` | Read-aloud text for each phase |
| `citations` | Every factual step maps to a source |

Quality rules:

- No activity introduced as Guide content unless cited.
- Additions are labelled `extra`.
- The challenge and share phases are never omitted.
- Clean-up is always present.
- Materials not in inventory are replaced or the plan flags a gap.

### 3.1 Deck derivation

- The deck is a projection of the plan, not a second generation.
- Required slides: title, objective, vocabulary, one or more activity slides, challenge, share, clean-up, coach note.
- Activity slides carry at most 4 steps (Sprout 3); overflow continues on a second slide.
- Sprout templates cap 3 bullets; Builder caps 5.
- The coach note holds citations and timing; never shown to children.
- Optional illustrations are generated at pack build and cached; not at session time.
- No model-generated HTML or layout.

## 4. Event preparation

From `reviewing-flowchart`:

| Segment | Duration |
|---|---|
| Team and reviewer introductions | 2 minutes |
| Team presentation | 5 minutes |
| Poster and model Q&A | up to 10 minutes |
| Positive feedback | 3 minutes |
| Reviewers complete the sheet | 5 minutes |

Deliverables: **Team Model**, **Team Poster**, demonstrated **Core Values** (discovery, inclusion, innovation, impact, fun).

Session 10 must produce a runnable practice plan: who presents which part, what the poster shows, what the model demonstrates, and rehearsal timing.

## 5. Differentiation

| Element | Sprout (5–7) | Builder (8–12) |
|---|---|---|
| Language | One idea per sentence | Term plus short definition |
| Role | One concrete job per child | A role with a decision |
| Build | 3–6 steps, visual | Up to 10 steps, with a challenge |
| Reflection | One question with choices | Two questions, one open |
| Output | Draw or tell | Write or present |

Plans must include both variants, not a single averaged version.

## 6. Per-child extension

After a session, each child may co-create **one game or exercise** tied to the session concept.

Rules:

- Uses only inventory materials.
- Fits in ≤20 minutes at home or in the next meeting.
- Ties to one session objective and one Core Value.
- Age-adjusted by the avatar's band.
- No assessment, score, or progress judgement.
- Saved as an open item; subject to the two-open-item limit.
- The child makes the choices; the agent scaffolds and assembles the rules.

Suggested shape: one hands-on game, one small build challenge, one "teach someone" prompt. The child picks and shapes one.

## 7. Project ideas

- Constrained by the materials inventory.
- Tie to the session concept and a Core Value.
- ≤20 minutes for a single build; larger ideas are split into steps.
- `label=extra` unless the idea maps directly to a Guide activity.
- No purchases, no external kits, no dangerous tools.
- No ideas involving fire, heights, water near electronics, or food allergens.

## 8. Build Mode

- Shows the original scanned page image beside the extracted step.
- Step details include OCR/source text and source-located typed part, action, and relation facts. Optional visual observations are distinguished from text facts; a caption is not required for every step.
- "Book", "Bag", and page markers are displayed when detected.
- Read-aloud available.
- If the step is low confidence, show "Check the page image with your coach."
- Build Mode and future build-backed study-guide/game retrieval use stored records and make no runtime vision-model calls. Optional text generation is separate and does not expand the current game scope.

## 9. Content QA

| Check | Rule |
|---|---|
| Session titles | Match the index and Guide |
| Objectives | Quoted or closely paraphrased from slides/Guide |
| Vocabulary | Exact term and definition from the session |
| Materials | Present in the Guide; inventory gap flagged |
| Citations | Every factual step has a source |
| Session number | 1–10; 12-session scope not used for plans |
| Event timings | Match the reviewing flowchart |
| Core Values | Discovery, inclusion, innovation, impact, fun |
| Age language | Sprout ≤2 sentences; Builder ≤4 plus steps |
| No invention | Uncited additions labelled `extra` |

## 10. Rights

- Local FIRST/LEGO materials: use for club planning.
- External snapshots: private educational use, attributed, approved by the coach.
- Books: metadata only.
- YouTube: skipped.
- Do not reproduce full copyrighted pages in generated output; quote short passages with citations.

## 11. Acceptance criteria

| ID | Criterion |
|---|---|
| CUR-01 | All 10 sessions have a cached plan in both modes |
| CUR-02 | Plan minutes sum to the requested duration |
| CUR-03 | Every phase includes an audio script |
| CUR-04 | Sprout and Builder variants differ meaningfully |
| CUR-05 | Session titles and numbers match the Guide |
| CUR-06 | The 12-session scope is flagged, not used |
| CUR-07 | Event timings and deliverables match the flowchart |
| CUR-08 | Extensions respect materials, time, and the WIP limit |
| CUR-09 | Ideas outside the Guide are labelled `extra` |
| CUR-10 | Build Mode shows the page image beside source-located step details; every factual part/action/relation can be traced to source evidence |
| CUR-11 | No uncited claim is presented as curriculum |
| CUR-12 | No full copyrighted page is reproduced in output |
| CUR-13 | Deck slides map to plan phases and carry no uncited content |
| CUR-14 | Slide limits are enforced and the coach note is hidden from children |
