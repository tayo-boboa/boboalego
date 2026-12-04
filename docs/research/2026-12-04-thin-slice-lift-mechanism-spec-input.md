# Thin slice: lift-mechanism semantic reasoning — spec input

**Research date:** 2026-12-04
**Status:** Research fixture / handoff. This is **not** a ticket. Its data contract and acceptance cases are incorporated into approved spec `docs/spec/0013-part-vocabulary-and-semantic-ontology.md` and implementation issue #45.
**Depends on:** `docs/research/2026-12-04-part-vocabulary-and-ontology.md` (four-layer model, claim types, rules), `docs/research/2026-12-04-book2-text-instructions.md` (Book 2 structure), `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md` (inventory/crops).
**Slice source:** `bioglow-building-instrction-Text-2.pdf`, Bag 7 `Lift Research Device` (steps 6, 10–22, 31) and Bag 8 `Hub and Sensor Frame` (step 7), plus the glossary on pp. 1–2.

## 1. Why this slice

The full 277-part vocabulary is too large to validate first. The lift mechanism is the smallest part of the corpus that exercises **all four semantic layers at once**:

- **intrinsic**: motor, three gears, rack gear, axle, pin, liftarm, brick with pin holes, hub, colour sensor;
- **affordance**: rotate, transmit rotation, change speed/torque, convert rotation to linear motion, control, sense;
- **function in build**: a real causal chain — hub → motor → gears → rack → scissor → platform;
- **idea use**: inventory-bounded alternatives that must be labelled `extra`.

If the assistant can explain this chain, answer "why is it here?", reason about substitutions, and keep speculation labelled, the model is sound. If it cannot, no amount of 277-part coverage will fix it.

**Spec 0013 uses this as the vertical validation slice** (data contract + retrieval/answer contract + golden tests), rather than making it a separate taxonomy or ontology.

## 2. Scope

### In scope

| Item | Value |
|---|---|
| Project | `bk2` (Book 2) |
| Bag / sub-build | Bag 7 / `Lift Research Device`; Bag 8 / `Hub and Sensor Frame` for the sensor endpoint |
| Steps | 6.1, 10.1–10.4, 11.1–11.2, 12.1–12.2, 13.1–13.4, 14, 15, 18–22, 31; Bag 8 step 7 |
| Concepts | motor, gear (12T/20T/8T occurrences), rack gear, axle, pin, liftarm, brick-with-pin-holes, hub, colour sensor |
| Layers | intrinsic, affordance, function-in-build, idea use |
| Behaviours | explain, why-here, substitute, idea, refuse-when-unknown |
| Runtime | deterministic retrieval from stored records; no vision, no web |

### Out of scope

- The full 277-part join and the other four sub-builds.
- Parser fixes and Book 2 ingestion (dependencies; the slice can use a hand-curated fixture).
- Colour calibration for all parts.
- 3-D reconstruction or build verification.
- UI implementation of Idea Lab; this slice defines the answer contract only.

## 3. The causal chain (grounded)

This is the heart of the slice. Each edge is source-stated and cited.

```
hub (step 31)
  └─ controls ──────────────► motor (steps 11–12)
motor (step 12.2)
  └─ spins ─────────────────► 12-tooth gear (step 11.1)
12-tooth gear (step 13.4)
  └─ meshes with ───────────► 20-tooth gear (step 13.1.1)
20-tooth gear (steps 13.1.2–13.3)
  └─ shares axle with ──────► 8-tooth gear
8-tooth gear (step 15)
  └─ engages ───────────────► rack gear (steps 10.2, 6.1)
rack gear (steps 6.1, 22)
  └─ slides ────────────────► scissor (steps 18–22)
scissor
  └─ lifts ─────────────────► platform (steps 23–30)
colour sensor (Bag 8 step 7)
  └─ reports colour to ─────► hub
```

Source quotes to preserve:

| Edge | Quote | Page |
|---|---|---|
| motor → spins gear | "When the motor is commanded to run, the motor will now spin the gear!" | 14 |
| 20T ↔ motor gear | "The teeth on the large gear should interlock with the teeth of the gear on the motor." | 14 |
| 8T → rack | "Only the small gear should extend in front of this wall, and it should engage with the teeth in the rack gear." | 14 |
| rack → scissor | "The lift research device will use a rack gear to move the scissor up and down." | 13 |
| hub → motor | "Next, we'll attach a hub to control the motor." | 16 |
| sensor → hub | "Next, we'll add a sensor… Attach the cable to the right rectangular hole on the side of the box." | 17 |

