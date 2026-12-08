# T-041 Game Co-Creation Content Plan

- **Status:** Design draft for coach/content-owner review; not runtime-approved.
- **Date:** 2026-12-05
- **Implementation ticket:** T-041 / [#41](https://github.com/tayo-boboa/boboalego/issues/41)
- **Related:** T-024 / [#24](https://github.com/tayo-boboa/boboalego/issues/24);
  T-040 / [#40](https://github.com/tayo-boboa/boboalego/issues/40);
  T-044 / [#44](https://github.com/tayo-boboa/boboalego/issues/44);
  T-046 / [#46](https://github.com/tayo-boboa/boboalego/issues/46)
- **Scope:** content design only. This document adds no runtime implementation,
  ticket/spec change, data change, release approval, or new curriculum
  crosswalk.

## 1. Design brief

Design one interactive co-create flow for each of Sessions 1–10. The intro deck
is orientation, not a separate game session. The ten flows share a light
**Rainforest Field Helpers** frame; the session’s own topic and Guide outcome
determine the challenge.

The child collaborates with a facilitator through bounded Q&A and suggestion
follow-through. The experience is dynamic because the child’s selection
changes the next prompt or supported suggestion—not because the system invents
facts.

The first content tranche contains at most three optional lab cards. Labs are
coach-led session extensions outside the T-041 child-game release path. They
may use coach-approved classroom materials beyond verified team inventory,
provided each lab names its materials, substitutions, safety, image references,
and review state. These draft labs remain candidates until their asset and
availability gaps are resolved.

## 2. Fixed T-041/T-024 boundaries

The existing rules remain unchanged:

- one question at a time; 2–3 choices; 3–5 turns;
- game/co-create path ≤20 minutes;
- T-041 game suggestions use only eligible team-inventory materials;
- session and Core Values alignment remains in force;
- child choices determine the direction; no scoring, ranking, assessment, or
  progress judgement;
- save/WIP behavior remains with T-024: save as a game/open item, WIP check
  before saving, and the existing WIP limit blocks a third item;
- invented departures are labelled **Extra idea** (the stored label contract is
  `Extra`/`extra`);
- no runtime vision; optional text-generation usage is separately visible and
  costed;
- child-facing build facts retain their source/page/step/chunk/hash/review
  state;
- unsupported facts or missing inventory matches are omitted or routed to
  coach review;
- T-013 ranking/filtering, T-041 mechanics, `docs/source/`,
  `data/manifest.json`, and approved specs are unchanged.

Voice is an optional input/output adapter for the same prompts; the design
remains usable through text, touch, or coach read-aloud. Voice implementation
remains gated by T-022.

## 3. Evidence and release model

1. Guide outcomes and slide intent come from the additive 1.3 curriculum
   batches or the Session 5 companion. Use the outcome IDs in §6 exactly.
2. Do not invent a slide-to-build-step, build-step-to-outcome, or
   complementary-source crosswalk. Session-specific links are used only where
   existing source records support them; otherwise the co-create stays within
   the slide/Guide evidence. This follows spec 0015 §4.3.
3. Use T-041’s
   `release_content_batch(ontology, consumer="child_game_suggestion")` seam for
   child-facing build facts. Only eligible records and `source_stated` or
   coach-reviewed claims can be surfaced as facts; every exclusion keeps its
   stable reason code.
4. The 277 inventory elements currently have **zero reviewed
   inventory-to-build-concept links**. A build occurrence label is not proof
   that the part exists in a team’s current inventory. See T-044 and T-046.
5. T-043’s native part images are generated at
   `data/media/parts/{element_id}/{variant}.png`, with
   `data/media/parts/_manifest.json`; `large_512` is the default large display
   variant. This checkout has no `data/media/` directory at all. Generated
   assets are git-ignored, so their absence is not evidence that the pipeline
   was never run.
6. Reviewed visual-step links are `instruction_derived` text-to-visual links,
   not visual observations. A source page or step visual is a build reference,
   **not** a claim that a pictured part is available. This follows spec 0015
   §4.4.
7. `supplemental_registry_refs` are metadata pointers only. They do not load,
   inline, or surface the complementary registry, and they create no
   slide-level or outcome-level alignment. See spec 0015A §2–4.
8. All six complementary-source families and the 57-source
   Extended-Learning-Resources corpus remain outside child-game suggestions by
   default. The seam’s default exclusions include `lane_not_eligible`,
   `material_not_inventory`, `source_use_not_allowed`, `safety_not_reviewed`,
   and `scoring_not_allowed` (spec 0017 §4.7). Their registry/page/semantic
   records are listed only as coach-facing candidate references below. No
   external text, image, or activity is copied or adapted into a child flow.
   See spec 0017 §4.7, spec 0016 §4.7, spec 0014A §4–5, and spec 0017A §2.

## 4. Shared interaction pattern

Each session flow is authored as four turns and may shorten to three:

1. **Notice:** choose one of two or three questions grounded in the session.
2. **Choose:** select one of two or three approaches; the next prompt depends
   on the selected approach.
3. **Make it yours:** choose an eligible inventory item or an existing team
   artifact to adapt. If none is eligible, ask the child to choose from the
   current coach-approved inventory or route to the coach; do not propose an
   unverified item.
4. **Share/save:** explain the choice, ask for a supported fact, change
   direction, or save through the existing WIP flow.

The facilitator may offer a suggestion, but must ask before following it. If
the child asks “why?”, answer only from an eligible source-stated or reviewed
claim with a citation; otherwise say the evidence is not available or ask the
coach. A novel idea is labelled **Extra idea** and remains child-authored; it
is never presented as a source fact.

## 5. Age and access variants

- **Sprout (5–7):** brief, concrete spoken prompts; two choices where practical;
  picture/source-page support and coach read-aloud.
- **Builder (8–12):** same core choices, with vocabulary, a source-grounded
  “why?” follow-up, and more design detail.
- Accept voice, touch, pointing, or coach-assisted selection. This is a design
  lens, not an accessibility guarantee.

The paired prompts below are designer-authored examples, not source claims.
They preserve the same child-choice structure and still require coach review.

| Session | Sprout prompt example | Builder prompt example |
|---|---|---|
| 1 | “Should we explore the forest floor or the canopy?” | “Which rainforest layer should we investigate, and what would you look for there?” |
| 2 | “Which animal place on the mat should we choose?” | “Which habitat on the Explore mat should your creature be adapted for?” |
| 3 | “What should our alarm notice—a color or a sound?” | “Which source-supported response should the model use: a color change or a recorded animal sound?” |
| 4 | “Should our treehouse watch animals or hide in the rainforest?” | “Which observation goal should the design support, and which roof behavior should we use?” |
| 5 | “What should our lift help us look at?” | “Which research target should the lift platform help the team reach or observe?” |
| 6 | “What should our rainforest tool notice?” | “Which research question should the tool address, and which source-supported tool direction should we use?” |
| 7 | “Which rainforest job should we design for?” | “Which biodiversity job should the treehouse support, and will the design focus on plants or animals?” |
| 8 | “Which part of our team model should we explain?” | “Which required team-model element should we emphasize, and how will we label it?” |
| 9 | “Which team moment should our poster show?” | “Which moment from the team journey should the poster explain, and how will the audience understand it?” |
| 10 | “What should you tell the visitors?” | “Which part of the model, poster, or team experience will you explain, and how will you practice it?” |

## 6. Ten session co-create flows

The names below are designer-authored working titles, not source facts. Choices
are examples for content authoring; final wording and citations require coach
review.

| Session / outcomes | Working title | Bounded interaction path | Source grounding |
|---|---|---|---|
| **1 — Canopy Connections** `outcome-1-1`, `outcome-1-2`, `outcome-1-3` | **Canopy Scout** | 1) Choose a focus: forest floor or canopy. 2) Choose what to notice: who lives there or how the model shows that area. 3) Choose an eligible change to the existing tree model (the Guide’s leaf move) or tell a short observation story. 4) Share one thing the team noticed. | `intro-sessions-1-3-v1.3.json` slides `slides-1#s04`, `#s07`–`#s11`; `student-engineering-book#p008`; Book 1 `book-1-explore-set` (pages 2–9). |
| **2 — Creature Creators** `outcome-2-1`, `outcome-2-2` | **Creature Creator** | 1) Choose a habitat shown on the Explore mat. 2) Choose a visible feature to explore: color, pattern, or body shape (from the slide vocabulary and questions). 3) Select a currently eligible piece to adapt the animal, or label a novel design an **Extra idea**. 4) Explain where the creature would live; do not state an unsupported survival claim. | `intro-sessions-1-3-v1.3.json` slides `slides-2#s03`–`#s12`; `student-engineering-book#p011`; Book 2 creatures (Bags 4–6). |
| **3 — Animal Alarm** `outcome-3-1`, `outcome-3-2` | **Animal Alarm Designer** | 1) Choose what the existing model should notice. 2) Choose a source-supported response: change the color or play a recorded animal sound. 3) Follow through with the existing sensor/program path; do not add a new mechanism or claim a sensor capability beyond the lesson. 4) Explain what the team’s chosen signal represents. | `intro-sessions-1-3-v1.3.json` slides `slides-3#s05`–`#s11`; `student-engineering-book#p012`, `#p013`; no Book 1/2 build-text record. |
| **4 — Treehouse Camp** `outcome-4-1`, `outcome-4-2` | **Treehouse Observer** | 1) Choose the observation focus: viewing wildlife or making the existing model blend into the rainforest. 2) Choose a source-supported roof behavior: open slowly, or the stated timed open/close sequence. 3) Choose an eligible inventory-based model adaptation or ask the coach when no item is eligible. 4) Share how the chosen design supports observing wildlife. | `sessions-4-6-7-v1.3.json` slides `slides-4#s05`–`#s11`; `student-engineering-book#p014`, `#p015`; no Book 1/2 build-text record. |
| **5 — Science Helpers** `outcome-5-1`, `outcome-5-2` | **Lift Research Mission** | 1) Choose a research focus for the existing lift platform. 2) Choose how the team will use the provided lift/code. 3) Choose an eligible adaptation to the existing model or a research-story variation labelled **Extra idea**. 4) Share how the team collaborated and what the platform helps them observe. | `session-5-complementary.json` slides `slides-5#s05`–`#s11`; `notebook-5#p016#activity-1`, `#activity-2`; Book 2 Bag 7 `Lift Research Device`; 12 reviewed step/session links and 10 source-stated rationales. |
| **6 — Research Tools** `outcome-6-1`, `outcome-6-2` | **Field Tool Maker** | 1) Choose a rainforest research question. 2) Choose a tool idea from the team discussion (for example, a camera/observation tool) or the Bag 8 research device. 3) Choose an eligible change or a source-supported sensor color to test, following the lesson. 4) Explain what the team’s tool is intended to notice. | `sessions-4-6-7-v1.3.json` slides `slides-6#s05`–`#s13`; `student-engineering-book#p019`; Book 2 Bag 8 `Hub and Sensor Frame`. |
| **7 — Dream Treehouse** `outcome-7-1`, `outcome-7-2` | **Scientist’s Treehouse** | 1) Choose a source-named role: botanist, environmental scientist, ecologist, forestry technician, or wildlife biologist. 2) Choose whether the team will focus on plants or animals. 3) Choose a supported feature/tool from eligible inventory or an **Extra idea**. 4) Share what the chosen scientist would study. | `sessions-4-6-7-v1.3.json` slides `slides-7#s05`–`#s06`, `#s09`–`#s16` (there is no `s07`/`s08` in the batch); `student-engineering-book#p020`, `#p028`, `#p029`; no Book 1/2 build-text record. |
| **8 — Team Model** `outcome-8-1`, `outcome-8-2` | **Team Model Story** | 1) Choose a discovery from the team’s earlier work. 2) Choose a required model element to emphasize: the team-designed plant or animal, a rainforest job, a tool/technology, or the full Explore Set/mat. 3) Choose an eligible inventory item or use the existing team model. 4) Decide how the team will label/explain that element. | `sessions-8-10-v1.3.json` slides `slides-8#s05`–`#s11`; `student-engineering-book#p022`; no Book 1/2 build-text record. |
| **9 — Team Poster** `outcome-9-1`, `outcome-9-2`, `outcome-9-3` | **Poster Journey Planner** | 1) Choose a moment from the team’s journey. 2) Choose which existing evidence, model feature, or team-created result to show. 3) Arrange a short explanation for the festival audience. 4) Choose who wants to present it. Paper/poster supplies are outside T-041’s inventory-only suggestion path and need a coach-led materials/safety note if used. | `sessions-8-10-v1.3.json` slides `slides-9#s05`–`#s10`; `student-engineering-book#p025`, `#p026`; no Book 1/2 build-text record. |
| **10 — Prepare for Your Event** `outcome-10-1`, `outcome-10-2` | **Festival Field Guide** | 1) Choose what to explain: the model, poster, Core Values, or team experience. 2) Choose who wants to share that part. 3) Practice one source-grounded answer. 4) Reflect on what the team feels ready to share or wants to ask the coach. | `sessions-8-10-v1.3.json` slides `slides-10#s04`–`#s10`; `student-engineering-book#p027`; no Book 1/2 build-text record. |

