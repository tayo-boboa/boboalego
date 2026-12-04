# Part vocabulary, affordances and semantic ontology

**Research date:** 2026-12-04
**Question:** Given 277 printed element IDs, how do we build a **taxonomy vocabulary** with descriptions rich enough for the assistant to understand a part, deduce **how it is used in the steps**, and reason about **what it can be used for**?

**Status:** Research basis for approved spec `docs/spec/0013-part-vocabulary-and-semantic-ontology.md`; implementation issues #44/#45 are tracked. Builds on `2026-12-04-part-inventory-assets-and-crisp-extraction.md`, `2026-12-04-part-taxonomy-from-text-builds.md` and `2026-12-04-book2-text-instructions.md`. The seed artifact remains in gitignored `data/media/`.

## Verdict

**A part taxonomy that only stores a name and a `used_in_step` edge is a lookup table, not understanding.** The assistant needs four distinct kinds of knowledge, and it must know which kind it is using:

1. **What it is** — identity + intrinsic attributes (category, colour, dimensions, geometry, connection interfaces, limitations).
2. **What it can do** — *affordances*: capabilities derived from those attributes by explicit, named rules (stack, span, rotate, transmit rotation, sense colour, …).
3. **What it is doing here** — *function in this build*: the grounded role of a part occurrence in a step or sub-assembly ("forms the wing", "links the motor to the lift arm").
4. **What else it could do** — *idea uses*: open-ended possibilities, bounded by the inventory and labelled `extra`, never presented as a build fact.

The agent can **deduce** layers 2 and 3 from reviewed layer-1 facts; it can only **suggest** layer 4. Keeping those claim types separate is what lets the same vocabulary support strict, source-grounded build help *and* creative Idea Lab work without the two contaminating each other.

**Recommendation:** model this as a **pragmatic typed graph** (SQLite/JSON as system of record) with a **SKOS/JSON-LD export**. Store capabilities and roles as *claims* with a `claim_type`, a rule id, and provenance — not as bare strings. Do not start with a full OWL reasoner; the rule table is the reasoner for the queries this product actually needs.

## 1. Why labels + usage edges are not enough

The current corpus can already say:

> `element 306201` → `brown 2x2 brick` → used in step 5.

That answers "which part?" but not the questions a child actually asks:

- *What is this piece?* → needs a child-level description and an analogy.
- *What does it do?* → needs affordances ("bricks stack and hold weight").
- *Why is it here?* → needs a function-in-build ("it makes the tree trunk taller").
- *Can I use a different piece?* → needs capability comparison + limitations.
- *What else can I build with it?* → needs idea uses, clearly labelled as not-in-the-instructions.

A flat type+colour+dimension key collapses all of these into a label. The taxonomy therefore needs a **semantic profile** per concept, and the ontology needs a way to distinguish **possibility** (affordance) from **actual use** (function) from **suggestion** (idea).

## 2. The four knowledge layers

| Layer | Question answered | Example (`tan 20-tooth gear`) | Source / derivation | Claim type |
|---|---|---|---|---|
| **1. Intrinsic** | What is it? | tan gear, 20 teeth, axle hole, 1 stud thick | text + reviewed image/manual | `source_stated` / `reviewed` |
| **2. Affordance** | What can it do? | transmit rotation, change speed/torque, change axis when meshed | category + geometry + named rule | `derived` |
| **3. Function in build** | What is it doing here? | transfers the motor's spin to the rack gear in the lift | step prose + relations | `source_stated` / `reviewed` |
| **4. Idea use** | What else could it do? | make a spinning sign, a car axle, a windmill | inventory-bounded generation | `idea_starter` |

The layers are deliberately ordered: **affordance is a property of the part; function is a property of the occurrence; idea use is a property of the play session.** A gear always *can* transmit rotation (layer 2), but in step 13 it *is* transferring motor rotation (layer 3), and a child *could* use another gear to make a spinner (layer 4).

## 3. Claim types and the grounding contract

Every populated field or relation carries a `claim_type`:

| `claim_type` | Meaning | May the assistant state it as fact? | Labelling |
|---|---|---|---|
| `source_stated` | Printed/written in a source document | Yes, with citation | none |
| `reviewed` | Human-checked against source or physical part | Yes, with citation | none |
| `derived` | Deterministic result of reviewed attributes + a named rule | Yes, **with the rule and inputs**, and only if the inputs are reviewed | "I worked this out because…" |
| `idea_starter` | General LEGO possibility for open-ended play | **No** — present as a suggestion | must show `Extra idea` |
| `unverified` | Proposed, not checked | **No** | ask coach / do not answer |