The chain is a **stored graph**, not a generated paragraph. The assistant verbalizes it and cites the step/page.

## 4. Concept vs occurrence (critical)

The generic concept `part:gear` is not enough: the build uses three gears whose **size changes behaviour**. Model both levels (BKS-02):

| Level | Example | Fields |
|---|---|---|
| Concept | `part:gear` | category, capabilities, rule, limitations, descriptions |
| Occurrence | `occ:bk2:lift:step13:tan-20t` | concept ref, colour `tan`, `tooth_count=20`, `size=large`, step 13, function claim |
| Concept | `part:rack-gear` | category `rack_gear`, linear-motion capabilities |
| Occurrence | `occ:bk2:lift:step10:white-1x4-rack` | colour `white`, dimensions `1x4`, quantity 2, step 10, function claim |
| Concept | `part:lift-arm` | category `lift_arm`, lever/pivot capabilities |
| Occurrence | `occ:bk2:lift:step18:yellow-9L-liftarm` | colour `yellow`, length `9L`, thickness `thick`, quantity 4, steps 18–21 |
| Concept | `part:pin` | category `pin`, fasten/pivot capabilities |
| Occurrence | `occ:bk2:lift:step18:light-gray-2L-pin` | colour `light_gray`, length `2L`, friction `none`, quantity several |
| Concept | `part:motor` | category `motor`, actuate capabilities |
| Occurrence | `occ:bk2:lift:step12:light-blue-motor` | colour `light_blue`, dimensions `3x4x5`, step 12 |

**Rule:** capabilities live on the concept; function and size/colour live on the occurrence. A substitution question compares occurrences but reasons through concepts.

## 5. Slice part profiles

Each profile is the shape the spec should require. Definitions are source-stated; capabilities are derived from the named rule and remain `needs_review` until signed off.

| Concept | Intrinsic (source) | Derived capabilities | Rule | Function in this build |
|---|---|---|---|---|
| `part:motor` | light blue 3x4x5; box with a short cylinder; 4 pin holes + axle hole; cable | actuate, drive, rotate | `AFF-MOTOR-01` | powers the lift; spins the 12T gear when commanded (steps 11–12) |
| `part:gear` | disc with teeth; three occurrences (12T black, 20T tan, 8T dark gray) | transmit_rotation, change_speed, change_torque, change_axis | `AFF-GEAR-01` | 12T receives motor spin; 20T transfers to the axle; 8T drives the rack (steps 11–13, 15) |
| `part:rack-gear` | white 1x4; long straight gear with teeth on one side | convert_rotation_to_linear, lift, slide | `AFF-RACK-01` | converts gear rotation into the scissor's up/down motion (steps 6, 10, 15, 22) |
| `part:axle` | X-shaped; 3L; locks into axle holes | axle_connect, transmit_rotation, set_axis, align | `AFF-AXLE-01` | carries rotation from the 20T gear to the 8T gear (step 13) |
| `part:pin` | round with flanged notch; 2L free-spin and 1L anti-stud variants | pin_connect, fasten, pivot, align | `AFF-PIN-01` | pivots the scissor arms; attaches the motor to studs (steps 14, 18–21) |
| `part:lift-arm` | yellow 9L thick; studless beam with holes | lever, lift, link, pivot, pin_connect, axle_connect | `AFF-LIFT-01` | forms the scissor that raises the platform (steps 18–22) |
| `part:brick` (with pin holes) | white 1x3 brick with three pin holes | brick capabilities + pin_connect | `AFF-STRUCT-01` + `AFF-PIN-01` | holds the gear axle and clips onto the motor pin (steps 13.2, 13.4) |
| `part:hub` | yellow 5x7x4; ports + cable sockets | control, power, connect_port | `AFF-HUB-01` | controls the motor (step 31) |
| `part:colour-sensor` | black/white 3x3x3 cube; cable + window | sense_colour, detect, trigger | `AFF-SENSOR-01` | reports colour to the hub in the sensor frame (Bag 8 step 7) |

### Limitations that must be stored and surfaced

- Motor: needs power + a command from the hub; does not sense.
- Gear: only transmits when teeth mesh; needs an axle; tooth count changes speed/torque.
- Rack gear: only moves in a line; needs a mating gear.
- Axle: needs an axle hole/connector; length must fit.
- Pin: friction vs free changes whether it pivots; length/stop matter.
- Liftarm: usually studless; needs pins/axles.
- Brick with pin holes: pins only work in the holes, not in the studs.
- Hub: needs a program/battery; limited ports.
- Colour sensor: reports colour, not distance.

## 6. Function claims (grounded)

