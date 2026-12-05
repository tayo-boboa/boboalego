# T-041 Game Co-Creation Content Plan

- **Status:** Design draft for coach/content-owner review; not runtime-approved.
- **Date:** 2026-12-05
- **Implementation ticket:** T-041 / [#41](https://github.com/tayo-boboa/boboalego/issues/41)
- **Related:** T-024 / [#24](https://github.com/tayo-boboa/boboalego/issues/24);
  T-040 / [#40](https://github.com/tayo-boboa/boboalego/issues/40);
  T-044 / [#44](https://github.com/tayo-boboa/boboalego/issues/44);
  T-046 / [#46](https://github.com/tayo-boboa/boboalego/issues/46)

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
provided each lab names its materials, safety, image references, and review
state. These draft labs remain candidates until their asset and availability
gaps are resolved.

## 2. Fixed T-041 boundaries

The existing T-041/T-024 rules remain unchanged:

- one question at a time; 2–3 choices; 3–5 turns;
- game/co-create path ≤20 minutes;
- T-041 game suggestions use only eligible team-inventory materials;
- session and Core Values context remains visible;
- child choices determine the direction; no scoring, ranking, assessment, or
  progress judgement;
- save/WIP behavior remains with T-024;
- invented departures are labelled **Extra idea**;
- no runtime vision; optional text-generation usage is separate and visible;
- child-facing build facts retain their source/page/step/chunk/hash/review state;
- unsupported facts or missing inventory matches are omitted or routed to
  coach review.

Voice is an optional input/output adapter for the same prompts; the design
remains usable through text, touch, or coach read-aloud. Voice implementation
remains gated by T-022.

## 3. Evidence and release model

1. Guide outcomes and slide intent come from the 1.3 curriculum batches or the
   Session 5 companion. Use their existing outcome IDs below.
2. Do not invent a slide-to-build-step or complementary-source crosswalk.
   Session-specific links are used only where existing source records support
   them; otherwise the co-create stays within the slide/Guide evidence.
3. Use T-041’s `release_content_batch(...,
   consumer="child_game_suggestion")` seam for child-facing build facts. Only
   eligible records and `source_stated` or coach-reviewed rationale can be
   surfaced as facts.
4. The 277 inventory elements currently have **zero reviewed
   inventory-to-build-concept links**. A build occurrence label is not proof
   that the part exists in a team’s current inventory.
5. T-043’s native part images are designed to live at
   `data/media/build/parts/<element_id>.png`, but that generated image directory
   is absent in this checkout. T-046 has no reviewed matches to bind those
   images to build concepts.
6. Each lab therefore has both a source instruction-page visual locator and a
   separate per-part-image readiness state. The source page is a build
   reference, **not** a substitute claim that a pictured part is available.
7. All six complementary-source families remain excluded from child-game
   suggestions by default. Their registry/page/semantic records are listed
   only as coach-facing candidate references below. No external text, image, or
   activity is copied or adapted into a child flow.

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
the child asks “why?”, answer only from an eligible source-stated/reviewed
claim with a citation; otherwise say the evidence is not available or ask the
coach.

### Age and access variants

- **Sprout (5–7):** brief, concrete spoken prompts; two choices where practical;
  picture/source-page support and coach read-aloud.
- **Builder (8–12):** same core choices, with vocabulary, a source-grounded
  “why?” follow-up, and more design detail.
- Accept voice, touch, pointing, or coach-assisted selection. This is a design
  lens, not an accessibility guarantee.

## 5. Ten session co-create flows

The names below are designer-authored working titles, not source facts. Choices
are examples for content authoring; final wording and citations require coach
review.

| Session / outcomes | Working title | Bounded interaction path | Grounding |
|---|---|---|---|
| **1 — Canopy Connections** `outcome-1-1`, `outcome-1-2`, `outcome-1-3` | **Canopy Scout** | 1) Choose a focus: forest floor or canopy. 2) Choose what to notice: who lives there or how the model shows that area. 3) Choose an eligible change to the existing tree model (e.g. the source-stated leaf move) or tell a short observation story. 4) Share one thing the team noticed. | `slides-1#s04`, `#s07`–`#s11`; Book 1 tree steps; Notebook page 8. |
| **2 — Creature Creators** `outcome-2-1`, `outcome-2-2` | **Creature Creator** | 1) Choose a habitat shown on the Explore mat. 2) Choose a visible feature to explore: color, pattern, or body shape (from the slide vocabulary/questions). 3) Select a currently eligible piece to adapt the animal, or label a novel design an **Extra idea**. 4) Explain where the creature would live; do not state an unsupported survival claim. | `slides-2#s03`–`#s12`; Book 2 creature steps; Notebook pages 11–12. |
| **3 — Animal Alarm** `outcome-3-1`, `outcome-3-2` | **Animal Alarm Designer** | 1) Choose what the existing model should notice. 2) Choose a source-supported response: change the color or play a recorded animal sound. 3) Follow through with the existing sensor/program path; do not add a new mechanism or claim a sensor capability beyond the lesson. 4) Explain what the team’s chosen signal represents. | `slides-3#s05`–`#s11`; Animal Alarm lesson and sound-program prompts. |
| **4 — Treehouse Camp** `outcome-4-1`, `outcome-4-2` | **Treehouse Observer** | 1) Choose the observation focus: viewing wildlife or making the existing model blend into the rainforest. 2) Choose a source-supported roof behavior (open slowly or the stated timed open/close sequence). 3) Choose an eligible inventory-based model adaptation or ask the coach when no item is eligible. 4) Share how the chosen design supports observing wildlife. | `slides-4#s05`–`#s11`; Treehouse Camp lesson, motor program, and camouflage challenge. |
| **5 — Science Helpers** `outcome-5-1`, `outcome-5-2` | **Lift Research Mission** | 1) Choose a research focus for the existing lift platform. 2) Choose how the team will use the provided lift/code. 3) Choose an eligible adaptation to the existing model or a research-story variation labelled **Extra idea**. 4) Share how the team collaborated and what the platform helps them observe. | `session-5-complementary.json` `slides-5#s05`–`#s11`; Bag 7 source steps, 12 reviewed step/session links, and 10 source-stated selection rationales. |
| **6 — Research Tools** `outcome-6-1`, `outcome-6-2` | **Field Tool Maker** | 1) Choose a rainforest research question. 2) Choose a source-supported tool direction: camera/observation or the Bag 8 sensor device. 3) Choose an eligible change or a sensor color to test, following the source lesson. 4) Explain what the team’s tool is intended to notice. | `slides-6#s05`–`#s13`; Book 2 Bag 8 “Hub and Sensor Frame” steps and Session 6 research-device references. |
| **7 — Dream Treehouse** `outcome-7-1`, `outcome-7-2` | **Scientist’s Treehouse** | 1) Choose a source-named role: botanist, environmental scientist, ecologist, forestry technician, or wildlife biologist where present in the session materials. 2) Choose whether the team will focus on plants or animals. 3) Choose a supported feature/tool from eligible inventory or an **Extra idea**. 4) Share what the chosen scientist would study. | `slides-7#s05`–`#s16`; Notebook pages 28–29. |
| **8 — Team Model** `outcome-8-1`, `outcome-8-2` | **Team Model Story** | 1) Choose a discovery from the team’s earlier work. 2) Choose a required model element to emphasize: plant/animal, team-designed animal, job, or technology (per the slide requirements). 3) Choose an eligible inventory item or use the existing team model. 4) Decide how the team will label/explain that element. | `slides-8#s05`–`#s11`; Team Model requirements and Guide outcomes. |
| **9 — Team Poster** `outcome-9-1`, `outcome-9-2`, `outcome-9-3` | **Poster Journey Planner** | 1) Choose a moment from the team’s journey. 2) Choose which existing evidence, model feature, or team-created result to show. 3) Arrange a short explanation for the festival audience. 4) Choose who wants to present it. Any paper/poster materials belong to the separate lab/activity plan, not T-041 inventory suggestions. | `slides-9#s05`–`#s10`; Notebook pages 25–26. |
| **10 — Prepare for Your Event** `outcome-10-1`, `outcome-10-2` | **Festival Field Guide** | 1) Choose what to explain: the model, poster, Core Values, or team experience. 2) Choose who wants to share that part. 3) Practice one source-grounded answer. 4) Reflect on what the team feels ready to share or wants to ask the coach. | `slides-10#s04`–`#s10`; Notebook page 27. |

