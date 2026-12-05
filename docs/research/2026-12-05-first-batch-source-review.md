# First-Batch Source Review: Six Selected Sources

- **Status:** Research input for owner review. This is **not** a source approval, rights decision, audience approval, ontology import, game-mechanic approval, or implementation authorization.
- **Date:** 2026-12-05
- **Scope:** Unit-level review of the six sources selected for the first review batch:
  1. Rainforest Alliance Environmental Curriculum
  2. WWF Wild Classroom Biodiversity Toolkit
  3. PBS Kids Design Squad
  4. Exploratorium Tinkering Studio and Science Snacks
  5. LEGO Build the Change
  6. Institute of Play (Games and Learning Design Pack)
- **Basis:** Public source pages and the official PDFs/guides listed in each sheet; the existing BIOGLOW content ontology (`0014`), part ontology (`0013`), extended-resource contract (`0016`), and game constraints (`0010` §6–§7; `0003` §5.5).
- **Spec handoff:** [`2026-12-05-first-batch-complementary-source-spec-input.md`](2026-12-05-first-batch-complementary-source-spec-input.md) turns this unit review into a spec-input package for the next spec author.
- **Method:** Public pages were read on 2026-12-05. Where a PDF was publicly available, it was downloaded and text-extracted for exact titles, materials, and stated times. No account-gated content, video content, or visual review was performed. No source file was ingested into the corpus or manifest.
- **Limits:** A blank or `NS` means the source did not state the value in the reviewed page/PDF; it is not an estimate. An `EST` value is an editorial planning estimate and is labelled. Some sites block automated access; those are marked. Licence summaries are a screening aid, not legal advice.

---

## 1. How to read the sheets

Each source gets a **source record**, a **unit table**, and **course/game notes**.

| Column | Meaning |
|---|---|
| `Unit ID` | A temporary review ID, not a production source ID. |
| `Locator` | Exact page or PDF section; enough to re-find the unit. |
| `Audience` | `learner`, `mixed`, `coach`, or `unknown`; candidate value only. |
| `Time` | `NS` = not stated; `EST` = editorial estimate. |
| `Grouping` | Solo, pair, small group, whole class/team, family; `NS` where not stated. |
| `Materials` | Source-stated materials, with `NS` where not stated. |
| `Intent` | Candidate `0014` pedagogical intent values; not an approved annotation. |
| `Structure` | Candidate game/challenge structure from the proposed taxonomy. |
| `T-041` | Whether the unit is directly eligible for the child game flow (`no`, `needs_scope`, or `yes`). |
| `Review` | `candidate` for every row; nothing here is `reviewed` or `approved`. |

**Lane key**

- **T-041** — child game, team inventory only, no score.
- **Coach challenge** — coach-led team activity using household/common/natural materials; separate safety review.
- **Family** — optional caregiver + child activity.
- **Course** — lesson/session content, usually coach-facing or mixed.
- **Game design** — framework or process, not a child-facing game unit.

---

## 2. Summary table

| Source | Best contribution | Units reviewed | Rights posture | First action |
|---|---|---:|---|---|
| Rainforest Alliance | Rainforest subject depth; layers, animals, foods, people, protection | 6 lessons | Free access; copyrighted; terms review | Extract 2 lessons for Session 1/6; check terms |
| WWF Wild Classroom | Biodiversity concepts, species cards, adaptation, role-play, audit | 17 activities/resources | Free access; some sign-in; copyrighted | Manual review because the site blocks automated access |
| PBS Kids Design Squad | Household-material engineering challenges with a strong design process | 5 detailed challenges + 5 named (plus more) | Free access; WGBH/Intel; reproducible sheets | Build a coach challenge card from Watercraft/Paper Table |
| Exploratorium | Mechanisms, cardboard creatures, shadow play, everyday-material phenomena | 6 tinkering projects + 6 Science Snacks | Science Snacks CC BY-NC-SA 4.0; Tinkering guides free educational use | Use Creature Construction + Cardboard Automata as prototypes |
| LEGO Build the Change | Child voice, sustainability challenges, showcase structure, any-material making | 7 packs | Free access; LEGO terms | Use Biodiversity and Climate Change as a course frame |
| Institute of Play | Game design process, six parts of a game, playtest/rollout, seven principles | 1 design pack + tools | CC BY-NC-SA 4.0 | Adapt the six-part frame and playtest loop for BIOGLOW games |

**Headline finding:** none of the six sources is directly T-041-eligible as written. They are **course, coach-challenge, family, or game-design** sources. That is expected: they use worksheets, household materials, water, scissors, hot glue, printed cards, devices, or whole-class role-play. The T-041 child game remains LEGO-inventory-only unless the owner explicitly changes that rule.

---

## 3. Rainforest Alliance Environmental Curriculum

### 3.1 Source record

| Field | Value |
|---|---|
| Source | Rainforest Alliance Environmental Curriculum for Schools |
| URL | https://www.rainforest-alliance.org/environmental-curriculum |
| Type | Free lesson plans, PDFs, videos, worksheets, quizzes |
| Ages | 5–18; this review covers ages 5–8 and 8–11 |
| Rights | Free access; copyrighted; review the curriculum terms before adaptation. Some pages offer a “download your free resource” email form; the PDFs are linked directly on the lesson pages. |
| Terms | https://www.rainforest-alliance.org/kids-teens/terms-of-use/ |
| Visual review | Not performed for the PDFs; text extracted. Images/diagrams may carry meaning not captured here. |
| Review state | `candidate` |

### 3.2 Unit table

