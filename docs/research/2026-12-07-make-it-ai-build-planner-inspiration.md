# make-it.ai as inspiration for a child-safe build planner

- **Date:** 2026-12-07
- **Status:** research note; external product review only. No design, ticket, spec, code, or data changed.
- **Question:** What product model, interaction pattern, and output contract does make-it.ai use (idea → design → component list → build instructions → iterate), and which parts are worth borrowing for a child-safe build planner for ages 7–15?
- **Method:** Read official pages directly (`make-it.ai`, `/about`, `/guides`, `/blog`, `/marketplace`, `/levels`, `/course/electronics`, `/sitemap.xml`, `/robots.txt`) on 2026-12-07. Claims are recorded as product claims. Close analogues checked only to separate genuine novelty: Tumbly Blocks, BrickGPT ("LegoGPT"), LEGO Builder, PBS Design Squad.
- **Rights:** Summary only. No text, images, SVGs, code, or assets copied. All links are to public pages.

## 1. What make-it.ai is

A "Text to Device" generator for DIY electronics, scoped by its own copy to smart-home and interactive-electronics builds ([homepage](https://make-it.ai), [about](https://make-it.ai/about)). It is not a CAD tool and not a mechanical-design tool: the team's own review says it is "not good for huge, weird projects with lots of custom mechanics or things that do not use microcontrollers" and "not a replacement for CAD or mechanical engineering" ([top-ai-tools-for-diy](https://make-it.ai/blog/top-ai-tools-for-diy)).

The public product surface is thin: a landing page, `/levels`, `/guides`, `/blog`, `/marketplace`, and two courses. `/robots.txt` disallows `/creation` and `/my-projects`, so the actual generator output is behind auth and was not observable. There is **no public sample generation transcript**.

## 2. The claimed output contract

The three-step model is stated as: describe the idea in plain English → "receive diagrams, component lists, code, and instructions" → "build & iterate" by following instructions and flashing code "with one click" ([homepage](https://make-it.ai)).

| Contract slot | What the product claims to return | Source |
|---|---|---|
| Plan | A "complete buildable plan" from a free-text description, in about two minutes | [homepage](https://make-it.ai), [top-ai-tools-for-diy](https://make-it.ai/blog/top-ai-tools-for-diy) |
| Component list | Full parts list with names and quantities; swappable by the user | [smart-home-without-coding](https://make-it.ai/guides/smart-home-without-coding), [top-ai-tools-for-diy](https://make-it.ai/blog/top-ai-tools-for-diy) |
| Diagram | Wiring diagram showing "exactly where each wire connects" | [smart-home-without-coding](https://make-it.ai/guides/smart-home-without-coding) |
| Build steps | Step-by-step instructions "from breadboard to working device" | [smart-home-without-coding](https://make-it.ai/guides/smart-home-without-coding) |
| Code | Firmware for the stated board, uploadable as-is | [smart-home-without-coding](https://make-it.ai/guides/smart-home-without-coding) |
| Iterate | Swap parts, re-flash, debug from error output; clone and modify marketplace projects | [top-ai-tools-for-diy](https://make-it.ai/blog/top-ai-tools-for-diy) |
| Personalization | Declared skill tier (Beginner → Expert) changes how instructions are written | [levels](https://make-it.ai/levels) |

**Iteration is the weakest slot.** The site describes iterating as component substitution and code re-flashing, not as revising the plan from build feedback. The stronger "revise" loop lives in the guides as human-authored troubleshooting ("LED is always on → your threshold is probably too high") and a "Make It Your Own" variations section, not as a generator capability ([auto-nightlight](https://make-it.ai/guides/arduino-auto-nightlight)).

## 3. The de facto artifact shape (from a worked guide)

`/guides/arduino-auto-nightlight` is the clearest rendered example of the output contract and is more useful than the marketing copy:

1. **What You'll Need** — item, quantity, plain-language descriptor, colour/band hint, and a note that a starter kit probably already contains them.
2. **Know Your Components** — one short primer per part, including polarity and the "why two resistors" reasoning.
3. **Wiring** — numbered steps with **exact placement coordinates** (e.g. hole `e5`/`e8`) and an explicit statement of which two parts share a column.
4. **The Code** — two stages: read-only instrument first, then the behaviour, so the learner measures before deciding.
5. **Calibration** — a procedure to find the threshold that suits *their* parts and room.
6. **Troubleshooting** — symptom → likely cause → specific check, as a table of observable failures.
7. **Make It Your Own** — bounded extensions with the smallest possible code delta.

This structure — parts → primer → coordinates → instrument → calibrate → diagnose → extend — is the most directly reusable thing on the site.

## 4. Demonstrated vs claimed

| Claim | Status | Evidence |
|---|---|---|
| Generates a buildable plan from plain English | **Claimed**; no public transcript | [homepage](https://make-it.ai) |
| "Turns your ideas into physical devices" | **Claimed**; scoped down by the team to electronics only | [about](https://make-it.ai/about), [top-ai-tools-for-diy](https://make-it.ai/blog/top-ai-tools-for-diy) |
| Community marketplace with "hundreds of projects you can clone" | **Claimed** in blog; the marketplace page rendered "Browse 0 DIY electronics projects" at fetch time | [top-ai-tools-for-diy](https://make-it.ai/blog/top-ai-tools-for-diy), [marketplace](https://make-it.ai/marketplace) |
| 662 original projects from 367 makers, with aggregate dataset | **Partly demonstrated**: methodology and an aggregate XLSX are published; no row-level data, self-labelled | [state-of-maker-projects](https://make-it.ai/blog/state-of-maker-projects-may-2026) |
| "No subscription fees" | **Contradicted** by the same team's "free tier with a paid plan for more generations" | [homepage](https://make-it.ai), [top-ai-tools-for-diy](https://make-it.ai/blog/top-ai-tools-for-diy) |
| "We don't harvest data" | **Narrow**: the sentence is about the built device ("your device talks only to you"), while the planner plainly aggregates prompts | [homepage](https://make-it.ai), [state-of-maker-projects](https://make-it.ai/blog/state-of-maker-projects-may-2026) |
| Kit cost median $139, steep drop-off above $200 | **Claimed** from its own dataset | [state-of-maker-projects](https://make-it.ai/blog/state-of-maker-projects-may-2026) |
| Explicit low-voltage safety envelope with refusal | **Demonstrated** in prose; not shown as a product gate | [smart-home-without-coding](https://make-it.ai/guides/smart-home-without-coding) |

The honesty in the "what it is not good for" section and the published methodology is itself a pattern worth copying: a planner earns trust by naming its failure envelope.

## 5. What transfers to a child-safe build planner

### 5.1 The five-slot contract, with a named ladder

Borrow the shape — plan, materials list, ordered steps, iterate, cost — but make the **materials list a ladder with provenance**, which make-it.ai does not have. Its BOM is a shopping list: buy these parts, swap if you like. Our ladder is `curriculum inventory → supplement LEGO substitutes → household/upcycled`, and every row needs a source state (in stock / substitutable / not allowed) plus a reason. This is the single largest upgrade over the source.

### 5.2 Placement precision, not step prose

The guide's best feature is that a step says *where*, in coordinates, and *which* other part shares that location ([auto-nightlight](https://make-it.ai/guides/arduino-auto-nightlight)). A LEGO analogue is: "the 2×4 plate spans columns 3–6 of the tan layer, studs up, overhanging the free corner by one." Vagueness in placement is what makes generated brick instructions fail, so this is a perception contract, not a tone choice.

### 5.3 Instrument → calibrate → diagnose

The guide teaches the learner to read a raw value, find their own threshold, and only then add behaviour. Transfer: have the child *count, sort, or measure* the inventory before building, then check the count against the plan. Troubleshooting as **symptom → cause → check** transfers directly ("the tower leans → the base is one stud short on the left → count the 2×4s under the front edge"). This is also how a coach can verify a step without a camera.

### 5.4 Declared skill tier changes the text, not the model

`/levels` states that the AI tailors instructions to the chosen tier: Beginner = no soldering, few components, simple wiring; Expert = custom PCBs, advanced protocols ([levels](https://make-it.ai/levels)). The transferable idea is that **one plan yields several renderings**: same build, different step granularity, vocabulary, and amount of reading. For ages 7–15 that means at least two bands (e.g. 7–10, 11–15) with different step counts and reading load, not a single "kid" mode.

### 5.5 Cost and finish-time as first-class plan fields

The homepage leads with "build a $200 gadget for $30", guides print an approximate total (~$15), and the dataset treats kit price as the real gate — median $139, "drop-off above $200 is steep" ([homepage](https://make-it.ai), [smart-home-without-coding](https://make-it.ai/guides/smart-home-without-coding), [state-of-maker-projects](https://make-it.ai/blog/state-of-maker-projects-may-2026)). Transfer: every plan should show **what it costs to complete from where the family actually is**, i.e. "you have 41 of 47 parts; the 6 missing are covered by substitutes; spend = £0" is a stronger contract than a shopping list. Add a finish-time estimate; the kids content already advises "an hour is plenty" and notes teenagers lose focus after two hours ([arduino-projects-with-kids](https://make-it.ai/blog/arduino-projects-with-kids)).

### 5.6 Bounded personalization instead of open chat

The kid-facing copy splits roles explicitly ("your job is doing the wiring and coding, their job is the fun part") and sets session length by age ([arduino-projects-with-kids](https://make-it.ai/blog/arduino-projects-with-kids)). That is closer to the interaction we want than the generator: a small number of bounded choices inside a plan the child can actually finish.

## 6. What does not transfer

| Non-transfer | Why |
|---|---|
| **Code generation and one-click flashing** | Core to make-it.ai, irrelevant to a brick planner. Any "cloud flash" framing is a liability we should not mirror. |
| **Electronics BOM semantics** | Resistor values, tolerances, polarity, and pin assignments have no analogue in a LEGO inventory. Only the *row shape* (item, qty, descriptor, substitute) transfers. |
| **Marketplace / clone economy** | Claimed but publicly empty at fetch time, and a clone/modify surface is the wrong social model for children. |
| **Mains-voltage safety framing** | The hazard class (120/240 V) is irrelevant; what transfers is only the *pattern* of declaring an envelope and refusing outside it. |
| **Difficulty tiers as a proxy for child safety** | Beginner→Expert describes adult soldering skill. It says nothing about reading level, choking hazards, supervision, frustration, or session length — all of which a 7–15 planner must model explicitly. |
| **"No cloud / no data harvesting" as positioning** | The claim is about the finished device, not the planning service, and the planner demonstrably aggregates prompts. For a child product, privacy must be a mechanism (retention, deletion, no free-text persistence), not a badge. |
| **Aesthetic claims** | "Physical devices" and generated diagrams look impressive; nothing on the site demonstrates buildability for a novice. Treat generated output as a draft needing verification. |

## 7. Close analogues, only to fix the novelty line

| Product | What it actually does | What it means for us |
|---|---|---|
| **Tumbly Blocks** | Photo of the brick pile → inventory → new design from only those bricks → age-sized steps (2–3 yrs: 2–3 steps/≤10 bricks; 10–13: 6–9 steps/≤160 bricks), spoken steps, camera check per step, print as picture book. Claims 121 designs; 117 passed its own checks; typical 22 pieces/4 steps; own lab test scored AI designs ~4/10 for recognisability vs 5.5–7 for human-picked builds; explicitly "simple and blocky". | This is the **closest analogue and the real bar**. Inventory-first, age-banded, step-checked generation is *not* novel. Our novelty has to be the **curriculum inventory as the first rung**, the substitution ladder with provenance, and the learning/session frame. Its honest reporting of failure rates is a model for our own claims. Sources: [blocks](https://tumbly.ai/blocks/), [custom-instructions](https://tumbly.ai/blocks/custom-instructions/) |
| **BrickGPT ("LegoGPT")** | Research system generating physically stable brick structures from text via next-brick prediction with physics validity checks and rollback; outputs assembly sequences, assemblable by hand or robot arm; 47k-structure dataset. No inventory constraint, no cost, no child framing. | Establishes that text→stable-assembly is a solved-ish research primitive. Do **not** rebuild it. Borrow only the *validity-check-and-rollback* idea: every generated step must pass a connection/support check before it is shown. Source: [arXiv 2505.05469](https://arxiv.org/abs/2505.05469) |
| **LEGO Builder app** | Official 3D instructions for sets the family already owns; zoom/rotate, save progress, Build Together with a shared PIN, Missions for select themes. Cannot design from a loose pile. | The reference for **rendering quality and co-build ergonomics**. Its limits are the opportunity: set-bound, no substitution, no re-planning. Sources: [lego.com/builder-app](https://www.lego.com/en-us/builder-app), [Google Play](https://play.google.com/store/apps/details?id=com.lego.legobuildinginstructions) |
| **PBS Design Squad** | Human design-process frame: define the need → brainstorm → design (NUF test: new, useful, feasible) → build → test/evaluate → redesign loop → share. Materials-agnostic, challenge-led, explicitly normalises failure. | The **pedagogy** we should keep. Note it has no plan artifact and no inventory; it is a loop, not a contract. Its `share` step is a better ending than make-it.ai's "flash and done". Sources: [pbskids.org/designsquad](https://pbskids.org/designsquad/), [Design Squad design-process clip](https://www.pbs.org/video/design-squad-nation-bike-trailer/) |

**Novelty verdict.** Idea → plan → component list → steps → iterate is not novel; make-it.ai and Tumbly both occupy it. What is genuinely unoccupied is the combination of: (a) **curriculum set inventory as the mandatory first rung**, (b) an **explicit substitution ladder with source state and coach confirmation**, (c) **session/learning-objective framing** rather than a one-off gadget, and (d) **rights-clean, human-verified build facts** with page-level provenance. The moat is the corpus and the gates, not the generation.

## 8. Implications for boboalego

1. **Adopt the artifact shape, reject the shopping-list BOM.** Plan → materials ladder (in stock / substitute / household) → ordered steps → build check → revise → cost-to-complete. Every materials row carries provenance and a confidence state, consistent with our existing substitution policy that nothing auto-swaps.
2. **Make the plan's success condition "finishable from what is on the table".** Show `have / need / covered by substitute / missing`, and price only the remainder. Treat a non-zero spend as a warning, not a default.
3. **Two renderings per plan, not two products.** Same build, age-banded step granularity and reading load; keep the count/sort/measure warm-up for younger bands.
4. **Steps must be verifiable.** Each step needs a check the child or coach can perform without a camera (count, colour, span, wobble), mirroring the guide's symptom→cause→check table.
5. **Iterate = revise the plan, not swap the part.** Offer two or three bounded "make it different" moves (change the story, add a moving part, use the household rung) and keep a build log, rather than an open chat.
6. **State the envelope.** Publish what the planner refuses (mains, tools, hazardous household items) and route it to a coach — this is the one safety pattern make-it.ai gets right.

## 9. Open questions

- Does the generator actually produce placement-level steps, or only prose? Not observable publicly; our contract should not assume it does.
- Should the substitution ladder be visible to the child, the coach, or both? Tumbly hides checks behind the camera; we have no camera, so the coach is the verifier.
- What is our finish-time ceiling per band? make-it.ai's cost data suggests a hard ceiling matters more than average cost; we need the equivalent for attention.

## 10. Primary sources

- make-it.ai: [homepage](https://make-it.ai), [about](https://make-it.ai/about), [levels](https://make-it.ai/levels), [marketplace](https://make-it.ai/marketplace), [guides](https://make-it.ai/guides), [electronics course](https://make-it.ai/course/electronics), [sitemap](https://make-it.ai/sitemap.xml), [robots.txt](https://make-it.ai/robots.txt)
- Worked artifact: [Build an Auto-Nightlight](https://make-it.ai/guides/arduino-auto-nightlight), [Smart Home Without Coding](https://make-it.ai/guides/smart-home-without-coding)
- Product claims and limits: [Top AI Tools for DIY](https://make-it.ai/blog/top-ai-tools-for-diy), [State of Maker Projects, May 2026](https://make-it.ai/blog/state-of-maker-projects-may-2026)
- Child-facing content: [Arduino Projects With Kids](https://make-it.ai/blog/arduino-projects-with-kids), [5 Arduino Projects With Your Kids](https://make-it.ai/blog/fun-arduino-projects-with-kids), [First Projects With an Arduino Kit](https://make-it.ai/blog/first-projects-with-arduino-kit)
- Analogues: [Tumbly Blocks](https://tumbly.ai/blocks/), [Tumbly custom instructions](https://tumbly.ai/blocks/custom-instructions/), [Tumbly parents' guide](https://tumbly.ai/parents/), [BrickGPT paper](https://arxiv.org/abs/2505.05469), [LEGO Builder app](https://www.lego.com/en-us/builder-app), [PBS Design Squad](https://pbskids.org/designsquad/)
