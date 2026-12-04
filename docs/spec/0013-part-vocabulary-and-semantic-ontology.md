# 0013 — Part Vocabulary and Semantic Ontology

- **Status:** Approved; implementation issues [#44](https://github.com/tayo-boboa/boboalego/issues/44) and [#45](https://github.com/tayo-boboa/boboalego/issues/45)
- **Version:** 0.1
- **Date:** 2026-12-04
- **Depends on:** 0003 §§5.3–5.5, §6; 0004; 0005 §7; 0006 §2–§4; 0011 BKS-02/03/04/05/08/10; ADR-0007; ADR-0010
- **Related:** 0012; T-009, T-024, T-040, T-041, T-043
- **Research basis:** `docs/research/2026-12-04-part-vocabulary-and-ontology.md`; `docs/research/2026-12-04-thin-slice-lift-mechanism-spec-input.md`; `docs/research/2026-12-04-book2-text-instructions.md`

## 1. Problem

The current build records can identify a part mention and link it to a step, but a label plus `used_in_step` does not give the assistant enough structured knowledge to explain:

- what the part is;
- what it can do because of its reviewed physical properties;
- what role it serves in a documented build;
- what else a child might try with it, outside the instructions.

These are different claims. If the assistant treats a general capability or a creative idea as a fact about the BIOGLOW instructions, it can mislead children. If it only stores names, it cannot explain a mechanism or reason carefully about a possible substitution.

The corpus provides a whole-set inventory of **277 element IDs / 761 pieces**, Book 1 text (184 pieces, 63 steps), and Book 2 text (265 pieces, 104 steps, bags 4–8). The two text builds yield a research baseline of **112 union type/colour/dimension concepts** (46 Book 1, 69 Book 2, 3 shared). The inventory is not yet joined to these concepts, and many inventory-only parts have no source-supported name or dimensions.

## 2. Goal and scope

Provide a source-located, typed vocabulary and semantic claim model that supports child-appropriate part explanations and safe reasoning from build use.

### In scope

- Project-scoped identity for the 277 inventory elements and explicit unresolved values.
- A controlled part category vocabulary, aliases, colour/dimension/geometry attributes, limitations, and Sprout/Builder descriptions when supported.
- A distinction between reusable part concepts and occurrences in a particular step/sub-build.
- Typed claims for source facts, human-reviewed facts, rule-derived capabilities, creative idea uses, and unresolved claims.
- A reviewed, versioned affordance-rule set and a narrow end-to-end lift-mechanism slice.
- Stored queries for identity, capability, function-in-build, source evidence, and safe substitution comparisons.
- Inventory-bounded `Extra idea` suggestions under the existing Idea Lab policy.
- Deterministic rebuild of derived search/index data; no runtime vision or open web.

### Out of scope

- Inferring official LEGO design IDs, names, colours, counts, or geometry from an element ID or image alone.
- 3-D reconstruction, physical-build verification, or claims that a proposed substitute will work.
- Runtime vision, web lookup, or automatic promotion of an unreviewed rule/attribute to fact.
- New Idea Lab screens, game mechanics, scoring, child assessment, or progress tracking.
- Requiring OWL reasoning or an RDF reasoner.
- Completing reviewed descriptions for all 277 parts in the initial lift-mechanism slice.

## 3. User stories

1. As a child, I can ask what a part is and get a short, source-supported description.
2. As a child, I can ask what a part can do and receive an explanation based on reviewed properties and an identified rule.
3. As a child, I can ask why a part is used in a step and get the source-grounded function of that occurrence.
4. As a child, I can ask what else I might make and receive an inventory-bounded suggestion labelled **Extra idea**.
5. As a child, I can compare two possible parts without being told an unverified substitution will work.
6. As a coach, I can trace every factual or derived claim to source evidence or a reviewed rule.
7. As a coach, I can see explicit unknown and needs-review states instead of guessed descriptions.
8. As an operator, I can run these lookups with vision and web access disabled.

## 4. Domain model

### 4.1 Four semantic layers

| Layer | Domain question | Example | Claim type |
|---|---|---|---|
| **Intrinsic description** | What is this part? | “A tan 20-tooth gear with an axle hole.” | `source_stated` / `reviewed` |
| **Capability / affordance** | What can this part do? | “A gear can transfer rotation when its teeth mesh.” | `derived` |
| **Function-in-build** | What is this occurrence doing here? | “This gear transfers the motor’s rotation to the rack mechanism.” | `source_stated` / `reviewed` |
| **Idea use** | What else could a child try? | “Make a small spinning sign.” | `idea_starter`, labelled `Extra idea` |

**Capability belongs to a part concept; function belongs to a part occurrence; an idea use belongs to a play suggestion.** They must be separately stored and separately retrievable. A function-in-build claim cannot be inferred merely because the part has a capability.

### 4.2 Entities

| Entity | Key | Responsibility |
|---|---|---|
| `PartElement` | `(project_id, element_id)` | Physical inventory identity, quantity, image reference, inventory locator |
| `PartConcept` | `(project_id, concept_id)` | Reusable normalized kind of part and its supported descriptive attributes |
| `PartOccurrence` | `(project_id, sub_build_id, step, substep, occurrence_id)` | One or more instances used or referenced in a build step |
| `PartCategory` | `category_id` | Controlled hierarchy such as brick, plate, gear, motor |
| `Capability` | `capability_id` | Controlled verb phrase such as `stack`, `transmit_rotation`, `sense_colour` |
| `AffordanceRule` | `rule_id` | Reviewed inputs, derived capability/role, rationale, and limitations |
| `FunctionalRole` | `role_id` | Role of an occurrence, such as structure, transmission, controller, or sensor |
| `FunctionClaim` | `claim_id` | Source-grounded role or purpose for an occurrence |
| `IdeaUse` | `idea_id` | Inventory-bounded suggestion labelled `Extra idea` |
| `Evidence` | `evidence_id` | Source document/hash, page, text span or bbox/crop, method, and review state |
| `SubBuild` | `(project_id, sub_build_id)` | Logical build scope; e.g. Lift Research Device |

`PartElement` and `PartConcept` are not interchangeable. An element ID identifies a source-listed physical part; a concept groups reviewed, source-supported meaning. A part element may remain unlinked to a concept while its type is unknown.

### 4.3 Relationships

| Predicate | Domain → range | Meaning |
|---|---|---|
| `instance_of` | PartElement → PartConcept | Element has a reviewed concept mapping |
| `is_a` | PartConcept → PartCategory | Concept category |
| `has_attribute` | PartElement/PartConcept/PartOccurrence → value | Colour, dimensions, geometry, connection interface, tooth count, or qualifier |
| `affords` | PartConcept → Capability | Capability claim derived by a named rule |
| `functions_as` | PartOccurrence → FunctionalRole | Role in a particular build occurrence |
| `pursues_goal` | FunctionClaim → goal | Source-stated purpose, when explicit |
| `used_in_step` | PartOccurrence → Step | Occurrence is used or referenced in the step |
| `attached_to`, `placed_on`, `meshes_with`, `engages`, `slides`, `lifts` | occurrence/subassembly → occurrence/subassembly | Build relations, only when source-supported or explicitly reviewed |
| `supplied_by` | PartElement → Bag/Group | Reviewed physical supply location |
| `suggests_use` | PartConcept/PartElement → IdeaUse | Creative suggestion, always `idea_starter` |
| `evidenced_by` | Claim → Evidence | Traceability for every populated claim |

Spatial language retains the source frame. No relation is converted into invented coordinates.

## 5. Claim types and review policy

Every description, attribute, capability, function, relation, or idea carries a claim type and review state.

| Claim type | Definition | Child-facing treatment |
|---|---|---|
| `source_stated` | Directly stated in source text or inventory | May be stated as a fact with a source locator |
| `reviewed` | Human-checked against source or physical part | May be stated as a fact with provenance |
| `derived` | Deterministic result of reviewed inputs and an approved named rule | Explain the rule/reason; do not state if an input is unreviewed |
| `idea_starter` | Possible use outside the instructions | Must be labelled **Extra idea** and use only team inventory parts |
| `unverified` | Unsupported, ambiguous, or not yet reviewed | Do not answer as fact; ask the child to check with their coach |

Review states are `source_stated`, `reviewed`, `needs_review`, `unresolved`, and `unknown`.

Rules:

- A source-stated glossary definition stays distinguishable from derived capabilities.
- Derived claims inherit the least-approved review state of their required inputs.
- A capability claim records the `rule_id` and the input attribute IDs/values used.
- A function claim must cite a step/occurrence and source evidence; capability alone is never sufficient evidence.
- An unknown value is explicit; it is not represented as a confident empty string or silently generated label.
- The initial general affordance rules remain `needs_review` until the owner/coach approves them.
- No element ID prefix, image similarity, or colour cluster may be treated as an official design identifier.

## 6. Intrinsic semantic profile

The schema supports the properties needed for reasoning. Populate a property only when source-stated or reviewed.

| Group | Fields |
|---|---|
| Identity | `project_id`, `element_id`, `concept_id`, aliases |
| Category | `category_id`, optional subcategory, reviewed qualifiers |
| Appearance | colour (including multi-colour), dimensions in studs, shape |
| Geometry/interfaces | top studs, underside anti-studs, pin/axle holes, clips, hinges, curve/slope qualifiers |
| Limits | no top studs; pin friction; axle length; gear-meshing constraint; sensor limits; other reviewed restrictions |
| Description | canonical short name, `sprout`, `builder`, `what_it_does`, analogy |
| Evidence state | claim type, review state, source provenance per field |

Descriptions are audience-specific stored fields, not one runtime-generated string. Unknown geometry or dimensions remain unknown. The initial data seed must retain the Book 1/Book 2 concept baselines and keep the 277 inventory element records separate from concepts.

## 7. Capability vocabulary and rules

Capabilities are controlled verbs, not unrestricted free-text descriptions. The initial vocabulary may include:

- structural: `stack`, `span`, `layer`, `enclose`, `support_load`, `base`;
- connection: `stud_connect`, `pin_connect`, `axle_connect`, `pivot`, `align`, `join`, `fasten`;
- mechanical: `transmit_rotation`, `change_speed`, `change_torque`, `convert_rotation_to_linear`, `lift`, `slide`;
- electrical: `actuate`, `control`, `power`, `sense_colour`, `detect`, `trigger`;
- representational: `show_colour`, `represent_person`, `role_play`, `tell_story`.

An affordance rule has:

```json
{
  "rule_id": "AFF-GEAR-01",
  "category": "gear",
  "required_reviewed_attributes": ["teeth", "axle_hole"],
  "capabilities": ["transmit_rotation"],
  "limitations": ["teeth must mesh with a compatible gear"],
  "rationale": "Gear teeth pass rotational motion between meshed gears.",
  "review_state": "needs_review"
}
```

Rules are deterministic, versioned, and reviewed before they are enabled for child-facing explanations. Rule outputs cannot assert an occurrence's current role. Examples:

- a plate may span a gap; whether it is the floor of a particular model is a function-in-build claim;
- a gear may transmit rotation; which gear drives the rack is established from the build steps;
- a colour sensor can sense colour; it does not thereby measure distance.

No general-purpose OWL reasoner is required. The reviewed rule set is the bounded inference mechanism for v1.

## 8. Function-in-build claims

Function-in-build is grounded in actions, relations, and purpose statements from the text instructions. It belongs to an occurrence, not a generic concept.

Example:

```json
{
  "claim_id": "fn:bk2:lift:gear-occurrence",
  "subject_occurrence": "occ:bk2:lift:step13:tan-20t",
  "role": "transmission",
  "goal": "transfer the motor's rotation toward the rack gear",
  "claim_type": "source_stated",
  "review_state": "source_stated",
  "evidence": {
    "doc_id": "build-text-2",
    "source_hash": "...",
    "page": 14,
    "text_span": "transfer the rotation from the motor to the rack gear"
  }
}
```

If a purpose is not explicit, store the grounded relations and mark the role unresolved; do not infer a role from a part's affordance.

## 9. Idea uses and substitution

### Idea uses

- Every suggestion outside the instructions has `claim_type=idea_starter` and the visible label **Extra idea**.
- It uses only part elements present in the team inventory; every material reference resolves to an inventory element or an explicit unknown.
- It must not be presented as a documented build, source fact, or approved substitute.
- A suggestion that requires unavailable parts is rejected or those parts are explicitly identified as unavailable; they must not be silently added to the inventory.
- Existing session/Core Value, age, time, safety, and no-scoring constraints remain in force (0003, 0005, 0010, 0011).

### Substitution comparisons

- Compare the required capability and reviewed limitations of the source occurrence and proposed inventory part.
- Use cautious language such as “both can…, but check whether…”; do not guarantee that the model will still work.
- If a required property, fit, inventory item, or rule is unknown/unreviewed, suppress the recommendation and use the coach-refusal path.

## 10. Thin end-to-end slice: lift mechanism

The first semantic validation slice is Book 2 Bag 7 `Lift Research Device`, with the Bag 8 colour sensor endpoint. It uses a hand-curated, source-located fixture until the Book 2 parser/sub-build changes in #40 are available.

Concepts: motor, gear, rack gear, axle, pin, lift-arm, brick with pin holes, hub, colour sensor.

Required source-grounded causal chain:

```text
hub controls motor
motor spins 12T gear
12T gear meshes with 20T gear
20T gear shares axle with 8T gear
8T gear engages rack gear
rack gear moves scissor
scissor raises platform
colour sensor reports to hub
```

Required behaviours: “what is it?”, “what can it do?”, “why is it here?”, cautious substitution comparison, labelled inventory-bounded extra idea, and ask-coach fallback when evidence/review is insufficient.

The exact source pages, relation quotes, occurrence IDs, 12 golden Q&A cases, and fixture shape are in `docs/research/2026-12-04-thin-slice-lift-mechanism-spec-input.md`. That handoff remains test material, not an independent ticket or a second schema.

## 11. Storage, retrieval, and runtime

- SQLite remains the system of record (ADR-0007); Chroma/FTS content is a rebuildable retrieval index.
- Store concepts, elements, occurrences, rules, claims, and evidence as typed records/relations. A versioned JSON seed/export may be used for deterministic import and review; no full copyrighted page content is duplicated in it.
- Retrieval must filter by project, book, bag, sub-build, and claim/review state as relevant.
- Every child-facing factual explanation preserves source locators internally. Existing UX remains link-free.
- No runtime vision or web calls. Optional answer generation stays separately governed by 0003; it may verbalize approved records but cannot add unsupported semantic facts.
- Changing the record/schema version invalidates and rebuilds derived indexes without changing source documents (BKS-10).
- SKOS/JSON-LD export is a future interoperability path, not a v1 runtime dependency. OWL/reasoner support is out of scope.

## 12. Testing decisions

- Follow red → green → refactor ticket-by-ticket; no issue starts while its dependencies are open unless the owner explicitly waives the gate.
- Test public ingestion, registry, claim-derivation, query, and answer boundaries; do not test private parser helpers as product contracts.
- Fixtures include:
  - the inventory totals and source-located known/unknown elements;
  - reviewed and unreviewed attributes/rules;
  - concept-vs-occurrence cases (the 12T/20T/8T gears);
  - source-stated Book 2 glossary evidence;
  - the lift causal chain and 12 golden Q&A cases.
- Assert capability suppression for unreviewed inputs, function citation, `Extra idea` labeling/inventory constraints, substitution limitations, explicit unknown/refusal, deterministic rebuild, and zero runtime vision/web calls.
- The lift slice may use hand-curated records until Book 2 ingestion and sub-build-aware records are ready; it must not claim full-corpus parser coverage prematurely.
- Review every initial affordance rule and a stratified part sample before production child-facing use.

## 13. Acceptance criteria

| ID | Criterion |
|---|---|
| SPO-01 | Every inventory element has project-scoped identity, quantity, native image reference, source page/bbox, source hash, and explicit review state. |
| SPO-02 | Part elements, reusable concepts, and step occurrences are distinct records; the 277 elements are not forced into the 112 text concepts. |
| SPO-03 | Supported semantic fields include category, colour, dimensions/qualifiers, interfaces, limitations, aliases, and Sprout/Builder descriptions; unsupported fields remain explicit unknown/needs-review. |
| SPO-04 | Every semantic fact/relation carries claim type, review state, and provenance; derived claims include rule ID and reviewed inputs. |
| SPO-05 | Capabilities are generated only by enabled, versioned, reviewed rules; unreviewed required inputs suppress the capability. |
| SPO-06 | Function-in-build is stored on an occurrence and always cites a source step/span or reviewed observation; it is never inferred from capability alone. |
| SPO-07 | The lift slice stores the complete ordered causal chain and source locator for each edge. |
| SPO-08 | Queries distinguish “what it is”, “what it can do”, “what it does here”, and “what else could I try?” and return the corresponding claim types. |
| SPO-09 | Identification/colour/QA paths exclude enriched or over-4× variants; display selection can label a beyond-8× variant. |
| SPO-10 | Substitution answers compare reviewed capabilities and limitations and never guarantee build success. |
| SPO-11 | Idea uses are inventory-bounded, carry `idea_starter`, display **Extra idea**, and are not represented as source facts. |
| SPO-12 | Unknown or unresolved evidence uses the ask-coach path; no unsupported confidence is presented. |
| SPO-13 | Runtime uses stored records only for semantic facts: zero vision and web calls. |
| SPO-14 | Rebuilding derived records/indexes from unchanged inputs is deterministic and does not modify source documents. |
| SPO-15 | The reviewed lift fixture supports the 12 golden questions listed in the thin-slice handoff, including source citations, limitations, extra labeling, and refusal. |
| SPO-16 | Existing Idea Lab/Game constraints remain unchanged: inventory-only materials, `extra` labeling, session/Core Value alignment, age adjustment, time limit, no scoring/progress judgment. |

## 14. Ticket mapping

Use the following split for implementation:

| Work | Action | Dependency / merge target |
|---|---|---|
| Build-record support for `sub_build`, occurrence attributes, and sourced function claims | **Merge** into #40 / T-040; keep current parser fixes and typed-record work there | #40, with T-009 as parent |
| Registry for 277 elements, text-concept links, source-supported descriptions/aliases, unknown/review queue, reviewed rule registry | **Created #44 / T-044**, child of #40 | Depends on #40 and #43; not ready until dependencies close or owner waives |
| Lift mechanism causal/affordance fixture, query/answer contract, golden tests, substitution and refusal | **Created #45 / T-045**, child of #40 | Depends on #40, #44, and #43; TDD, use fixture before parser is ready |
| Inventory image-to-concept matching (ontology + text-build constraints) | **Created #46 / T-046**, child of #44 | Depends on #40, #43, #44; exact image/hash first, review-gated candidates |
| Idea-use consumption and `Extra idea` in game/co-creation | **Merge** into #41 / T-041; no new game mechanics | #41 already consumes approved build facts |
| Image references | Reuse #43 / T-043; do not duplicate image pipeline | #43 |

Merge comments describing the #40, #41, and #43 hooks were posted after approval. Issues #44 and #45 are open but intentionally are not labelled `ready-for-agent` because their dependencies remain open.

## 15. Open items for owner review

These do not block drafting tickets, but must be decided before child-facing semantic claims are enabled:

| Item | Proposed default |
|---|---|
| Authority for general affordance rules | Owner/coach approves initial version; until then rules are `needs_review` and suppressed in child answers |
| Audience wording | Store both Sprout and Builder variants; publish only reviewed descriptions |
| Substitution wording | Allow cautious comparison only; never guarantee fit or successful build |
| Idea generation | Keep as `idea_starter`, inventory-bounded, and visibly labelled `Extra idea` |
| Design identity and official LEGO names | Defer unless source/licensed catalogue establishes them |
| SKOS/JSON-LD export | Defer; internal typed record model is sufficient for v1 |

## 16. Sources

- `docs/spec/0011-build-step-knowledge-schema.md` — concept/occurrence, provenance, explicit unknown, runtime vision boundary.
- `docs/spec/0003-retrieval-generation-spec.md` §§5.3–5.5, §6 — grounding, inventory-bounded ideas, `extra`.
- `docs/spec/0004-safety-spec.md` — ask-coach/refusal and safety constraints.
- `docs/spec/0005-ux-spec.md` §7 — Idea Lab materials and labels.
- `docs/research/2026-12-04-part-vocabulary-and-ontology.md` — four layers, 19 rules, capability vocabulary, 112 concepts.
- `docs/research/2026-12-04-thin-slice-lift-mechanism-spec-input.md` — source-located lift chain and golden Q&A.
- `docs/research/2026-12-04-book2-text-instructions.md` — Book 2 glossary, sub-builds, groups, parser gaps.
- `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md` — 277 elements / 761 pieces / native crops.
- `GLOSSARY.md` — Part concept, occurrence, capability, function-in-build, idea use, semantic claim.