Rules:

- A **derived** claim is only as good as its inputs. If category or geometry is `needs_review`, the capability is `needs_review` too.
- A **function-in-build** claim must cite a step record or a reviewed assembly observation. Never infer "this is the wing" from a capability.
- An **idea use** must be inventory-bounded, labelled `extra`, and must not contradict a grounded function ("you could use the hub as a doorstop" is nonsense even though it is heavy).
- If the assistant cannot tell which layer a question is about, it should answer the grounded layer first and offer the speculative layer as an explicit extra.
- No runtime vision and no open web at answer time; the capability rules and descriptions are precomputed and stored.

This keeps the "strict grounding / low confidence → ask your coach" requirement intact while still letting the assistant *understand* and *explain*.

## 4. Intrinsic attributes needed for reasoning

Descriptions must include the properties that actually drive deduction, not just a pretty label:

| Attribute group | Fields | Why it matters |
|---|---|---|
| Identity | `element_id`, `design_id?`, `project_id` | stable reference; design id only if catalogue/reviewed |
| Category | `category`, `subcategory`, `qualifiers` | selects the affordance rule |
| Colour | `colour` (+ aliases) | description, sorting, matching, idea use |
| Dimensions | `width × depth × height` in studs, plus plate-height | span/stack/space reasoning |
| Geometry | `studs_top`, `anti_studs_bottom`, `holes`, `axle_holes`, `pin_holes`, `studs_on_side`, `curve`, `slope_angle`, `round`, `clip`, `hinge` | connection and motion affordances |
| Connection | `connects_to`: stud, anti-stud, pin, axle, clip, hinge | substitution and assembly reasoning |
| Material/role cues | `is_electronic`, `is_figure`, `is_decorative` | separates structure from motor/sensor/figure |
| Limitations | e.g. "no top studs", "angled face is not a stud", "gear only meshes with matching pitch" | prevents over-generalised advice |
| Description | short, Sprout, Builder, `what_it_does`, `why_here`, analogy | child-facing understanding |

The seed leaves most of these unknown on purpose. The point is that the schema has a place for them, and the affordance layer refuses to fire until the inputs it needs are reviewed.

## 5. Capability vocabulary (controlled)

A small controlled list is enough to cover this set and keeps the reasoner testable.

| Group | Capabilities |
|---|---|
| **Physical / structural** | `stack`, `span`, `layer`, `enclose`, `support_load`, `base`, `smooth_surface`, `finish`, `curve`, `round_corner`, `incline`, `span_opening`, `round_form`, `lever`, `lift`, `slide` |
| **Connection** | `stud_connect`, `stud_connect_underside`, `pin_connect`, `axle_connect`, `clip_connect`, `pivot`, `hinge`, `align`, `join`, `fasten`, `retain`, `space`, `set_axis` |
| **Mechanical** | `transmit_rotation`, `change_axis`, `change_speed`, `change_torque`, `drive`, `convert_rotation_to_linear`, `bear_rotation`, `deflect` |
| **Electrical / programmable** | `actuate`, `control`, `power`, `connect_port`, `sense_colour`, `detect`, `trigger` |
| **Representational** | `show_colour`, `represent_person`, `represent_organic`, `represent_animal`, `role_play`, `tell_story`, `decorative_curve` |

Capabilities are **verbs about the part**, not sentences. Sentences are rendered per audience from templates, so Sprout and Builder wording can be reviewed independently.

## 6. Affordance rules (category → capability)

These are the rules the seed embeds. They are **general LEGO semantics derived from the reviewed category**, not source-stated build facts, so every output is `derived` + `needs_review` until signed off.