| Unit ID | Title and locator | Audience | Time | Grouping | Materials (source-stated) | Intent (candidate) | Structure | T-041 |
|---|---|---|---|---|---|---|---|---|
| RA-58-01 | **Ages 5–8, Lesson 1: What Animals Live in the Rainforest?** — https://www.rainforest-alliance.org/resource-item/what-animals-live-in-the-rainforest-lesson/ | Learner / mixed | NS | Whole class, small group | Videos; animal matching worksheet; picture quiz; word search; coloring pages; math tie-in; art mural supplies | `define_explain`, `orient_recall`, `practice_apply`, `design_create` | `matching`, `sorting`, `story_game` | No — printed worksheets; could adapt with LEGO animals (`needs_scope`) |
| RA-58-02 | **Ages 5–8, Lesson 2: Fruits from the Rainforest** — https://www.rainforest-alliance.org/resource-item/fruits-from-the-rainforest-lesson/ | Learner / mixed | NS | Whole class, small group | Videos; fruit coloring/matching worksheet; true/false quiz; bar chart; fruit printmaking (bananas, oranges, washable paint, plates, paper, aprons, paper towels) | `define_explain`, `practice_apply`, `design_create` | `matching`, `sorting`, `build_challenge` | No — food is not team inventory; paint/allergen/hygiene review required |
| RA-58-03 | **Ages 5–8, Lesson 3: People of the Rainforest** — https://www.rainforest-alliance.org/resource-item/people-of-the-rainforest-lesson/ | Learner / mixed | Art segment 30–40 min; total NS | Whole class, small group | Videos; “My Nature Connection” worksheet; matching quiz; counting-resources game (no winner, cooperative); shoebox diorama (paper, crayons, optional leaves/twigs/brown paper) | `define_explain`, `prompt_discussion`, `practice_apply`, `design_create` | `role_play`, `story_game`, `cooperative_mission` | No — shoebox/printed materials; a LEGO-only diorama could be a `needs_scope` adaptation |
| RA-811-01 | **Ages 8–11, Lesson 1: The Layers of the Rainforest** — https://www.rainforest-alliance.org/resource-item/the-layers-of-the-rainforest-lesson/ | Learner / mixed | NS | Whole class, small group | Video; “Layers of Life” worksheet; quiz; math data/bar chart; four-layer flap poster (construction paper, glue, tape, scissors, animal pictures/leaves/tissue paper) | `define_explain`, `orient_recall`, `practice_apply`, `design_create` | `sorting`, `build_challenge` | No — paper poster; a LEGO layer model is a `needs_scope` adaptation |
| RA-811-02 | **Ages 8–11, Lesson 2: Farming in Harmony with Nature** — https://www.rainforest-alliance.org/resource-item/farming-in-harmony-with-nature-lesson/ | Learner / mixed | NS | Pairs, small groups, whole class | Videos; cut-and-paste farm cards; “Rainforest Crop Relay” (relay/station/whiteboard; pairs, small groups, or class; **awards a point**); quiz; planting calendar; rainfall pictograph; product label | `define_explain`, `prompt_discussion`, `practice_apply`, `design_create` | `relay`, `matching`, `sorting` | No — printed cards; **source-scored**; remove points if adapted |
| RA-811-03 | **Ages 8–11, Lesson 3: How Can We Protect the Rainforest?** — https://www.rainforest-alliance.org/resource-item/how-can-we-protect-the-rainforest-lesson/ | Learner / mixed | NS | Whole class, small group | Videos; “Rainforest Alliance Hero” matching worksheet; quiz; paper-use math; protector badge design; recycling sign | `define_explain`, `prompt_discussion`, `reflect_share`, `design_create` | `matching`, `story_game` | No — printed worksheets; a LEGO “protector badge” build is a `needs_scope` adaptation |

### 3.3 What this source adds

- **Subject depth** for the rainforest layer, animal, food, people, and protection strands. The 5–8 lessons are concrete and visual; the 8–11 lessons add data, argument, and systems.
- **A ready-made “layers” vocabulary**: emergent, canopy, understory, forest floor. This is useful for Session 1 and Session 6.
- **A model of interdependence**: people rely on nature for food, shelter, and medicine, and help care for it in return. This fits the Guide’s philosophy and the “People of the Rainforest” strand.
- **A caution about source scoring**: the 8–11 crop relay explicitly awards a point. It must be adapted to a cooperative, no-score version; do not import the scoring rule.
- **A caution about food**: the 5–8 fruit printmaking uses bananas/oranges and paint. Food is not team inventory, and allergen/hygiene rules apply. Use it as a coach/family activity only, or substitute safe materials.

### 3.4 Course and game use

- **Session 1 — Canopy Connections**: RA-58-01 or RA-811-01 for the four layers; pair with a physical layer model.
- **Session 2 — Creature Creators**: RA-58-01 animal profiles; pair with a creature-building activity.
- **Session 6 — Research Tools**: RA-811-02 planting calendar and rainfall pictograph; pair with an observation/data activity.
- **Session 9 — Team Poster**: RA-811-03 protector badge and pledge; pair with a reflection routine.
- **Game seed**: “Rainforest Layers Sort” — use the RA layer vocabulary with LEGO animals or printed cards; cooperative; no score.
- **Game seed**: “Rainforest Crop Relay” — adapt as a cooperative sort (shade-grown vs full-sun) with no points; use printed cards or LEGO colour-coded crops.

---

## 4. WWF Wild Classroom Biodiversity Toolkit

### 4.1 Source record

| Field | Value |
|---|---|
| Source | WWF Wild Classroom — Teaching Tools About Biodiversity |
| URL | https://www.worldwildlife.org/teaching-resources/toolkits/biodiversity |
| Type | Educator’s resource guide, classroom presentation, activity PDFs, species cards, Kahoot quizzes, video |
| Grades | PreK–2, 3–5, 6–8; some 9–12 |
| Rights | Free access; some downloads may require a sign-in; copyrighted. |
| Access note | The WWF site returned HTTP 403 to automated fetch on 2026-12-05. Details below come from public search-indexed pages and the WWF Educator’s Resource Guide PDF; the toolkit must be reviewed manually in a browser. |
| Visual review | Not performed. |
| Review state | `candidate` |

### 4.2 Unit table