## 7. Build-corpus coverage by session

Only Sessions 1, 2, 5, and 6 have source build-text records in the current
ontology. The other sessions must not be given invented build-step or
part-selection facts.

| Session | Build-text record | Evidence and limits |
|---|---|---|
| 1 | Yes — Book 1 `book-1-explore-set` | 109 steps, pages 2–9, Bags 1–3; 159 occurrences; 122 source-stated `place` function claims; **0 selection rationales**. The slide’s You Need line says Bags 1–2, while its task line says Bags 1–3; preserve the tension. |
| 2 | Yes — Book 2 `Colorful Flying Creature` (Bag 5), `Amphibious Creature` (Bag 6), `Black and White Flying Creature` (Bag 4) | 56 + 54 + 49 = 159 steps; **0 selection rationales**. |
| 3 | No | Animal Alarm is a SPIKE App lesson; use `slides-3#s05`–`#s11` and notebook pages 12–13 only. |
| 4 | No | Treehouse Camp is a SPIKE App lesson; use `slides-4#s05`–`#s11` and notebook pages 14–15 only. |
| 5 | Yes — Book 2 `Lift Research Device` | Bag 7; 41 steps, pages 12–16; 12 reviewed step/session links; 10 source-stated rationales. The slide also names Bag 2; the build-text sub-build is Bag 7. |
| 6 | Yes — Book 2 `Hub and Sensor Frame` | Bag 8; 13 steps, pages 16–17; **0 selection rationales**; the parsed occurrences contain bricks and the color sensor, but no hub occurrence. |
| 7 | No | Treehouse/tool prototyping with pieces; use slides and notebook pages 20, 28–29 only. |
| 8 | No | Team model assembled from the Explore Set/mat; use slides and notebook page 22 only. |
| 9 | No | Poster activity; use slides and notebook pages 25–26 only. |
| 10 | No | Presentation/rehearsal; use slides and notebook page 27 only. |