| Rule | Category | Affords | Typical roles | Rationale |
|---|---|---|---|---|
| `AFF-STRUCT-01` | brick | stack, support_load, enclose, stud_connect, build_wall | structure, wall, base, mass | studs on top, tubes underneath |
| `AFF-PLATE-01` | plate | span, layer, stud_connect, base | structure, surface, base, layer | one-third height; spans and locks layers |
| `AFF-TILE-01` | tile | smooth_surface, finish, show_colour, stud_connect_underside | surface, decoration, finish | no top studs |
| `AFF-SLOPE-01` | slope | incline, deflect, roof, transition | surface, roof, shape | angled face changes level |
| `AFF-ARCH-01` | arch | span_opening, bridge, decorative_curve | structure, opening, decoration | spans a gap, leaves space below |
| `AFF-PANEL-01` | panel | enclose, wall, surface, show_colour | structure, wall, surface | tall thin face |
| `AFF-CYL-01` | cylinder | round_form, rotate, support, decorative | structure, decoration, round_shape | round cross-section |
| `AFF-TECH-01` | technic connector | pin_connect, axle_connect, join, align, pivot | fastener, joint, frame | joins through holes, can set angle |
| `AFF-PIN-01` | pin | pin_connect, fasten, pivot, align | fastener, joint | passes through aligned holes |
| `AFF-AXLE-01` | axle | axle_connect, transmit_rotation, set_axis, align | fastener, transmission, axis | cross-shape locks into axle holes |
| `AFF-BUSH-01` | bush | retain, space, bear_rotation | fastener, spacer | grips axle, sets distance |
| `AFF-BEAM-01` | beam | span, support_load, pin_connect, frame | structure, frame, arm | long part with holes |
| `AFF-GEAR-01` | gear | transmit_rotation, change_speed, change_torque, change_axis | transmission | teeth mesh; ratio changes speed/torque |
| `AFF-RACK-01` | rack_gear | convert_rotation_to_linear, lift, slide | transmission, mechanism | straight gear converts spin to a line |
| `AFF-LIFT-01` | lift_arm | lever, lift, link, pivot | mechanism, arm | pivots and links the mechanism |
| `AFF-MOTOR-01` | motor | actuate, drive, rotate | actuator, power_source | turns an axle on command |
| `AFF-HUB-01` | hub | control, power, connect_port | controller, power_source | runs program, powers, reads sensors |
| `AFF-SENSOR-01` | colour_sensor | sense_colour, detect, trigger | sensor | reports colour to the hub |
| `AFF-FIG-01` | minifigure | represent_person, role_play, tell_story | figure, character | stands in for a person/character |

**Limitations** are part of the rule, not an afterthought. Examples: a tile has no top studs, so it cannot connect on top; a slope's angled face is not a stud; a gear only transmits to a mating gear of matching pitch; a colour sensor reports colour, not distance; a motor needs power and a command from the hub. Limitations are what stop the assistant from over-generalising a true capability into false advice.

## 7. Function in build (what it is doing here)

Affordance says what a part *can* do; function says what it *is doing* in this occurrence. The text builds already contain the raw material:

- assembly verbs: `place`, `attach`, `connect`, `push`, `insert`, `rotate`, `slide`, `lift`;
- spatial predicates: `on top of`, `under`, `in front of`, `behind`, `left`, `right`, `inside`;
- mechanism prose: "add a motor to power the lift", "transfer the rotation from the motor to the rack gear", "push the axle into the center of the cylinder";
- sub-build names: Black and White Flying Creature, Colorful Flying Creature, Amphibious Creature, Lift Research Device, Hub and Sensor Frame.

A `FunctionClaim` should record:

```json
{
  "subject": "occurrence:bk2:lift-research-device:step13:gear-tan-20",
  "role": "transmission",
  "goal": "transfer motor rotation to rack gear",
  "capabilities_used": ["transmit_rotation", "change_speed"],
  "step": 13,
  "sub_build": "Lift Research Device",
  "claim_type": "source_stated",
  "evidence": {"doc_id": "build-text-2", "page": 14, "text_span": "transfer the rotation from the motor to the rack gear"},
  "review_state": "needs_review"
}
```

What is derivable now vs later:

| Function signal | Book 1 | Book 2 | Status |
|---|---|---|---|
| Step order / bag / group | yes | yes (after parser fixes) | derivable |
| Sub-build membership | n/a | 5 sub-builds | derivable |
| Assembly verbs + spatial predicates | yes (~71 records unresolved) | yes (~126 unresolved) | needs role-resolution pass |
| "Why" clauses ("to power the lift") | sparse | explicit in the lift build | extract with a targeted pattern list |
| Function labels per occurrence | no | no | needs the pass above + review |

The honest position: function-in-build is **not** auto-derived today. The corpus supports it, but it needs a role-resolution pass that is separate from the vocabulary skeleton.