### Session 5 Bag 7 rationale use

When an eligible query relates to the lift, T-041 may use the ten
source-stated rationale records, including:

- dark-gray 1x2 plate with hole — attachment point for the scissor portion;
- white 1x2 tile — smooth track for the rack gear;
- white 1x4 rack gear — moves the scissor up and down;
- black 12-tooth gear / motor / tan 20-tooth gear — source-stated motor
  assembly and rotation transfer;
- green 1L pin — attaches the motor to studs;
- yellow 9L liftarm — scissor arm;
- tan 2x4 platform plate — starts the raising/lowering platform;
- yellow hub — controls the motor.

These are source phrases and rationales, not verified per-team inventory
availability. The tan 2x8 plate and one pin have no rationale; no “why this
part?” response is offered for them.

## 6. Optional lab cards (maximum three)

All three are **coach-led design candidates**, separate from the T-041
child-game release. The material list identifies the source-required assembly
or source-listed occurrences. It is not a verified per-team bag/element
inventory. Each requires coach confirmation of available pieces and safety.

### Lab 1 — Canopy Observation Station (Session 1)

- **Purpose:** use the existing Book 1 tree model to explore a source-stated
  leaf-position change and discuss what the team can observe in different
  rainforest areas.
- **Materials/parts:** existing assembled Book 1 Explore Set tree (source says
  Book 1, Bags 1–2); optional eligible leaf/branch pieces only if present in
  the current team inventory. No extra purchase.