## 8. Session 5 Bag 7 rationale use

When an eligible query relates to the lift, T-041 may use the ten
source-stated rationale records below. The source is
`data/ontology/bag7-selection-rationales.json`; each record retains its
occurrence, step, page, and evidence span.

| Occurrence | Source label | Source-stated purpose |
|---|---|---|
| `occ:bag7:step05.1.2-attachment-plate` | dark gray 1x2 plate with a hole | Add the attachment point for the scissor portion of the lift. |
| `occ:bag7:step06.1-white-1x2-tile` | white 1x2 tile | Make a smooth track for the rack gear. |
| `occ:bag7:step10.2-rack-gear` | white 1x4 rack gear | Move the scissor up and down. |
| `occ:bag7:step11.1-black-12-tooth-gear` | black 12-tooth gear | Build the motor assembly that powers the lift. |
| `occ:bag7:step12.1-electric-motor` | light blue 3x4x5 electric motor | Power the lift research device. |
| `occ:bag7:step13.1.1-tan-20-tooth-gear` | tan 20-tooth gear | Transfer rotation from the motor to the rack gear. |
| `occ:bag7:step14-green-1l-pin` | green 1L pin with anti-stud (quantity 4) | Attach the motor to studs. |
| `occ:bag7:step18.1-yellow-9l-liftarm` | yellow 9L thick liftarm | Build the scissor for the lift. |
| `occ:bag7:step23.1-tan-2x4-platform-plate` | tan 2x4 plate | Make a platform for the lift to raise and lower. |
| `occ:bag7:step31-yellow-hub` | yellow 5x7x4 small electric hub | Control the motor. |