## 8. Description model — written for understanding

A description is not one string. Store separate, reviewable fields:

```json
{
  "short": "tan 20-tooth gear",
  "sprout": "a tan gear with lots of teeth. It passes a turning motion along.",
  "builder": "Tan Gear, 20 Tooth (element 6581712). Axle hole; meshes with other gears.",
  "what_it_does": "It changes how fast or how strongly something turns.",
  "why_here": "It carries the motor's spin to the rack gear that lifts the model.",
  "analogy": "like the teeth on a zipper passing the turn along",
  "limitations": ["only works when its teeth mesh with another gear", "needs an axle through the centre"],
  "aliases": ["tan 20 tooth gear", "20-tooth tan gear"]
}
```

Rules:

- **Source priority:** source text wording → printed catalogue → reviewed vision → manual. Never infer a name from the element ID alone.
- **Audience variants are separate records**, not runtime string concatenation, so Sprout and Builder wording can be reviewed independently.
- **`what_it_does` is a capability summary; `why_here` is a function claim.** Do not merge them: one is general, one is build-specific.
- **`limitations` is mandatory** for any part with a non-obvious constraint (tiles, slopes, gears, sensors).
- **Unknown is explicit:** `category=unknown`, `colour=unknown`, `dimensions=unknown`, `capabilities=[]` with `review_state=needs_review` — not a null that looks like a bug.
- **Analogies are optional and reviewable**; they are an understanding aid, not a fact about the part.

## 9. Worked reasoning examples

**"What is this brown 2×2 brick?"**
→ Layer 1: `brown 2x2 brick` (source-stated text), 4 studs, element id.
→ Layer 2: stack, support_load, stud_connect (derived `AFF-STRUCT-01`).
→ Sprout: "A brown brick with four bumps. You can stack it and it holds things up."
No step citation needed; this is intrinsic.

**"Why is the gear here?"**
→ Layer 3: step 13 of the Lift Research Device, role `transmission`, goal "transfer the motor's rotation to the rack gear" (source-stated, cite page).
→ Layer 2 supports the explanation: gear teeth mesh and change speed/torque.
→ Answer cites the step; the capability sentence is marked as derived.

**"Can I use a 2×4 brick instead of a 2×2?"**
→ Compare layer-2 capabilities: both are bricks and stack; the 2×4 spans more.
→ State the limitation: it is longer, so it may not fit the same space.
→ Do **not** claim the build will still work; say "try it and check the space — the instructions use the 2×2."
This is exactly the "what it can be used for in terms of understanding" behaviour: the agent reasons from shared capability + constraint, not from a hard-coded substitution table.

**"What else can I build with the hub?"**
→ Layer 4 only. Inventory-bounded, labelled `Extra idea`, e.g. "a colour-sorting machine".
→ Never present it as part of the BIOGLOW build; never invent a part the team does not own.

**"What does the colour sensor do?"**
→ Layer 2: `sense_colour`, `detect`, `trigger`.
→ Layer 3 if a step uses it: "it tells the hub which colour it sees."
→ Analogy: "like an eye that notices colour."

## 10. Ontology schema

### Classes

| Class | Identity | Purpose |
|---|---|---|
| `PartElement` | `(project_id, element_id)` | physical part in a colour, as printed |
| `PartDesign` | `(project_id, design_id)` | mould/shape independent of colour |
| `PartCategory` | `category_id` | controlled type hierarchy |
| `Colour` | `colour_id` | controlled colour vocabulary |
| `Dimensions` | value object | stud dimensions + height |
| `Geometry` | value object | studs, holes, curves, slope, clips, hinges |
| `Capability` | `capability_id` | controlled affordance vocabulary |
| `AffordanceRule` | `rule_id` | category → capabilities + rationale + limitations |
| `FunctionalRole` | `role_id` | structure, transmission, sensor, … |
| `Description` | `(part_id, audience)` | short / sprout / builder / functional |
| `Alias` | `alias_id` | source wording |
| `FunctionClaim` | `(occurrence_id, role)` | what this occurrence is doing here |
| `IdeaUse` | `(part_id, idea_id)` | labelled open-ended suggestion |
| `Claim` | `claim_id` | base: type, confidence, rule, evidence, review |
| `Build` / `Project` | `project_id` | BK1, BK2, core set |
| `Bag` / `Group` / `SubBuild` | scoped keys | physical and logical build scoping |
| `Step` | `(project_id, sub_build, step)` | usage location |
| `Image` | `image_id` | native crop / thumbnail |
| `Provenance` | — | source, page, bbox, method, confidence, review |