| Subject | Role | Goal | Step | Claim type |
|---|---|---|---|---|
| `occ:…motor` | actuator | power the lift research device | 11–12 | source_stated |
| `occ:…12T` | transmission | receive the motor's spin and drive the 20T gear | 11, 13.4 | source_stated |
| `occ:…20T` | transmission | transfer the motor's rotation to the axle | 13.1–13.4 | source_stated |
| `occ:…8T` | transmission | engage the rack gear | 13.3, 15 | source_stated |
| `occ:…rack` | mechanism | move the scissor up and down | 6.1, 22 | source_stated |
| `occ:…liftarm` | structure/mechanism | form the scissor that raises the platform | 18–22 | source_stated |
| `occ:…pin` | joint | pivot the scissor arms | 18–21 | source_stated |
| `occ:…brick-with-holes` | frame | hold the gear axle and clip to the motor pin | 13.2, 13.4 | source_stated |
| `occ:…hub` | controller | control the motor | 31 | source_stated |
| `occ:…sensor` | sensor | report colour to the hub | Bag 8 step 7 | source_stated |

The capability sentence ("gears pass rotation along") is `derived`; the function sentence ("this gear carries the motor's spin") is `source_stated`. The answer must not swap them.

## 7. Answer contract — golden Q&A cases

These are the tests `to-spec` should turn into a golden set. Each case names the required layers, claim types, citations, and forbidden behaviour.

| # | Child question | Required answer content | Claim types | Must cite | Must not |
|---|---|---|---|---|---|
| 1 | "What is the tan gear?" | tan 20-tooth gear, axle hole, large gear in this group | intrinsic `source_stated` | step 13.1.1 | invent a tooth count |
| 2 | "Why is the tan gear there?" | carries motor rotation to the axle/8T gear, which drives the rack | function `source_stated` + capability `derived` | steps 13.1–13.4, 15 | call it decoration |
| 3 | "What does a gear do?" | passes rotation along; can change speed, force, or axis | capability `derived` | rule `AFF-GEAR-01` (no build step needed) | claim it is build-specific |
| 4 | "Can I swap the 20-tooth gear for the 8-tooth?" | both mesh, but size changes speed/force; check teeth and axle spacing | capability `derived` + limitation | step 13 | guarantee the build still works |
| 5 | "Can I use a brick instead of the rack gear?" | no: a brick has no teeth and cannot convert rotation to a line | capability + limitation `derived` | — | say yes, or invent a workaround |
| 6 | "What does the motor do?" | turns its axle when the hub commands it; here it drives the 12T gear | capability `derived` + function `source_stated` | steps 11–12 | claim it senses colour |
| 7 | "What does the hub do?" | runs the program, powers the motor, reads sensors; here it controls the motor | capability `derived` + function `source_stated` | step 31 | claim it builds the lift |
| 8 | "What does the colour sensor do?" | reports the colour it sees to the hub | capability `derived` + function `source_stated` | Bag 8 step 7 | claim it measures distance |
| 9 | "What else can I build with the motor?" | an inventory-bounded idea, e.g. a moving sign/elevator | idea `idea_starter` | inventory | present it as a BIOGLOW build fact |
| 10 | "How do I connect the motor to the hub?" | cable from the motor to the hub's rectangular port | function `source_stated` | step 31 | invent a port |
| 11 | "What if I don't have the 20-tooth gear?" | check the inventory; if absent, ask coach; do not invent a substitute | refusal / `unverified` | inventory | invent a part or guarantee a swap |
| 12 | "Why does the lift go up when the gear turns?" | the 8T gear pushes the rack; the rack slides the scissor; the scissor lifts the platform | causal chain `source_stated` | steps 13.3, 15, 22, 30 | skip a link or invent one |

**Answer shape:** grounded layer first (with citation), derived explanation second (with rule id/limitation), idea last (with `Extra idea`). Never merge the three into one unqualified sentence.

## 8. Substitution policy

The slice must implement **capability + limitation comparison**, not a substitution table:

1. Resolve both occurrences to concepts and capabilities.
2. Compare required capability (e.g. `convert_rotation_to_linear`).
3. Surface the limitation that differs (teeth, length, axle hole, friction).
4. Say "both can…, but…" and ask the child to check the fit.
5. Never assert the build will still work; never invent a part the team does not own.

Examples:

- 20T ↔ 8T gear: both `transmit_rotation`; different `tooth_count` changes speed/torque; spacing must still mesh.
- gear ↔ brick: brick lacks `transmit_rotation`; cannot substitute.
- axle ↔ pin: pin is round and may spin freely (no friction ridges); it does not transmit rotation the same way.
- 3L axle ↔ longer axle: same capability; length may collide with other parts.