Two recorded occurrences deliberately have **no** rationale:
`occ:bag7:step01.1-tan-2x8-plate` (tan 2x8 plate) and
`occ:bag7:step30-pin` (pin). They may be described as source-listed
occurrences, but no “why this part?” response is offered for them. The
12-occurrence pilot is not a complete bill of materials; the Lift Research
Device sub-build has 41 text steps.

These are source phrases and rationales, not verified per-team inventory
availability. The four other Book 2 sub-builds (the three creatures and
`Hub and Sensor Frame`) and all non-Bag-7 Book 2 content have **0** selection
rationales, so “why this part?” remains unavailable there.

## 9. Optional lab cards (maximum three)

All three are **coach-led design candidates**, separate from the T-041
child-game release. The material list identifies the source-required assembly
or source-listed occurrences. It is not a verified per-team bag/element
inventory. Optional classroom materials are lab-only and do not enter T-041
child-game suggestions. Every lab requires coach supervision and a
materials/safety check before use.

### Lab 1 — Canopy Observation Station (Session 1)

- **Purpose:** use the existing Book 1 tree model to explore the Guide’s leaf-
  position change and discuss what the team can observe in different
  rainforest areas.
- **Outcomes:** `outcome-1-1`, `outcome-1-2`.
- **Required parts/materials:** existing assembled Book 1 Explore Set tree
  (Book 1, Bags 1–3; the slide says both Bags 1–2 and Bags 1–3). No purchase.