### Properties

| Property | Domain → Range | Card. | Claim type |
|---|---|---|---|
| `is_a` | PartElement → PartCategory | 1 | reviewed |
| `has_colour` | PartElement → Colour | 1 | reviewed |
| `has_dimensions` | PartElement → Dimensions | 0..1 | reviewed |
| `has_geometry` | PartElement → Geometry | 0..1 | reviewed |
| `has_capability` / `affords` | PartElement → Capability | 0..* | derived |
| `derived_by` | CapabilityClaim → AffordanceRule | 1 | derived |
| `has_limitation` | PartElement → Limitation | 0..* | reviewed/derived |
| `has_description` | PartElement → Description | 0..* | reviewed |
| `has_alias` | PartElement → Alias | 0..* | source_stated |
| `functions_as` | PartOccurrence → FunctionalRole | 0..* | source_stated/reviewed |
| `pursues_goal` | FunctionClaim → AssemblyGoal | 0..1 | source_stated/reviewed |
| `uses_capability` | FunctionClaim → Capability | 0..* | derived |
| `used_in_step` | PartOccurrence → Step | 0..* | source_stated |
| `within_group` | Step → Group | 1 | source_stated |
| `within_sub_build` | Step → SubBuild | 0..1 | source_stated |
| `supplied_by` | PartElement → Bag/Group | 0..* | reviewed |
| `quantity_in_build` | PartElement → integer | 1 | source_stated |
| `same_design_as` | PartElement ↔ PartElement | 0..* | catalogue |
| `variant_of` | PartDesign → PartDesign | 0..1 | catalogue |
| `attached_to` / `placed_on` | PartOccurrence → PartOccurrence | 0..* | source_stated |
| `left_of` / `right_of` / `behind` / `in_front_of` | PartOccurrence → PartOccurrence | 0..* | source_stated |
| `repeat_of` | PartOccurrence → PartOccurrence | 0..* | source_stated |
| `precedes` | Step → Step | 0..1 | source_stated |
| `suggests_use` | PartElement → IdeaUse | 0..* | idea_starter |
| `constrained_by` | IdeaUse → Inventory/Safety | 1 | rule |
| `evidenced_by` | Claim → Provenance | 1 | all |

### Constraints

- Every `PartElement` has exactly one `Colour` and one `Category` (or explicit `unknown`).
- A `CapabilityClaim` with an unreviewed category/geometry cannot be promoted above `needs_review`.
- `FunctionClaim` must cite a step/occurrence; it cannot be derived from capability alone.
- `IdeaUse` must be inventory-bounded, `claim_type=idea_starter`, and labelled `extra`.
- Unknown values are explicit, never silent nulls.
- Keys are project-scoped; BK1 and BK2 never share concepts, sub-builds, or bag manifests.
- No inferred design IDs, official names, colours, counts, or capabilities beyond a named rule.
- `same_design_as` requires a design ID; do not derive it from the element ID without a catalogue or review.

### Serialization

- **System of record:** SQLite tables (or typed JSON artifacts) matching the classes above.
- **Vocabulary export:** SKOS (`prefLabel`, `altLabel`, `broader`, `narrower`) for categories, colours and capabilities.
- **Graph export:** JSON-LD with a context mapping the classes/properties above; claims keep `claim_type` and `rule_id`.
- **OWL/RDFS:** optional; only if a query needs class inference. The rule table already provides the deduction this product needs.

## 11. What the corpus supports now

**Book 2 text now exists** (`bioglow-building-instrction-Text-2.pdf`): **265 pieces, 104 steps, bags 4–8, groups 1–21, 5 sub-builds**. That closes the previous "Book 2 has no text companion" gap.