## 9. Idea Lab policy

- Ideas must use only inventory parts.
- Every idea is `claim_type=idea_starter` and visibly labelled `Extra idea`.
- Ideas must not contradict a grounded function (the hub is not a doorstop).
- The slice should produce at least two ideas for the motor/hub/sensor, each with the parts it actually uses.

## 10. Data contract (spec input)

The spec should define records equivalent to these. Names are illustrative; the relationships are the contract. A full prototype fixture is generated at `data/media/build/parts/_slice_lift_mechanism.json` (gitignored; 9 concepts, 13 occurrences, 8 causal edges, 12 golden Q&A cases) by `_generate_lift_slice.py`.

```json
{
  "slice_id": "bk2-lift-semantics",
  "project_id": "bk2",
  "book": 2,
  "bag": 7,
  "sub_build": "Lift Research Device",
  "steps": [6, 10, 11, 12, 13, 14, 15, 18, 19, 20, 21, 22, 31, "bag8.7"],

  "concepts": [
    {
      "concept_id": "part:motor",
      "display_name": "light blue 3x4x5 electric motor",
      "category": "motor",
      "intrinsic": {
        "colours": ["light_blue"],
        "dimensions": "3x4x5",
        "connection": ["axle_hole", "pin_holes", "hub_port", "cable"],
        "definition": "a box with a short cylinder on one side; when commanded, it spins the attached axle/gear",
        "definition_claim_type": "source_stated"
      },
      "capabilities": ["actuate", "drive", "rotate"],
      "capability_claim_type": "derived",
      "affordance_rule": "AFF-MOTOR-01",
      "roles": ["actuator", "power_source"],
      "limitations": ["needs power and a command from the hub"],
      "function": {
        "role": "actuator",
        "goal": "power the lift research device",
        "step": "11–12",
        "claim_type": "source_stated",
        "evidence": {"doc_id": "build-text-2", "page": 14, "text_span": "add a motor to power the lift research device"}
      }
    }
  ],

  "occurrences": [
    {
      "occurrence_id": "occ:bk2:lift:step13:tan-20t",
      "concept_id": "part:gear",
      "attributes": {"colour": "tan", "tooth_count": 20, "size": "large"},
      "step": 13.1,
      "quantity": 1
    }
  ],

  "causal_chain": [
    {"from": "part:hub", "relation": "controls", "to": "part:motor", "step": "31", "claim_type": "source_stated"},
    {"from": "part:motor", "relation": "spins", "to": "occ:bk2:lift:step11:black-12t", "step": "12.2", "claim_type": "source_stated"},
    {"from": "occ:bk2:lift:step11:black-12t", "relation": "meshes_with", "to": "occ:bk2:lift:step13:tan-20t", "step": "13.4", "claim_type": "source_stated"},
    {"from": "occ:bk2:lift:step13:tan-20t", "relation": "shares_axle_with", "to": "occ:bk2:lift:step13:dark-gray-8t", "step": "13.2/13.3", "claim_type": "source_stated"},
    {"from": "occ:bk2:lift:step13:dark-gray-8t", "relation": "engages", "to": "occ:bk2:lift:step10:white-1x4-rack", "step": 15, "claim_type": "source_stated"},
    {"from": "occ:bk2:lift:step10:white-1x4-rack", "relation": "slides", "to": "subassembly:scissor", "step": 22, "claim_type": "source_stated"},
    {"from": "subassembly:scissor", "relation": "lifts", "to": "subassembly:platform", "step": 30, "claim_type": "source_stated"},
    {"from": "part:colour-sensor", "relation": "reports_to", "to": "part:hub", "step": "bag8.7", "claim_type": "source_stated"}
  ]
}
```

Contract rules:

- `intrinsic.definition` is source-stated; `capabilities` are derived and carry a rule id.
- `occurrences` hold colour/size/count/step; `concepts` hold concept-level semantics.
- `causal_chain` edges are source-stated with a step/page; no edge may be inferred from capability alone.
- Every record carries provenance (`doc_id`, page, text span/bbox) and `review_state`.

## 11. Acceptance criteria (for the spec)