- **Source parts evidence:** `book-1-explore-set` occurrences include
  `build-text-1#p002-step01.1` (green 16x16 plate), `#p002-step01.2` (red 2x2
  brick), and the Bag 3 leaf steps `#p008-step55.1`–`#p008-step60.4`
  (arch, dark green 1x2 plates/tile, 1x5x4 arch, green 6x5 plates). These are
  source occurrences, **not** verified inventory-element matches or a complete
  lab bill of materials.
- **Optional coach materials/substitutions:** paper, markers, and removable
  tape for an observation card; safe fallen leaves/twigs or paper cutouts as
  substitutes. If natural materials are not approved, use paper cutouts.
- **Safety/supervision:** small parts are a choking hazard; supervise; no
  ingestion; check allergies; avoid sharp or protected natural material; wash
  hands after handling outdoor material.
- **Source locators:** `intro-sessions-1-3-v1.3.json` slides
  `slides-1#s08`–`#s10`; Book 1 text pages 2–9, especially
  `build-text-1#p008-step55.1`–`#p008-step60.4`; `student-engineering-book#p008`.
- **Image references:** reviewed instruction-derived visual links
  `build-visual-1#p006-step04`, `#p007-step05`, `#p008-step06`, and
  `#p009-step07`; early links `#p001-step01`, `#p003-step01`, and
  `#p004-step02` remain `needs_review`. Use the source-page view only, not an
  unreviewed per-part identification.
- **Time:** editor estimate 15–20 minutes; not source-stated.
- **Status:** candidate. Exact inventory and per-part image mapping are
  unresolved; `data/media/parts/` is absent.

### Lab 2 — Lift Research Mission (Session 5)

- **Purpose:** operate the existing Bag 7 lift research device and choose a
  research target or observation height using the provided model/program.