| Field | Book 1 | Book 2 | Inventory (277 parts) |
|---|---|---|---|
| Source text | yes (63 steps / 184 pieces) | **yes** (104 steps / 265 pieces) | CSV + native PDF |
| Fully specified `(type, colour, dims)` concepts | 46 | 69 | 0 |
| Union concepts | — | — | **112** (3 shared) |
| Part occurrences | 193 | 286 | 761 pieces |
| Category | 10 parsed types | 6 parsed types; prose adds axle/pin/bush/motor/hub/sensor/lift-arm | 8 categories across concepts |
| Colour | 7 parsed; tan/light-brown/dark-brown/light-green dropped | 9 parsed | 277 suggestions; **123 ≥ 0.6** |
| Description | not joined to element IDs | not joined | 0/277 |
| Capability (derived) | 46 concepts via category rules | 69 concepts via category rules | needs category join |
| Function in build | needs role pass | needs parser fixes + role pass | n/a |
| Used-in-step | text (needs role pass) | text (needs parser fixes) | n/a |
| Supplied-by | step ranges known | group ranges known | per-part allocation still 0 |

The corpus supports **layer 1** well and **layer 2 by rule**. **Layer 3** is derivable from prose but not yet extracted. **Layer 4** is generation, not extraction, and must stay labelled.

### Text vocabulary the parser still misses

Book 2 prose introduces parts the current `_PART_TYPES` does not classify: **lift-arm, axle, pin, bush/bushing, rack gear, motor, hub, colour sensor, axle/pin connector, beam**. Until these are added, the affordance rules for `MOTOR`, `HUB`, `SENSOR`, `AXLE`, `PIN`, `BUSH`, `RACK`, `LIFT` cannot fire from parsed text. This is a **vocabulary gap**, not a missing-source gap.

Book 2 pp. 1–2 are a **source-stated glossary** for exactly these terms (axle, pin, lift-arm, gear, axle/pin connector, bush), and the lift/sensor pages describe the motor, hub and colour sensor. The seed carries this as:

- `glossary.book_2` — 11 source-stated definitions with page provenance;
- `semantic_supplement` — 10 functional parts (motor, hub, colour sensor, axle, pin, bush, lift-arm, rack gear, technic connector, gear). Each keeps the definition as `source_stated`, the capabilities as `derived` from a named rule, and `review_state=needs_review`.

This is the bridge that lets the assistant explain the Technic/electronic parts *before* the parser is extended; the supplement is not a substitute for fixing `_PART_TYPES`.

### Parser/schema gaps that block layer 3

| # | Gap | Effect | Fix |
|---|---|---|---|
| 1 | sub-build step collision | 104 steps collapse to 31 | add `sub_build` to `StepRecord`; key = `(project, sub_build, step, substep)` |
| 2 | `Bag 0.` read as a bag header | 34 records land in bag 0 | treat as supplement, not section |
| 3 | "Bag 1" typo in first build section | first creature's bag wrong | map by summary group/sub-build; flag typo |
| 4 | minifigure groups missed | Park Ranger / Santa's Elf lost | separate `minifigure_group` namespace |
| 5 | group 21 missing | Hub/Sensor group lost | handle Bag 8 |
| 6 | numbered list items read as steps | 227 records vs 104 steps | scope step headers / sequence-check |
| 7 | `book` never set | Book 2 records `book=None` | set from document |
| 8 | role/why clauses not extracted | no function-in-build | add role-resolution pass |

## 12. Seed artifact

Regenerated (prototype, gitignored): `data/media/build/parts/_vocabulary.seed.json` (schema `0.2`, ~545 KB).