| ID | Criterion |
|---|---|
| SLICE-01 | The 9 slice concepts each have intrinsic description, capabilities, roles, limitations, rule id, and provenance. |
| SLICE-02 | The causal chain hub → motor → 12T → 20T → 8T → rack → scissor → platform is stored as ordered edges with step citations. |
| SLICE-03 | A capability never fires when its required category/geometry is unreviewed; suppression yields "ask your coach". |
| SLICE-04 | Every function claim cites a step/occurrence; no function is inferred from capability alone. |
| SLICE-05 | Substitution answers compare capabilities + limitations and never assert the build will work. |
| SLICE-06 | Idea uses are inventory-bounded and labelled `Extra idea`; none is presented as a build fact. |
| SLICE-07 | All 12 golden Q&A cases return the expected layers/claim types, with citations where required. |
| SLICE-08 | Runtime uses stored records only: zero vision calls, zero web calls. |
| SLICE-09 | The slice is deterministic and regenerable from the seed + source (stable hash). |
| SLICE-10 | The slice works without the full 277-part join; it uses element IDs where known and concept/occurrence keys otherwise. |

## 12. Test plan (TDD order)

1. **Fixture load** — 9 concepts, 13 occurrences, expected counts and source refs.
2. **Capability derivation** — each rule fires only with reviewed inputs; rule id and limitations present.
3. **Function claims** — every claim has a step and a text span/page.
4. **Causal chain** — ordering and endpoints; no missing link.
5. **Golden Q&A** — 12 cases; assert claim type, citation, `Extra idea`, and refusal.
6. **Substitution** — "both can…, but…" phrasing; no success guarantee; limitation surfaced.
7. **Idea Lab** — inventory-bounded; `Extra idea`; no grounded-fact leakage.
8. **Unknown/refusal** — remove a review state; capability suppressed; answer becomes "ask your coach".
9. **Determinism** — same seed/source → same slice hash.
10. **Vision-off** — assert zero vision/web calls in the runtime path.

## 13. What the child should understand after the slice

The slice is not only a retrieval test; it is an **understanding** test. After it, the child should be able to answer, in their own words:

- "The hub tells the motor what to do." (control)
- "The motor spins a small gear; the small gear turns the big gear; the big gear turns the small gear on the axle." (transmission)
- "The last small gear pushes the rack, and the rack moves the scissor up." (rotation → linear motion)
- "The scissor makes the platform go up and down." (mechanism)
- "The sensor tells the hub what colour it sees." (feedback)
- "If I change the gear size, the lift may go faster or slower." (ratio intuition)

If the assistant can support those six statements with the right citations and claim types, the semantic model is doing its job.

## 14. Dependencies and decisions recorded in spec 0013

**Dependencies**

- Seed `0.2` (112 concepts, 19 rules, glossary, supplement) — exists in gitignored `data/media/`.
- Part-image variants for the part cards/detail view — see `docs/research/2026-12-04-part-image-enrichment-spec-input.md` (native is 400 ppi at printed size; 4× display cap).
- Book 2 text — exists, not yet registered in `data/manifest.json` / `DOC_IDS`.
- `StepRecord` needs `sub_build` before the slice can consume parsed steps directly; the slice can start from a hand-curated fixture (recommended for the first spec).
- Spec 0011 BKS-02/03/04/05/08/10; 0003 §5.4/§6; 0005 §7; 0004.

The proposed spec records these defaults; the owner may revise them during review:

1. Use a hand-curated fixture for the first slice; retain source locators and deterministic rebuild.
2. Keep function as a sourced claim on the occurrence (with a claim/evidence identity).
3. Model composite details as reviewed qualifiers/attributes, not invented official subtypes.
4. Store gear tooth count and similar size-specific details on the occurrence.
5. Store both Sprout and Builder description variants; publish only reviewed text.
6. Permit cautious substitution comparison, never a success guarantee.
7. Keep affordance rules `needs_review` until owner/coach sign-off; tests verify the rule and its inputs.

## 15. Source references

- `docs/source/First-Inspires/First-Inspires/Session Material/bioglow-building-instrction-Text-2.pdf` — pp. 1–2 glossary; pp. 13–17 lift/sensor steps.
- `docs/research/2026-12-04-part-vocabulary-and-ontology.md` — four layers, claim types, 19 rules, seed 0.2.
- `docs/research/2026-12-04-book2-text-instructions.md` — bags 4–8, sub-builds, groups, parser gaps.
- `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md` — 277 parts / 761 pieces, native crops.
- `docs/spec/0011-build-step-knowledge-schema.md` — BKS-02/03/04/05/08/10.
- `docs/spec/0003-retrieval-generation-spec.md` — grounding validator, Idea Lab, `extra`.
- `docs/spec/0005-ux-spec.md` §7 — Idea Lab cards, materials chips, `extra` label.
- `data/media/build/parts/_vocabulary.seed.json` — prototype seed (gitignored).