- **Outcomes:** `outcome-5-1`, `outcome-5-2`.
- **Required parts/materials:** existing assembled Bag 7 Lift Research Device,
  hub, and motor; no new parts are assumed. The Session 5 slide names Bag 2 and
  Bag 7; the build-text sub-build is Bag 7. Ten source-stated rationale
  occurrences identify components such as the rack gear, motor/gear assembly,
  scissor liftarm, and platform plate.
- **Source parts evidence:** `data/ontology/bag7-selection-rationales.json`
  records 12 occurrences and 12 reviewed step/session links; the Lift Research
  Device sub-build has 41 text steps, pages 12–16. The tan 2x8 plate and step-30
  pin have no rationale. This is **not** a complete bill of materials.
- **Optional coach materials/substitutions:** removable floor tape for an
  observation mark and paper for a research log; substitute with an existing
  team marker if tape is not approved. Do not add new mechanical parts to the
  model for the lab.
- **Safety/supervision:** small parts; motor/hub battery; keep fingers clear of
  the scissor mechanism; follow the source program and manufacturer
  instructions; supervise; do not lift heavy or unsafe objects.
- **Source locators:** `session-5-complementary.json` slides
  `slides-5#s05`–`#s11`; `notebook-5#p016#activity-1`, `#activity-2`;
  `build-text-2#p012`–`#p016`; the 12 reviewed step/session links.
- **Image references:** reviewed instruction-derived visual links
  `build-visual-2#p039-step05`, `#p040-step06`, `#p042-step10`,
  `#p050-step24`, and `#p051-step27`–`#p051-step29`.
- **Time:** editor estimate 15–20 minutes; not source-stated.
- **Status:** strongest candidate because the Session 5 step links are reviewed
  and ten rationales are source-stated. Still needs current-team inventory
  confirmation and restored/verified image assets.

### Lab 3 — Research Tool Sensor Lab (Session 6)

- **Purpose:** use the existing Bag 8 Hub and Sensor Frame; choose a
  source-supported color trigger and describe what the team wants the research
  tool to notice.
- **Outcomes:** `outcome-6-1`, `outcome-6-2`.
- **Required parts/materials:** existing Bag 8 `Hub and Sensor Frame`
  assembly, hub, and color sensor. The Session 6 slide names adding the sensor
  and hub; the parsed source occurrences for the sub-build are four
  `light gray 1x6 brick` occurrences, one `1x6 brick` occurrence with quantity
  2, and one `electric color sensor`. The hub is named in the slide but has no
  parsed occurrence, so it remains unresolved in the occurrence list.
- **Optional coach materials/substitutions:** matte colored paper/card
  swatches and removable tape as color targets; coach-test the sensor first.
  Substitute with existing colored pieces if the sensor reads them reliably.
- **Safety/supervision:** small parts; hub/sensor battery; supervise; no
  food/drink near the set; follow manufacturer instructions; do not force
  connectors.
- **Source locators:** `sessions-4-6-7-v1.3.json` slides
  `slides-6#s09`–`#s10`; `student-engineering-book#p019`;
  `build-text-2#p016`–`#p017`.
- **Image references:** reviewed instruction-derived visual links
  `build-visual-2#p056-step04` and `#p059-step07`; other Bag 8 links
  (`#p055-step01`, `#p055-step02`, `#p055-step03`, `#p057-step05`,
  `#p058-step06`) remain `needs_review`.
- **Time:** editor estimate 15–20 minutes; not source-stated.
- **Status:** candidate; requires review of source visual locators,
  current-team inventory availability, and part-image identity.

### Lab material/image readiness gate

Each lab record must separately list:

| Field | Requirement |
|---|---|
| `parts_required` | Source label, quantity when source-stated, occurrence/step ID, and match status. |
| `materials_required` | Coach-approved safe materials; distinguish source-required from editorial substitutions. |
| `inventory_status` | `verified_available`, `needs_coach_check`, or `unresolved`; unknown never means available. |
| `source_image_ref` | Exact build visual unit/page/crop locator, context kind, and review state. |
| `part_image_ref` | T-043 `asset_id`/`data/media/parts/{element_id}/{variant}.png` only when resolved and reviewed; otherwise explicitly unavailable. |
| `safety_profile` | Hazards, supervision, mitigations, and coach review state. |
| `time_profile` | Label as editorial estimate until checked; no source duration is invented. |