```json
{
  "schema_version": "0.2",
  "knowledge_layers": ["identity","intrinsic_description","capabilities_affordances","function_in_build","idea_uses","provenance"],
  "claim_types": {"source_stated":"…","reviewed":"…","derived":"…","idea_starter":"…","unverified":"…"},
  "counts": {
    "parts": 277, "pieces": 761,
    "text_concepts": 112,
    "text_concepts_book_1": 46, "text_concepts_book_2": 69,
    "text_concepts_union": 112, "text_concepts_shared": 3,
    "semantic_supplement": 10, "glossary_terms": 11
  },
  "categories": ["brick","plate","tile","slope","arch","panel","cylinder","technic_connector","pin","axle","bush","beam","gear","rack_gear","lift_arm","motor","hub","colour_sensor","minifigure","other"],
  "capabilities": {"physical": ["..."], "connection": ["..."], "mechanical": ["..."], "electrical": ["..."], "representational": ["..."]},
  "functional_roles": ["structure","wall","base","surface","fastener","transmission","actuator","controller","sensor","figure","..."],
  "affordance_rules": [{"rule_id":"AFF-GEAR-01","category":"gear","affords":["transmit_rotation","change_speed","change_torque","change_axis"],"roles":["transmission"],"analogy":"…","rationale":"…"}],
  "glossary": {"book_2": [{"term":"axle","page":1,"definition":"…","source":"build-text-2"}, "…"]},
  "semantic_supplement": [{"concept_id":"part:motor","display_name":"electric motor","category":"motor","definition":"…","definition_claim_type":"source_stated","capabilities":["actuate","drive","rotate"],"capability_claim_type":"derived","source":{"doc_id":"build-text-2","page":14},"review_state":"needs_review"}, "…"],
  "sub_builds": {"book_2": [{"sub_build":"Black and White Flying Creature","bag":4,"groups":[1,2,3,4,5],"step_range":[1,21],"step_count":21,"pages":[3,4,5,6],"build_section_bag":1,"bag_label_matches_summary":false}, "…"]},
  "group_map": {"book_2": [{"group":1,"bag":4,"sub_build":"…","step_range":[1,6]}, "…"]},
  "minifigures": {"book_2": [{"minifigure_group":1,"bag":7,"summary":"…park ranger…"}, "…"]},
  "parts": [ /* 277 PartElement rows */ ],
  "text_concepts": [ /* 112 merged concepts */ ]
}
```

Per-part fields:

| Field | Populated | State |
|---|---|---|
| `element_id`, `project_id`, `quantity`, `inventory_page`, `image`, `native_px`, `bbox_pt` | yes | source-stated |
| `colour.suggestion` | yes (277) | `needs_review`; 123 ≥ 0.6 |
| `category`, `qualifiers`, `dimensions`, `description`, `aliases`, `design_id` | null/empty | `needs_description` |
| `capabilities`, `functional_roles` | empty | derive after category join |
| `function_in_build` | null | needs role pass |
| `idea_uses` | empty | generation + review |
| `relations.*` | empty | derive from step records |
| `provenance` | yes | source-stated |

Per-concept fields (112):

| Field | Meaning |
|---|---|
| `concept_id`, `category`, `qualifiers`, `colour`, `dimensions` | intrinsic seed |
| `books`, `occurrences.{total,book_1,book_2}`, `pages` | provenance |
| `aliases` | source wording (up to 8) |
| `derived_capabilities`, `derived_roles`, `affordance_rule` | layer 2, `claim_type=derived` |
| `description`, `analogy`, `idea_uses` | to be reviewed/generated |

The persisted seed keeps the earlier colour suggestions; it does not add new ones. The 112 concepts are the naming seed and **not yet joined** to the 277 element IDs. That join is the core enrichment task.

## 13. Phased plan / acceptance criteria

1. **Vocabulary + capability skeleton (deterministic, TDD).** Load the seed; validate 277/761 and 112 concepts; define category/colour/capability vocabularies, description templates, rule ids, and provenance. No vision, no network.
2. **Join inventory → concepts, then descriptions.** Match on `(type, dimensions, colour)`; keep inventory-only rows unresolved; use bounded, reviewed vision/manual for the rest. Emit `needs_review` queue.
3. **Function-in-build pass.** Extract roles/goals from assembly prose and relations; keep unresolved references unresolved; cite step records.
4. **Affordance validation.** For each rule, check its inputs are reviewed and its limitations are correct; spot-check on a sample of parts.
5. **Ontology export.** SKOS for categories/colours/capabilities; JSON-LD for part nodes/edges/claims; query tests.
6. **Idea Lab wiring.** Generate inventory-bounded `idea_starter` uses; enforce `extra` label and `constrained_by` inventory.

### Acceptance criteria