| Unit ID | Title and locator | Grade | Time | Grouping | Materials (source-stated) | Intent (candidate) | Structure | T-041 |
|---|---|---|---|---|---|---|---|---|
| WWF-01 | **Educator’s Resource Guide + Classroom Presentation** — toolkit page; PDF `Educators_ToolKit_BIODIVERSITY_LPR2020.pdf` | 3–8 | NS | Whole class | Guide, slides, discussion prompts | `define_explain`, `prompt_discussion` | `story_game` | No — slides/printables |
| WWF-02 | **Room to Grow** — toolkit page | PreK–2 | NS | Whole class, small group | Art supplies | `design_create`, `reflect_share` | `build_challenge` | No — art materials |
| WWF-03 | **If You Can’t Say Anything Nice...** — toolkit page | PreK–2, 3–5 | NS | Whole class, small group | Vocabulary/emotion cards, discussion | `prompt_discussion`, `reflect_share` | `role_play` | No — SEL/discussion |
| WWF-04 | **Biodiversity Escape Room** — toolkit page | 3–5 | NS | Small group/team | Printable puzzles | `practice_apply`, `prompt_discussion` | `puzzle`, `cooperative_mission` | No — printables; source may use team success |
| WWF-05 | **Conservation Calculations: Species of Asia** — toolkit page | 3–5 | NS | Solo/pairs | Math worksheet | `practice_apply` | `puzzle` | No — printed math |
| WWF-06 | **The “Good Guys” of Ecosystems** — toolkit page | 3–5 | NS | Small group | Animal ID cards | `define_explain`, `prompt_discussion` | `matching` | No — printed cards |
| WWF-07 | **Don’t Judge a Snake by Its Scales** — toolkit page | 3–5 | NS | Whole class | SEL discussion prompts | `prompt_discussion`, `reflect_share` | `role_play` | No — discussion |
| WWF-08 | **Animal Adaptations Presentation + ID Game** — toolkit page | 3–5 | NS | Whole class, small group | Slides; ID game cards | `define_explain`, `practice_apply` | `matching` | No — slides/cards |
| WWF-09 | **The Connections Between Us** — toolkit page | 6–8 | 45–60 min | Whole class | Species role cards, name labels, “Biodiversity Meet and Greet” handout | `prompt_discussion`, `reflect_share`, `practice_apply` | `role_play`, `cooperative_mission` | No — role-play/printed |
| WWF-10 | **This Just In: News Report** — toolkit page | 6–8 | NS | Small group | Living Planet Report facts, presentation supplies | `define_explain`, `design_create` | `role_play` | No — presentation |
| WWF-11 | **The Future of Species** — toolkit page | 6–8 | 30–60 min | Solo/pairs | Graph paper, species data | `practice_apply` | `puzzle` | No — data/graphing |
| WWF-12 | **Biodiversity Audit** — toolkit page | 6–8 | 60–90 min | Small group | Graph paper, data sheet, optional Seek app/device | `practice_apply`, `reflect_share` | `cooperative_mission` | No — outdoor/device |
| WWF-13 | **Biomimicry Design Challenge** — toolkit page | 6–8 | NS | Small group | Design supplies | `design_create`, `reflect_share` | `build_challenge` | No — design materials |
| WWF-14 | **Biodiversity Mosaic** — toolkit page | 6–8 | NS | Whole class | Art supplies | `design_create`, `reflect_share` | `cooperative_mission` | No — art materials |
| WWF-15 | **Measuring Biodiversity: Tech Tactics** — toolkit page | 6–8 | NS | Small group | Data methods; optional devices | `define_explain`, `practice_apply` | `puzzle` | No — data/devices |
| WWF-16 | **Climate Change and Biodiversity** — toolkit page | 6–8, 9–12 | NS | Small group | Species vulnerability data | `define_explain`, `prompt_discussion` | `role_play` | No — data/discussion |
| WWF-17 | **Species ABCs + Wildlife Species Cards** — toolkit/curated pages | PreK–2, 3–5 | NS | Whole class, small group | Printable flashcards; slides; educator guides | `orient_recall`, `define_explain` | `matching` | No — printed cards |

### 4.3 What this source adds

- **Biodiversity as a concept**, not just a list of animals: composition, abundance, distribution, extinction risk.
- **Adaptation** as a physical/behavioural idea, with an ID game.
- **Interdependence** through a role-play (“The Connections Between Us”) and a biodiversity audit.
- **A local observation method**: the Biodiversity Audit can be paired with Seek by iNaturalist; it is 60–90 minutes and can be split across days.
- **A strong inclusion/SEL strand**: “Room to Grow,” “If You Can’t Say Anything Nice...,” and “Don’t Judge a Snake by Its Scales” connect animal value to self-awareness and empathy.
- **Species cards** for low-language matching and display.

### 4.4 Course and game use

- **Session 2 — Creature Creators**: Animal Adaptations presentation + ID game; species cards.
- **Session 3 — Animal Alarm**: The Connections Between Us (role-play) or a simplified web-of-life game.
- **Session 6 — Research Tools**: Biodiversity Audit; pair with a local outdoor observation and a simple data sheet.
- **Session 9 — Team Poster**: Biodiversity Mosaic; collaborative artwork for the poster.
- **Game seed**: “Web of Life” — yarn + species role cards; each child is a species; pass the yarn to show a connection; tug gently; discuss what happens when one link is removed. Cooperative, no score.
- **Game seed**: “Adaptation Match” — match an animal to a physical/behavioural adaptation; use cards or LEGO models.

---

## 5. PBS Kids Design Squad

### 5.1 Source record

| Field | Value |
|---|---|
| Source | PBS Kids Design Squad — engineering challenges |
| URLs | https://pbskids.org/designsquad/ ; challenge sheets historically at `pbs.org/designsquad/parentseducators` |
| Type | Build challenges, videos, activity guides, event guides |
| Ages | Activity Guide: 9–12; Event Guide: grades 3–12; current site has video-first content |
| Rights | Free access; WGBH Educational Foundation/Intel; the Activity Guide says challenge sheets are reproducible; verify current terms. |
| Time | Each Activity Guide challenge is structured as 5 min introduce + 10 min brainstorm/design + 35 min build/test + 10 min discuss = **60 minutes** (source-stated). |
| Visual review | Not performed. |
| Review state | `candidate` |

### 5.2 Unit table

| Unit ID | Title and locator | Audience | Time | Grouping | Materials (source-stated) | Intent (candidate) | Structure | T-041 |
|---|---|---|---|---|---|---|---|---|
| PBS-01 | **Watercraft** — Activity Guide Challenge 1 | Learner 9–12 | 60 min | Pairs/small groups | Water container, duct tape, paper cups, plastic wrap, 10 straws, towels, 25 pennies or 15 washers | `practice_apply`, `design_create`, `reflect_share` | `build_challenge` | No — water/household; coach challenge |
| PBS-02 | **Paper Table** — Activity Guide Challenge 2 | Learner 9–12 | 60 min | Pairs/small groups | Chipboard, heavy book, masking tape, 8 sheets newspaper | `practice_apply`, `design_create`, `reflect_share` | `build_challenge` | No — household; coach challenge |
| PBS-03 | **Zip Line** — Activity Guide Challenge 3 | Learner 9–12 | 60 min | Pairs/small groups | Chipboard, paper cups, ping-pong ball, straws, scissors, hole punch, 4 ft line, tape, washers, skewers | `practice_apply`, `design_create`, `reflect_share` | `build_challenge` | No — household/tools; coach challenge |
| PBS-04 | **Paddle Power** — Activity Guide Challenge 4 | Learner 9–12 | 60 min | Pairs/small groups | Chipboard, water container, duct tape, paper cups, rubber bands, scissors, towels, straws, washers, skewers | `practice_apply`, `design_create`, `reflect_share` | `build_challenge` | No — water/household; coach challenge |
| PBS-05 | **Helping Hand** — Activity Guide Challenge 5 | Learner 9–12 | 60 min | Pairs/small groups | Brass fasteners, corrugated cardboard, rubber bands, sandpaper, scissors, string, tape, toothpicks, skewers, yardstick, bucket | `practice_apply`, `design_create`, `reflect_share` | `build_challenge` | No — tools/household; coach challenge |
| PBS-06 | **Kinetic Sculpture** — Educator’s Guide / Event Guide | Learner 9–12 | EST 60; guide does not state per-challenge time in the extracted copy | Pairs/small groups | Materials vary; see guide | `design_create`, `practice_apply` | `build_challenge` | No — household |
| PBS-07 | **High Rise** — Educator’s Guide | Learner 9–12 | EST 60; guide does not state per-challenge time in the extracted copy | Pairs/small groups | Materials vary; see guide | `design_create`, `practice_apply` | `build_challenge` | No — household |
| PBS-08 | **Rubber Band Car** — Educator’s Guide / Event Guide | Learner 9–12 | EST 60; guide does not state per-challenge time in the extracted copy | Pairs/small groups | Materials vary; see guide | `design_create`, `practice_apply` | `build_challenge` | No — household |
| PBS-09 | **Pop Fly** — Event Guide | Learner 9–12 | EST 60; Event Guide does not state per-challenge time in the extracted copy | Pairs/small groups | Paint stirrers, wooden spool, tape, ping-pong ball | `design_create`, `practice_apply` | `build_challenge` | No — household |
| PBS-10 | **Hidden Alarm** — Educator’s Guide / Event Guide | Learner 9–12 | EST 60; guide does not state per-challenge time in the extracted copy | Pairs/small groups | Battery, wire, buzzer, small container; adult help stripping wire | `design_create`, `practice_apply` | `build_challenge` | No — electrical; coach challenge with supervision |