- **Source locators:** `slides-1#s08`–`#s10`; Book 1 `book-1-explore-set`
  occurrences such as `build-text-1#p002-step01.1` (green 16x16 plate),
  `#p002-step01.2` (red 2x2 brick), and steps through pages 2–8.
- **Image references:** reviewed visual-step links include
  `build-visual-1#p006-step04`, `#p007-step05`, `#p008-step06`, and
  `#p009-step07`; early steps include links still `needs_review`. Use only the
  source-page view, not an unreviewed per-part identification.
- **Status:** candidate. Exact image-to-inventory mapping is unresolved.

### Lab 2 — Lift Research Mission (Session 5)

- **Purpose:** operate the existing Bag 7 lift research device and choose a
  research target or observation height using the provided model/program.
- **Materials/parts:** existing assembled Bag 7 Lift Research Device, hub, and
  motor; no new parts are assumed. Ten source-stated rationale occurrences
  identify components such as the rack gear, motor/gear assembly, scissor
  liftarm, and platform plate. The 12- occurrence pilot is **not a complete
  bill of materials**.
- **Source locators:** `build-text-2#p013`–`#p016`; Bag 7 step/session links
  already reviewed for Session 5 outcomes.
- **Image references:** visual-step references include
  `build-visual-2#p039-step05`, `#p040-step06`, `#p042-step10`,
  `#p050-step24`, and `#p051-step27`–`#p051-step29`, subject to their recorded
  review states.
- **Status:** strongest candidate because the session/build links and ten
  rationales are reviewed. Still needs current-team inventory confirmation and
  restored/verified image assets before release.

### Lab 3 — Research Tool Sensor Lab (Session 6)

- **Purpose:** use the existing Bag 8 Hub and Sensor Frame; choose a source-
  supported color trigger and describe what the team wants the research tool
  to notice.
- **Materials/parts:** existing Bag 8 research-device assembly, hub, and color
  sensor. Source occurrences include four light-gray 1x6 bricks, two generic
  1x6 bricks, and one electric color sensor in the “Hub and Sensor Frame”
  sub-build. This is a source occurrence list, not a verified team inventory
  match or complete Bag 8 BOM.
- **Source locators:** `slides-6#s09`–`#s10`;
  `build-text-2#p016`–`#p017`.
- **Image references:** reviewed visual links include
  `build-visual-2#p056-step04` and `#p059-step07`; other Bag 8 links remain
  `needs_review`.
- **Status:** candidate; requires review of source visual locators, current
  inventory availability, and part-image identity.

### Material/image readiness gate for every lab

Each lab record must separately list:

| Field | Requirement |
|---|---|
| `parts_required` | Source label, quantity when source-stated, occurrence/step ID, and match status. |
| `materials_required` | Coach-approved safe materials; distinguish source-required from editorial substitutions. |
| `inventory_status` | `verified_available`, `needs_coach_check`, or `unresolved`; unknown never means available. |
| `source_image_ref` | Exact build visual unit/page/crop locator and review state. |
| `part_image_ref` | T-043 `asset_id`/path only when resolved and reviewed; otherwise explicitly unavailable. |
| `safety_profile` | Hazards, supervision, mitigations, and coach review state. |
| `time_profile` | Label as editorial estimate until checked; no source duration is invented. |

The current checkout has no `data/media/build/parts/` output, and T-046 has zero
reviewed inventory-to-build-concept matches. Therefore source-page visuals can
be cited as build references, but **no per-part inventory image can currently
be claimed as resolved**. A lab stays coach-only/candidate until its image and
availability gates pass.

## 7. Expanded-source inspiration boundary

The six complementary registry families (Rainforest Alliance, WWF Wild
Classroom, PBS Design Squad, Exploratorium, LEGO Build the Change, and Institute
of Play) and the 57-source Extended-Learning-Resources corpus are included as
**coach-only candidate references**. They may help a coach browse themes, but
this draft does not copy their text/images, derive child instructions from
them, or create Session 1–10 crosswalks. T-075 still excludes them from
`child_game_suggestion` by default.

## 8. Design handoff and blockers

- This is a content design plan, not a T-041 implementation or approval of the
  candidate labs.
- T-041 implementation continues to depend on T-022/T-013/T-040 and the
  existing release/ontology seams.
- Before any lab is published: restore or materialize the native T-043 images,
  complete reviewed T-046 inventory mappings for the chosen occurrences, and
  have a coach confirm the team’s actual available pieces and safety.
- The game flows may be implemented with the existing T-041 constraints
  without part-specific answers whenever no verified part/image is available;
  the flow must then ask the coach or continue with a non-build reflection.