The current checkout has no `data/media/` output, and T-046 has zero reviewed
inventory-to-build-concept matches. Therefore source-page visuals can be cited
as build references, but **no per-part inventory image can currently be
claimed as resolved**. A lab stays coach-only/candidate until its image and
availability gates pass.

## 10. Expanded-source inspiration boundary

The six complementary registry families are coach-only candidate references:

| Registry family | Coach-only topic pointer | Child release |
|---|---|---|
| XLR-001 Rainforest Alliance Environmental Curriculum | Environmental curriculum and rainforest topics | Excluded by T-075 until eligible/approved |
| XLR-002 WWF Wild Classroom Biodiversity Toolkit | Biodiversity toolkit/activity candidates | Excluded |
| XLR-003 PBS Kids Design Squad | Engineering challenge candidates | Excluded |
| XLR-004 Exploratorium Tinkering Studio and Science Snacks | Tinkering projects and Science Snacks | Excluded |
| XLR-005 LEGO Build the Change | Challenge-pack candidates | Excluded |
| XLR-006 Institute of Play — Games and Learning | Game-design practices and references | Excluded |
| ELR 57-source corpus | Learner/family/coach candidate records | Separate review and T-041 eligibility required |

The current registries report six candidate families, nine metadata-only
snapshots, 63 semantic units (0 approved, all `needs_review`), 141 page
annotations, 161 image assets, 48 visual descriptions, and 103 regions. The
extended-learning register reports 57 sources and 0 approved; rights,
processing, and safety flags are recorded separately, and 51 sources still have
incomplete visual review.

This table does not quote or adapt external content and does not create
outcome/session crosswalks. The user-facing flow may only use records accepted
by the existing T-041 release seam.

## 11. Remaining evidence gaps

1. **Inventory identity:** 0 of 277 inventory elements have a reviewed
   inventory-to-build-concept link; no per-team availability is verified.
2. **Part images:** `data/media/` is absent; no T-043 native per-part image can
   currently be shown or cited as resolved.
3. **Build-text coverage:** Sessions 3, 4, 7, 8, 9, and 10 have no Book 1/Book 2
   build-text records. Their flows must stay slide/lesson-grounded.
4. **Bag 7 completeness:** the 12-occurrence pilot is not a full bill of
   materials; the tan 2x8 plate and step-30 pin have no rationale.
5. **Bag 8 hub:** the slide names a hub, but the parsed `Hub and Sensor Frame`
   occurrence list does not include one.
6. **Complementary and extended sources:** 0 approved units; no reviewed
   crosswalk; all 63 semantic units remain `needs_review`.
7. **Page units, not page gaps:** Session 8 slide `s07` references notebook
   pages 22–23; both exist, and page 23 is the **Team Model Requirements** page.
   Session 1 slide `s09` references page 9; the page exists. The PDF chunker
   merged pages 8–9 into `#p008` and pages 22–24 into `#p022`; #159 added page
   units `student-engineering-book#p009` and `#p023` with a `page_span` and
   split the activity/requirements labels. The slide's “draw on pages 22 and
   23” still conflates the drawing page with the requirements page.
8. **Source tension:** Session 1 says both Bags 1–2 and Bags 1–3; Session 5 says
   Bag 2 and Bag 7 while the build-text sub-build is Bag 7.
9. **Session 6 camera:** the camera is a slide discussion prompt, not a build
   instruction; do not present it as a source-supported build step.
10. **Safety/time:** no lab safety or duration is source-stated; both are
    editorial and need coach review.
11. **Session 5 source status:** the 12 step/session links are reviewed, but the
    ten rationales are `source_stated`, not a separate coach review.

## 12. Source ledger