**Note:** PBS also lists many short DIY videos (Confetti Launcher, Air Cannon, Hovercraft, On Target, Sky Floater, Build an Instrument, Indoor Slingshot, Treasure Grab, etc.) and NASA “On the Moon” challenges (Launch It, Touchdown, Roving on the Moon, Heavy Lifting, On Target, Feel the Heat). They are named candidates, not reviewed units.

### 5.3 What this source adds

- **A repeatable design-process structure**: brainstorm, design, build, test, evaluate, redesign.
- **Exact household-material lists** and a 60-minute shape that fits a club session.
- **Low-cost, high-novelty challenges** that connect to structures, buoyancy, mechanisms, and simple circuits.
- **A model of “many ways to succeed”**, which fits the no-score philosophy better than a single correct build.

### 5.4 Safety notes

- Water challenges need towels, a safe floor, and no water near electronics.
- Scissors, hole punches, skewers, and wire need coach supervision; Hidden Alarm needs adult help stripping wire.
- Pennies/washers are choking hazards; keep them out of mouths and count them.
- Rubber bands can snap; eye protection or caution.
- Do not add heights, hot glue, or power tools without a separate review.

### 5.5 Course and game use

- **Session 5 — Science Helpers**: Watercraft or Paper Table for a buoyancy/structures investigation; connect to the existing lift mechanism.
- **Session 4 — Treehouse Camp**: Paper Table as a “build a platform that holds a creature” challenge.
- **Session 7 — Dream Treehouse**: Zip Line or Paddle Power for a “get the creature home” challenge.
- **Session 8 — Team Model**: Kinetic Sculpture or High Rise for a team build.
- **Game seed**: “Canopy Keep-Up” — adapt Paper Table into a canopy that holds a LEGO creature above the table; cooperative, test-and-revise, no score.
- **Game seed**: “Seed Travelers” — adapt Zip Line/Launch It into a seed-dispersal challenge; measure distance, not points.

---

## 6. Exploratorium Tinkering Studio and Science Snacks

### 6.1 Source record

| Field | Value |
|---|---|
| Source | Exploratorium Tinkering Studio Projects; Exploratorium Science Snacks |
| URLs | https://www.exploratorium.edu/tinkering/projects ; https://www.exploratorium.edu/snacks |
| Type | Project guides, activity guides, materials lists, videos, book pairings |
| Grade bands | Vary by project: PreK–K, K–2, 3–5, 6–8, 9–12 |
| Rights | **Science Snacks:** CC BY-NC-SA 4.0. **Tinkering Studio:** free to download/use; the Cardboard Automata guide states noncommercial educational reprint permission with copyright notice. Treat as free educational use, not a blanket open licence; verify per guide. |
| Visual review | Not performed for the PDFs; text extracted. |
| Review state | `candidate` |

### 6.2 Unit table

| Unit ID | Title and locator | Grade band | Time | Grouping | Materials (source-stated) | Intent (candidate) | Structure | T-041 |
|---|---|---|---|---|---|---|---|---|
| EXP-01 | **Cardboard Automata** — https://www.exploratorium.edu/tinkering/projects/cardboard-automata | 3–5, 6–8, 9–12 | NS | Solo/pairs | Small cardboard box (~6x6), 6 mm foam sheet for cams/followers, skewers, paper straw, masking tape, scissors, hot glue gun/glue, washers/nuts, pencil, nail/screw, decoration materials | `practice_apply`, `design_create`, `reflect_share` | `build_challenge`, `cause_and_effect` | No — hot glue/skewers; coach challenge with adult supervision |
| EXP-02 | **Creature Construction** — https://www.exploratorium.edu/tinkering/projects/creature-construction | PreK, K–2, 3–5 | NS | Solo/pairs/small group | Thin cardboard boxes (cereal, tissue, paper towel tubes), scissors, drawing supplies; no glue; slotted construction | `design_create`, `practice_apply`, `reflect_share` | `build_challenge`, `free_play` | No — cardboard/scissors; coach/family challenge |
| EXP-03 | **Shadow Skyline** — https://www.exploratorium.edu/tinkering/projects/shadow-skyline | PreK, K–2 | NS | Solo/pairs/small group | Flashlight/phone light, stackable objects (boxes, jars, mugs, blocks), interesting shadow makers (utensils, toys, figurines, baskets, containers), wall/sheet/poster paper | `design_create`, `practice_apply`, `prompt_discussion` | `free_play`, `story_game` | No — household/light; coach/family |
| EXP-04 | **Balancing Sculptures** — https://www.exploratorium.edu/tinkering/projects/balancing-sculptures | NS | NS | Solo/pairs | Ordinary objects, wire, balancing materials; see project page | `design_create`, `practice_apply` | `build_challenge`, `cause_and_effect` | No — household; coach challenge |
| EXP-05 | **Chain Reaction** — https://www.exploratorium.edu/tinkering/projects/chain-reaction | NS | NS | Small group | Everyday materials and found objects; see project page | `design_create`, `practice_apply` | `build_challenge`, `cause_and_effect` | No — household; coach challenge |
| EXP-06 | **Circuit Boards** — https://www.exploratorium.edu/tinkering/projects/circuit-boards | NS | NS | Solo/pairs | Batteries, lights, buzzers, motors, switches, common objects; see project page | `practice_apply`, `design_create` | `build_challenge`, `cause_and_effect` | No — electrical; coach challenge with supervision |