| ID | Criterion |
|---|---|
| VOC-01 | 277 `PartElement`s with identity, quantity, image, page/bbox, and provenance. |
| VOC-02 | Every part has a `Category` or explicit `unknown` with review state. |
| VOC-03 | Every part has a `Colour` or explicit `unknown` with review state. |
| VOC-04 | Every described part has short + Sprout + Builder text, `what_it_does`, and at least one alias. |
| VOC-05 | Every capability/function/idea claim carries `claim_type`, rule id (if derived), provenance, and review state. |
| VOC-06 | No inferred design IDs, names, colours, counts, capabilities, or functions beyond a named rule. |
| VOC-07 | Project-scoped keys; BK1/BK2 never share concepts, sub-builds, or manifests. |
| VOC-08 | SKOS + JSON-LD export validates; derived claims keep `rule_id`. |
| VOC-09 | Queries for element, bag, step, sub-build, capability, role, and substitution return source-located records. |
| VOC-10 | Schema change rebuilds derived indexes without changing source documents. |
| VOC-11 | A capability never fires when its required category/geometry is unreviewed. |
| VOC-12 | A function-in-build claim always cites a step or occurrence. |
| VOC-13 | An idea use is inventory-bounded and labelled `extra`; it is never presented as a build fact. |
| VOC-14 | Limitations are stored for tiles, slopes, gears, sensors, and motors, and are surfaced when relevant. |
| VOC-15 | The assistant can explain *what / why here / what else* with the correct claim type and refuses when the layer is unknown. |
| VOC-16 | Substitution advice compares capabilities + limitations and never asserts the build will still work. |
| VOC-17 | Source glossary definitions are stored with page provenance and are never overwritten by a derived description. |
| VOC-18 | A part can be both *afforded* for one use and *used* for another; the two are stored and queried separately. |

Map to spec 0011: **BKS-02** (concept/occurrence split), **BKS-03** (provenance), **BKS-04** (explicit unknown), **BKS-05** (query coverage), **BKS-08** (targeted vision), **BKS-10** (rebuild). Propose **BKS-11** (inventory/concept registry), **BKS-12** (vocabulary + ontology export), **BKS-13** (capabilities, affordance rules and function claims).

## 14. Open questions

1. **Design ID source.** Element IDs do not reliably encode design IDs. Use a licensed catalogue, manual review, or vision — not a prefix heuristic.
2. **Affordance authority.** Category→capability rules are general LEGO knowledge. Who signs them off, and how are they versioned?
3. **Geometry for reasoning.** How much geometry (studs, holes, slope angle) is worth extracting for 277 parts vs deriving from category + dimensions?
4. **Function extraction.** Which role/why patterns are safe to auto-extract, and which need review?
5. **Colour calibration.** The naive classifier confuses brown/black/dark-red; is a calibrated palette + review enough, or do we need a catalogue?
6. **Description authority.** Text build vs catalogue vs reviewed vision; licensing and offline constraints.
7. **Substitution policy.** Do we allow "you could try X" at all, and with what wording, given strict grounding?
8. **Idea-use generation.** Template-based or model-generated? How is inventory-boundedness enforced and tested?
9. **Multicoloured parts.** How to represent a part whose image contains more than one colour?
10. **Audience wording.** Who signs off Sprout vs Builder phrasing, and how is it tested?

## 15. Recommendation

Adopt the four-layer model: **intrinsic → affordance → function → idea use**, with a `claim_type` on every claim. Build the vocabulary/capability skeleton first; join inventory rows to text concepts; then extract function-in-build; only then generate idea uses. Keep the ontology pragmatic: typed entities + rules in SQLite, SKOS/JSON-LD for export, OWL only if a query truly needs inference.

The payoff is that the assistant can answer *what it is*, *what it does*, *why it is here*, and *what else it could do* — while still refusing to present a derived capability or an idea as a source-grounded build fact.

## Sources examined

- `docs/research/2026-12-04-book2-text-instructions.md` (Book 2 structure, vocabulary, parser gaps, reconciliation).
- `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md` (CSV validation, native extraction, 277/761).
- `docs/research/2026-12-04-part-taxonomy-from-text-builds.md` (three-source fusion, bag scoping, parser gaps).
- `src/bioglow/ingest/step_records.py` (`parse_text_steps`, `_PART_TYPES`, `_COLOURS`).
- `docs/spec/0011-build-step-knowledge-schema.md` (BKS-01…BKS-10, out-of-scope).
- `docs/spec/0003-retrieval-generation-spec.md` §§5.4–6 (Idea Lab, `extra`, grounding validator).
- `docs/spec/0005-ux-spec.md` §7 (Idea Lab cards, materials chips, `extra` label).
- `data/raw/build-text-1/pages.json` (Book 1 prose; 184 pieces / 63 steps).
- `docs/source/First-Inspires/First-Inspires/Session Material/bioglow-building-instrction-Text-2.pdf` (Book 2 prose; 265 pieces / 104 steps).
- `data/media/build/parts/_vocabulary.seed.json` (prototype seed; 277 parts, 112 concepts, 19 rules).