| Source | What it supports | Counts/locators |
|---|---|---|
| `data/ontology/intro-sessions-1-3-v1.3.json` | Sessions 1–3 outcomes, slides, page units | 12 sources; 59 units; 7 outcomes |
| `data/ontology/sessions-4-6-7-v1.3.json` | Sessions 4, 6, 7 outcomes/slides/pages | 10 sources; 48 units; 6 outcomes |
| `data/ontology/sessions-8-10-v1.3.json` | Sessions 8–10 outcomes/slides/pages | 10 sources; 40 units; 7 outcomes |
| `data/ontology/session-5-complementary.json` | Session 5 outcomes/slides/notebook page; complementary pilot | 20 sources; 343 units; 307 supplemental |
| `data/ontology/book1-build-ontology.json` | Book 1 build steps and visual context | 109 steps; 69 pages; 114 links (95 reviewed, 19 `needs_review`) |
| `data/ontology/book1-build-occurrences.json` | Book 1 part occurrences and function claims | 159 occurrences; 122 `place` claims; 0 rationales |
| `data/ontology/book2-build-ontology.json` | Book 2 non-Bag-7 build steps and visual context | 213 steps; 249 links (151 reviewed, 98 `needs_review`) |
| `data/ontology/book2-build-occurrences.json` | Book 2 part occurrences and function claims | 188 occurrences; 167 `place` claims; 0 rationales |
| `data/ontology/bag7-selection-rationales.json` | Bag 7 rationale and Session 5 links | 12 occurrences; 10 rationales; 10 function claims; 12 step/session links |
| `src/bioglow/vocabulary/registry.py` / T-044 | Inventory registry and review state | 277 elements; 761 pieces; 19 rules `needs_review` |
| T-046 | Inventory-to-build matching | 0 reviewed links; 277 unmatched |
| T-043 | Native part-image variants | `data/media/parts/{element_id}/{variant}.png`; `large_512` default |
| `data/ontology/complementary-learning-source-register.json` | Complementary registry | 6 families; 9 metadata-only snapshots |
| `data/ontology/complementary-semantic-units.json` | Complementary semantic units | 63 units; 0 approved |
| `data/ontology/complementary-page-annotations.json` | Complementary page/region annotations | 141 pages; 161 assets; 48 descriptions; 103 regions |
| `data/ontology/extended-learning-source-register.json` | Extended-learning corpus | 57 sources; 0 approved; 51 with incomplete visual review |
| Spec 0011 §Runtime and downstream reuse | No runtime vision; deterministic/cached activities; costed text generation | `docs/spec/0011-build-step-knowledge-schema.md` |
| Spec 0013 §4–5 | Semantic layers, claim types, `Extra idea`, inventory-only idea use | `docs/spec/0013-part-vocabulary-and-semantic-ontology.md` |
| Spec 0015 §4.1–4.5 | Outcome authority, build occurrences, no inferred crosswalk, visual context, supplemental content | `docs/spec/0015-corpus-wide-content-and-part-ontology-rollout.md` |
| Spec 0014A §4–5 | Session 5 pilot; all complementary units `candidate`/`needs_review` | `docs/spec/0014a-page-region-hierarchy-and-complementary-pilot.md` |
| Spec 0017 §4.7 | Child-game exclusion and stable reason codes | `docs/spec/0017-first-batch-complementary-source-integration.md` |
| Spec 0017A §2 | No visual/child-facing approval from annotations | `docs/spec/0017a-complementary-source-visual-annotations.md` |
| Spec 0015A §2–4 | Registry references are metadata only | `docs/spec/0015a-supplemental-registry-references-in-curriculum-batches.md` |
| Spec 0016 §4.7 | Extended resources excluded from T-041 by default | `docs/spec/0016-extended-learning-resources-for-course-and-family-engagement.md` |
| T-024, T-041 | Co-creation constraints, save/WIP, release seam | `docs/tickets/T-024-idea-lab-and-guided-co-creation.md`, `docs/tickets/T-041-use-build-step-facts-in-game-co-creation.md` |
| T-054, T-056, T-060 | Bag 7 pilot; Book 1/Book 2 build-corpus counts | `docs/tickets/T-054-bag7-rationale-pilot-and-retrieval-projection.md`, `docs/tickets/T-056-build-book-1-occurrences-and-visual-context.md`, `docs/tickets/T-060-build-book-2-occurrences-outside-bag-7-pilot.md` |