**Science Snacks examples** (library at https://www.exploratorium.edu/snacks; K–5 collection at https://www.exploratorium.edu/snacks/collection/snacks-k-5; CC BY-NC-SA 4.0):

| Unit ID | Title | Phenomenon | Use |
|---|---|---|---|
| EXP-SS-01 | Outdoor Shadows | Light/shadow | Session 1 canopy/light; pair with Shadow Skyline |
| EXP-SS-02 | See Inside a Seed | Seeds/plants | Session 2/6; rainforest plants |
| EXP-SS-03 | Secret Bells | Sound | Session 3 animal communication; sound map |
| EXP-SS-04 | Make Your Own Rainstick | Sound/rain | Session 3 rainforest soundscape |
| EXP-SS-05 | Parachute Plummet | Air/gravity | Session 5/7 seed dispersal or treehouse drop |
| EXP-SS-06 | Balancing Ball | Air pressure | Session 5/7 cause-and-effect |

### 6.3 What this source adds

- **Mechanisms with everyday materials**: cams, levers, linkages, axles, frames. This is the closest bridge from LEGO mechanism knowledge to cardboard.
- **Cardboard creature construction** with slots, no glue, and interchangeable parts. It is ideal for “Creature Creators” and “Team Model.”
- **Shadow play** with ordinary objects, which is cheap, inclusive, and story-rich.
- **A project library** with grade bands and materials lists, plus book pairings (Not a Box, Be a Maker, Flashlight, Duck! Rabbit!, Let’s Make Faces) for family/literacy.
- **Science Snacks** as a large, openly licensed phenomenon library; select by phenomenon rather than by title.

### 6.4 Safety notes

- Cardboard Automata uses a **hot glue gun** and sharp skewers/nail. Adult supervision is required; consider tape-only or low-temperature glue alternatives.
- Creature Construction uses scissors; thin cardboard can be cut by children with coach supervision.
- Shadow Skyline uses a flashlight/phone; check phone privacy and battery.
- Circuit Boards may use batteries, motors, and small parts; review electrical safety.
- No water/electricity combination; no heights.

### 6.5 Course and game use

- **Session 1 — Canopy Connections**: Shadow Skyline + Outdoor Shadows for light/canopy; Creature Construction for canopy creatures.
- **Session 2 — Creature Creators**: Creature Construction; combine parts into hybrid animals; tell a story.
- **Session 5 — Science Helpers**: Science Snacks (balance, air, water) and Cardboard Automata for mechanisms.
- **Session 7 — Dream Treehouse**: Cardboard Automata + Chain Reaction for a moving treehouse; Shadow Skyline for atmosphere.
- **Game seed**: “Creature Automata” — build a cardboard creature whose head or wing moves via a cam; explain the motion; no score.
- **Game seed**: “Shadow Habitat” — build a shadow scene with household objects and tell a creature’s story; family-friendly.

---

## 7. LEGO Build the Change

### 7.1 Source record

| Field | Value |
|---|---|
| Source | LEGO Build the Change — free challenge packs |
| URL | https://www.lego.com/sustainability/buildthechange/courses |
| Type | Lesson plans, slide presentations, speakers’ notes, videos, printables, facilitator guides, showcase plans |
| Ages | 7–12 (some 7–12+) |
| Rights | Free access; LEGO terms; downloads may require a form/account. |
| Visual review | Not performed. |
| Review state | `candidate` |

### 7.2 Unit table

| Unit ID | Pack and locator | Age | Time | Grouping | Materials (source-stated) | Intent (candidate) | Structure | T-041 |
|---|---|---|---|---|---|---|---|---|
| BTC-01 | **Playful Cities Challenge** — courses page | 7–12+ | 45 min+ | Whole group/small groups | Slides, speaker notes, printable challenge/description cards, facilitator guide; any materials from pen/paper to cardboard/glue to LEGO; no LEGO required | `design_create`, `prompt_discussion`, `reflect_share` | `build_challenge`, `cooperative_mission` | No — any materials; coach challenge |
| BTC-02 | **Designing Places for People** — courses page | 7–12 | 5 × 45 min | Whole group/small groups | Presentations, speaker notes, videos, printable cards for schools/parks/museums/train stations, 18 minifigure characters; any materials | `design_create`, `prompt_discussion`, `reflect_share` | `build_challenge`, `role_play` | No — any materials; coach challenge |
| BTC-03 | **Playful Schools Challenge** — courses page | 7–12+ | 45 min+ | Whole group/small groups | Slides, speaker notes, educator guide; any materials; no LEGO required | `design_create`, `prompt_discussion`, `reflect_share` | `build_challenge` | No — any materials; coach challenge |
| BTC-04 | **Think Outside The Bus (mini-lesson)** — courses page | 7–12 | 60 min | Whole group/small groups | Lesson plan; any nearby materials | `define_explain`, `design_create`, `reflect_share` | `build_challenge` | No — any materials; coach challenge |
| BTC-05 | **Biodiversity and Climate Change** — courses page | 7–12 | 4 × 45 min + 90-min Showcase Day | Whole group/small groups | Lesson plans, template for local session, showcase plan; no LEGO required | `define_explain`, `design_create`, `prompt_discussion`, `reflect_share` | `build_challenge`, `cooperative_mission` | No — any materials; coach challenge |
| BTC-06 | **Human Impact: Saving Today’s Dinosaurs** — courses page | 7–12 | 5 × 45 min + 90-min Showcase Day | Whole group/small groups | Lesson plans, bird case studies, showcase plan; any materials; no LEGO required | `define_explain`, `design_create`, `prompt_discussion`, `reflect_share` | `build_challenge` | No — any materials; coach challenge |
| BTC-07 | **A Future Without Waste** — courses page | 7–12 | 5 × 45 min + 90-min Showcase Day | Whole group/small groups | Lesson plans, showcase plan; materials reclaimed from trash; no LEGO required | `define_explain`, `design_create`, `prompt_discussion`, `reflect_share` | `build_challenge`, `cooperative_mission` | No — reclaimed materials; coach challenge |

### 7.3 What this source adds

- **A ready-made challenge frame**: immerse → imagine → build → share. This fits the Guide’s session flow and the “one small build challenge” shape.
- **Child voice**: the programme is explicitly about children expressing ideas for a better future and sharing them with others.
- **A showcase structure**: the 90-minute Showcase Day is a useful model for Session 10 or a family event.
- **Any-material making**: several packs explicitly say no LEGO is required and allow paper, cardboard, glue, or reclaimed materials. This is the strongest “household materials” permission in the batch.
- **Biodiversity and climate content**: the closest pack to BIOGLOW; 4 lessons plus a showcase.

### 7.4 Course and game use

- **Session 1/4/7**: Playful Cities or Designing Places for People for a “habitat for people and nature” challenge.
- **Session 4/7**: Biodiversity and Climate Change for a multi-session arc; use one lesson, not the whole course.
- **Session 9/10**: Showcase Day structure for the poster/model share; adapt to the club’s reviewing event.
- **Game seed**: “Build a Playful Habitat” — use the Designing Places for People character cards to give a creature a want/need; build a habitat from any materials; share.
- **Game seed**: “Change the Story” — use the Human Impact bird case studies to inspire a creature whose habitat changed; build a solution.

---

## 8. Institute of Play — Games and Learning Design Pack

### 8.1 Source record

| Field | Value |
|---|---|
| Source | Institute of Play — Q Design Pack: Games and Learning (2013/2014) |
| URL | https://clalliance.org/institute-of-play/ |
| Direct PDF | https://clalliance.org/wp-content/uploads/2020/02/Design-Pack-Games-And-Learning.pdf |
| Type | 52-page design pack, templates, game design process, playtest tools |
| Audience | Educators, game designers, professional developers; not a child-facing activity |
| Rights | **CC BY-NC-SA 4.0** |
| Review state | `candidate` |

### 8.2 Unit table

| Unit ID | Section/tool | Locator | What it gives | Use in BIOGLOW | T-041 |
|---|---|---|---|---|---|
| IOP-01 | **Setting the Groundwork** | pp. 4–8 | Why games and game design are valuable; engagement and learning | Coach rationale; not a child activity | No — framework |
| IOP-02 | **Intro to Game Design** | pp. 9–15 | Game design is iterative, collaborative, participatory, intentional; six parts of a game | Shared vocabulary for game creation | No — framework |
| IOP-03 | **Six Parts of a Game** | p. 12 | Goal, Challenge, Core Mechanics, Components, Rules, Space | Direct template for the BIOGLOW game recipe | No — framework |
| IOP-04 | **Game Design Process** | pp. 19–20 | Spark, Define, Ideate, Prototype, Playtest & Iterate, Rollout; phase work times | Coach/child co-design loop | No — framework |
| IOP-05 | **Game Design Process Organizer** | pp. 20–21 | Track a game from spark to rollout | Project memory / design log | No — framework |
| IOP-06 | **Game Idea Generator** | pp. 23–24 | Connect learning goals to game ideas | Generate candidate mechanics from a session objective | No — framework |
| IOP-07 | **Parts of a Game Template** | p. 27 | Fill in goal, challenge, mechanics, components, rules, space | Game recipe worksheet | No — framework |
| IOP-08 | **Playtest Guide + Reflection** | pp. 29–32 | How to playtest, observe, and reflect | Coach formative review; not child assessment | No — framework |
| IOP-09 | **Game Roll-Out Checklist** | p. 34 | Materials, roles, rules, timing, facilitation | Session/event checklist | No — framework |
| IOP-10 | **Game Play Reflection + Classroom Observation + Teacher Reflection** | pp. 36–46 | Post-play reflection and observation templates | Use only as coach reflection; **do not score children** | No — framework |
| IOP-11 | **Seven Game-Like Learning Principles** | Institute of Play page | Everyone is a participant; failure is reframed as iteration; learning feels like play; learning happens by doing; feedback is immediate and ongoing; challenge is constant; everything is interconnected | Design principles for every BIOGLOW game | No — framework |

### 8.3 What this source adds

- **A complete game-design vocabulary**: goal, challenge, core mechanics, components, rules, space. This is more useful than a list of game titles because it lets the team design new games from the session concept.
- **A process**: Spark → Define → Ideate → Prototype → Playtest & Iterate → Rollout. This maps well to a club project and to the “Make it mine” flow.
- **A playtest culture**: test early, test often, revise. This aligns with the Guide’s facilitator stance and the “failure is iteration” value.
- **Seven principles** that are close to BIOGLOW’s philosophy: everyone participates, failure is iteration, learning feels like play, learning by doing, immediate feedback, constant challenge, everything interconnected.

### 8.4 Adaptation caution

The design pack comes from a school context and uses language such as “win,” “assessment,” and “learning metrics.” For BIOGLOW:

- Replace “win” with a **cooperative end condition** or “stop when…”.
- Do not use the observation/reflection templates to score or judge children; use them as **coach reflection** and **game improvement** notes.
- Do not import the school’s assessment metrics; the child game remains no-score and no-progress-judgement.
- Keep the six parts, the process, and the playtest loop; drop the assessment framing.

### 8.5 Course and game use

- **Session 8 — Team Model**: use the six parts and the design process to help the team design a game about their model.
- **Session 10 — Prepare for Your Event**: use the playtest/rollout checklist to rehearse the game with a partner.
- **Game seed**: “Game Design Lab” — each child picks a session concept, fills in the six parts with 2–3 choices per part, builds a paper prototype, and playtests with a partner. No score; one open item.

---

## 9. Cross-source synthesis

### 9.1 What the six collectively cover

| Need | Covered by | Strength |
|---|---|---|
| Rainforest subject content | Rainforest Alliance; WWF | Layers, animals, foods, people, protection, biodiversity, adaptation |
| Biodiversity observation | WWF Biodiversity Audit; Exploratorium Shadow/Outdoor; Seek (referenced) | Local, outdoor, data-friendly |
| Household-material engineering | PBS; Exploratorium; Build the Change | Structures, water, mechanisms, cardboard, any-material making |
| Game design | Institute of Play | Six parts, process, playtest, principles |
| Child voice and showcase | Build the Change | Challenge frame, showcase day, real-world purpose |
| Inclusion/SEL | WWF; Exploratorium grade bands; Institute of Play principles | Empathy, participation, multiple entry points |
| Family/literacy | Exploratorium book pairings; Build the Change family share | Story + making + optional home extension |

### 9.2 Candidate ontology mapping

| Source | `source_use` | Audience | Typical intents | Material class | Game structure | Time band | Rights state |
|---|---|---|---|---|---|---|---|
| Rainforest Alliance | `curriculum_subject` | `learner`, `mixed` | `define_explain`, `orient_recall`, `practice_apply`, `design_create` | `printed_paper`, `household_consumable` (food/paint) | `matching`, `sorting`, `build_challenge` | `NS` / `20_40` for art segments | `free_access_review_required` |
| WWF Wild Classroom | `curriculum_subject`, `optional_learner_activity` | `learner`, `mixed` | `define_explain`, `prompt_discussion`, `practice_apply`, `design_create` | `printed_paper`, `digital` | `matching`, `role_play`, `puzzle`, `cooperative_mission` | `30_60`, `60_90`, `NS` | `free_access_review_required` |
| PBS Design Squad | `optional_learner_activity` | `learner`, `mixed` | `practice_apply`, `design_create`, `reflect_share` | `household_reusable`, `household_consumable` | `build_challenge` | `40_plus` (60 min) | `free_access_review_required` |
| Exploratorium Tinkering | `optional_learner_activity` | `learner`, `mixed` | `practice_apply`, `design_create`, `reflect_share` | `household_reusable`, `household_consumable` | `build_challenge`, `free_play`, `cause_and_effect` | `NS` / `20_40` EST | `mixed_open_and_free` |
| Exploratorium Science Snacks | `optional_learner_activity` | `learner`, `mixed` | `practice_apply`, `define_explain` | `household_reusable`, `household_consumable` | `build_challenge`, `cause_and_effect` | `NS` / `10_20` EST | `open_license` (CC BY-NC-SA) |
| Build the Change | `optional_learner_activity`, `game_inspiration` | `learner`, `mixed` | `design_create`, `prompt_discussion`, `reflect_share` | `household_reusable`, `household_consumable`, `team_inventory` | `build_challenge`, `cooperative_mission` | `40_plus`; `90+` showcase | `free_access_review_required` |
| Institute of Play | `game_inspiration`, `coach_practice` | `coach` | `design_create`, `practice_apply`, `reflect_share` | `printed_paper`, `mixed` | `turn_based`, `cooperative_mission`, `puzzle` | `NS` (design process) | `open_license` (CC BY-NC-SA) |

### 9.3 Candidate session inserts

These are candidate, not approved Guide crosswalks.

| Session | Candidate use | Why it fits | Boundary |
|---|---|---|---|
| 1 — Canopy Connections | RA-58-01 or RA-811-01; EXP-03 Shadow Skyline; EXP-SS-01 Outdoor Shadows | Layers, light, canopy, observation | Do not replace the Guide’s biodiversity/canopy sequence |
| 2 — Creature Creators | WWF-08 Animal Adaptations; EXP-02 Creature Construction; WWF-17 species cards | Animal features, adaptation, creative construction | No invented BIOGLOW outcomes |
| 3 — Animal Alarm | WWF-09 The Connections Between Us; EXP-SS-03 Secret Bells; EXP-SS-04 Rainstick | Interdependence, sound, communication | Role-play is a supplement, not the session |
| 4 — Treehouse Camp | BTC-01 Playful Cities or BTC-02 Designing Places for People; PBS-02 Paper Table | Shelter, place, structure | Household lane; safety review |
| 5 — Science Helpers | PBS-01 Watercraft or PBS-02 Paper Table; EXP-01 Cardboard Automata; EXP-SS-06 Balancing Ball | Buoyancy, structures, mechanisms | Keep the existing lift-mechanism evidence intact |
| 6 — Research Tools | WWF-12 Biodiversity Audit; RA-811-02 planting calendar; EXP-SS-02 See Inside a Seed | Observation, data, seasons | Outdoor/device review; no required account |
| 7 — Dream Treehouse | BTC-05 Biodiversity and Climate Change (one lesson); EXP-01 Cardboard Automata; EXP-05 Chain Reaction | Design, mechanism, climate | Do not import the whole course |
| 8 — Team Model | IOP-02/03/04 six parts and process; PBS-06 Kinetic Sculpture or PBS-07 High Rise | Game design, team build, iteration | No new T-041 mechanics |
| 9 — Team Poster | WWF-14 Biodiversity Mosaic; RA-811-03 protector badge; IOP-10 reflection | Collaborative art, reflection, pledge | No scoring |
| 10 — Prepare for Your Event | BTC-05 Showcase Day; IOP-08/09 playtest and rollout | Rehearsal, share, reflect | Family participation optional |

### 9.4 Candidate game seeds from this batch

| Seed | Source combination | Materials | Mechanic | Why it is fun | Lane |
|---|---|---|---|---|---|
| **Canopy Keep-Up** | PBS-02 Paper Table + RA layers | Newspaper/cardboard tubes, tape, a LEGO creature | Build a freestanding canopy that holds a creature above the table for 10 seconds; test/revise | Wobbly, dramatic, visible success | Coach challenge |
| **Creature Automata** | EXP-01 + WWF-08 | Cardboard box, skewers, straw, tape, foam/card cam, decoration | Build a creature whose part moves via a cam; explain the motion | Magic-motion payoff; connects to gears/axles | Coach challenge |
| **Camouflage Cards** | WWF-08 + EXP-02 | Paper, crayons, natural materials, a paper/LEGO creature | Design a background, hide a creature, partner finds it; discuss adaptation | Hide-and-seek + art + “aha” | T-041 if LEGO-only; else coach/family |
| **Rainforest Layers Sort** | RA-58-01/RA-811-01 | Animal cards or LEGO models; four zones | Sort animals into layers and explain one choice each | Fast, talkative, physical sorting | T-041 if LEGO; else coach |
| **Seed Travelers** | PBS-03 Zip Line/Launch It + RA-58-02 fruits | Paper, straws, cotton, tape, target | Design a seed that travels far or lands on target; test/redesign | Self-competition, surprising flights | Coach challenge |
| **Web of Life** | WWF-09 + yarn | Species cards, yarn | Each child is a species; pass yarn to show connections; tug gently | Physical, visual, memorable | Coach challenge |
| **Build a Playful Habitat** | BTC-02 + EXP-02 | Character cards, cardboard, any materials | Give a creature a want/need; build a habitat; share | Empathy + open building | Coach/family |
| **Game Design Lab** | IOP-03/04 | Paper, pen, 10 LEGO pieces | Fill six parts; build a paper prototype; playtest with a partner | Children become designers; ownership | Coach challenge (design) |
| **Rainforest Crop Relay (no-score)** | RA-811-02 | Printed crop cards, two posters | Cooperative sort shade-grown vs full-sun; no points | Movement, discussion, sorting | Coach challenge |
| **Shadow Habitat** | EXP-03 + EXP-SS-01 | Flashlight, household objects, wall/sheet | Build a shadow scene; tell a creature story | Atmospheric, low-cost, inclusive | Family/coach |

### 9.5 Household-material safety card (candidate)

Use this one-page check before any household-material activity:

- **Age/parts:** small parts, pennies, washers, beads — choking hazard; coach counts and stores.
- **Cutting:** scissors, hole punches, skewers, nails — coach-only or supervised; no craft knives.
- **Hot glue:** adult-only; low-temperature glue or tape alternative.
- **Water:** towels, safe floor, no water near electronics; empty and dry after.
- **Electricity:** batteries only; no mains; inspect wires; adult help.
- **Food:** no food in T-041; for family activities, check allergens, hygiene, and handwashing.
- **Outdoor:** identify plants; no unknown berries/leaves; sun/insect precautions; leave-no-trace.
- **Accessibility:** offer seated, one-handed, low-vision, non-speaking, and low-reading alternatives.
- **Cleanup:** separate reusable vs consumable; store reusable materials; recycle/compost where safe.

### 9.6 Gaps and unknowns

| Source | Unknowns to resolve |
|---|---|
| Rainforest Alliance | Total lesson time; group size; full materials list for each lesson; standards alignment; exact terms for adaptation; some downloads may require email. |
| WWF | Site blocks automated access; exact PDF contents and page counts; sign-in requirements; time for many activities; whether Kahoot requires student devices/accounts. |
| PBS | Current PBS page is video-first; official guide URLs may have moved; exact reproduction terms; some challenges need materials not in the Activity Guide. |
| Exploratorium | Per-guide licence for Tinkering Studio projects; total time; materials for Balancing Sculptures/Chain Reaction/Circuit Boards; hot-glue alternatives; grade band for some projects. |
| Build the Change | Download/registration mechanism; exact pack contents and print requirements; whether the 45-minute timing includes setup; LEGO terms for adaptation. |
| Institute of Play | Which tools are appropriate for a club vs a school; how to remove assessment/win language without losing the design process; time to run a full design cycle with children. |

---

## 10. Recommended next actions

1. **Rights check.** Manually review the terms for Rainforest Alliance, WWF, PBS, Exploratorium Tinkering Studio, Build the Change, and Institute of Play. Record `rights_state`, attribution text, and adaptation permission per source.
2. **Create a candidate unit register.** Add the ~50 units above to a JSON/YAML register with `unit_id`, `source_id`, `locator`, `audience`, `time`, `grouping`, `materials`, `intent`, `structure`, `T-041`, `rights_state`, `review_state`. Keep every row `candidate`.
3. **Pilot one course insert.** Start with Session 1 (Rainforest Alliance layers + Shadow Skyline) or Session 5 (PBS Paper Table + Exploratorium mechanisms). Run it as a coach-led session, not a child-facing release.
4. **Pilot one game seed.** Build a paper prototype of **Canopy Keep-Up** or **Creature Automata**. Playtest with 2–4 children; record what was fun, what was confusing, and what needed adaptation. No scoring.
5. **Write the household-material lane decision.** Confirm that household/common materials are a separate coach/family lane, T-041 remains inventory-only, and safety/availability review is required.
6. **Approve ontology 1.3 fields.** If approved, add `material_class`, `setting`, `group_pattern`, `supervision_level`, `game_structure`, `scoring_policy`, `game_mechanic`, `adaptation`, `time_band`, `source_use`, `rights_state`, and `locale_availability` as an additive schema review.
7. **Do not create implementation tickets yet.** Source approval, rights, audience, and pilot evidence come first.

---

## Appendix A — Exact URLs used

| ID | URL |
|---|---|
| RA curriculum | https://www.rainforest-alliance.org/environmental-curriculum |
| RA 5–8 L1 | https://www.rainforest-alliance.org/resource-item/what-animals-live-in-the-rainforest-lesson/ |
| RA 5–8 L2 | https://www.rainforest-alliance.org/resource-item/fruits-from-the-rainforest-lesson/ |
| RA 5–8 L3 | https://www.rainforest-alliance.org/resource-item/people-of-the-rainforest-lesson/ |
| RA 8–11 L1 | https://www.rainforest-alliance.org/resource-item/the-layers-of-the-rainforest-lesson/ |
| RA 8–11 L2 | https://www.rainforest-alliance.org/resource-item/farming-in-harmony-with-nature-lesson/ |
| RA 8–11 L3 | https://www.rainforest-alliance.org/resource-item/how-can-we-protect-the-rainforest-lesson/ |
| RA terms | https://www.rainforest-alliance.org/kids-teens/terms-of-use/ |
| WWF biodiversity toolkit | https://www.worldwildlife.org/teaching-resources/toolkits/biodiversity |
| WWF 3–5 curated collection | https://www.worldwildlife.org/resources/teaching-resources/curated-collections/biodiversity-grades-3-5/ |
| WWF species cards | https://www.worldwildlife.org/resources/teaching-resources/wildlife-species-cards/ |
| WWF educator guide PDF | https://c402277.ssl.cf1.rackcdn.com/educators_toolkit_files/96/toolkit_files/original/Educators_ToolKit_BIODIVERSITY_LPR2020.pdf |
| PBS Design Squad | https://pbskids.org/designsquad/ |
| PBS challenge sheets (historical path) | https://pbs.org/designsquad/parentseducators |
| Exploratorium Tinkering | https://www.exploratorium.edu/tinkering/projects |
| Exploratorium Science Snacks | https://www.exploratorium.edu/snacks |
| Exploratorium K–5 Snacks | https://www.exploratorium.edu/snacks/collection/snacks-k-5 |
| Exploratorium Creature Construction | https://www.exploratorium.edu/tinkering/projects/creature-construction |
| Exploratorium Shadow Skyline | https://www.exploratorium.edu/tinkering/projects/shadow-skyline |
| Exploratorium Cardboard Automata | https://www.exploratorium.edu/tinkering/projects/cardboard-automata |
| Exploratorium Story Time + Tinkering | https://www.exploratorium.edu/tinkering/our-work/story-time-tinkering |
| Build the Change courses | https://www.lego.com/sustainability/buildthechange/courses |
| Build the Change landing | https://www.lego.com/en-us/sustainability/children/build-the-change |
| Institute of Play | https://clalliance.org/institute-of-play/ |
| Institute of Play Games and Learning PDF | https://clalliance.org/wp-content/uploads/2020/02/Design-Pack-Games-And-Learning.pdf |

## Appendix B — Review-state legend

| State | Meaning in this document |
|---|---|
| `candidate` | Selected for review; no approval of source, rights, audience, intent, or use. |
| `NS` | Not stated in the reviewed source. |
| `EST` | Editorial estimate; not a source-stated value. |
| `source-scored` | The source includes points, winning, or a scored outcome; do not import into BIOGLOW. |
| `needs_scope` | Could be adapted to T-041 only with an explicit owner-approved scope change. |
| `T-041: no` | Not eligible for the child game flow as written. |
| `T-041: yes` | Directly eligible under current rules (none of these six units is). |

---

**No source was approved, ingested, or added to the manifest. No spec, ticket, glossary, or ontology file was modified. The six sources remain candidates for owner review.**
