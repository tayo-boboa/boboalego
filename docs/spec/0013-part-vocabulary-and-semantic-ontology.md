# 0013 — Part Vocabulary and Semantic Ontology

- **Status:** Approved; implementation issues [#44](https://github.com/tayo-boboa/boboalego/issues/44), [#45](https://github.com/tayo-boboa/boboalego/issues/45), [#57](https://github.com/tayo-boboa/boboalego/issues/57), [#58](https://github.com/tayo-boboa/boboalego/issues/58), and [#59](https://github.com/tayo-boboa/boboalego/issues/59)
- **Version:** 0.2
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
| Versioned PartSelectionRationale and step-to-session contract | **Created #58 / T-053**, child of #57 / T-052 | Additive schema v0.3; retains v0.2 load support |
| Bag 7 source-backed rationale pilot and retrieval projection | **Created #59 / T-054**, child of #57 / T-052 | Depends on #58; blocks #13 / T-013 without expanding retrieval algorithm scope; T-041 consumes approved claims |

Merge comments describing the #40, #41, and #43 hooks were posted after approval. Issues #44 and #45 are closed. Issue #57 / T-052 tracks this approved amendment; child issues #58 / T-053 and #59 / T-054 implement it.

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

## 17. Part-selection rationale and session-linked build use (version 0.2 addendum)

### Problem Statement

The existing model can explain what a part is, what it may be capable of, and what a particular occurrence does in a build. It does not consistently express **why that occurrence was selected for the step**, which source-supported feature makes it suitable, or which curriculum session uses the source build step. Without those links, retrieval and future co-creation can find a part or step but cannot reliably explain the choice or connect it to the lesson.

The reason must not be guessed from a part's general capability. A gear may be capable of transferring rotation, while the reason a particular gear is used in a particular step must come from that step's evidence or a separately reviewed derivation.

### Solution

Add a source-grounded **PartSelectionRationale** claim to the existing part vocabulary and semantic claim model. Keep it distinct from `FunctionClaim`:

- `FunctionClaim` says what a particular occurrence does in the build.
- `PartSelectionRationale` says why that occurrence was selected for a step, based on supported attributes, capabilities, constraints, or explicit source purpose.
- `PartConcept` and `PartElement` continue to describe reusable part identity and properties; selection rationale belongs to a contextual `PartOccurrence`.
- Installation instructions remain source-located build-step actions and relations. This amendment does not add free-floating installation tips or an ungrounded installation-pattern ontology.

Add an evidence-bearing step-to-session relationship. Occurrences inherit session use through their existing `used_in_step` relationship; session membership is not copied onto the global part concept. A rationale may link to Guide-sourced learning outcome IDs where evidence supports the connection.

The initial validation slice is Book 2, Bag 7, **Lift Research Device**, cross-walked to Session 5. It uses production source build records and Guide/slide evidence; T-045's hand-curated fixture is test reference material, not production evidence. Populate explicit rationales only when source wording or approved review supports them. Unsupported reasons remain absent or explicitly unresolved.

This amendment is a prerequisite to T-013. T-013 consumes the versioned rationale/session data through the existing hybrid-retrieval path; it does not gain a new ranking algorithm or part-specific ranking rules. T-041 later consumes only approved claims and source-located installation steps within its existing co-creation constraints.

### User Stories

1. As a child, I want to ask why a particular part is used in a build step, so that I understand the part's role in the model.
2. As a child, I want the answer to explain which supported feature or attribute makes the part suitable, so that I can connect the part to the step's goal.
3. As a child, I want the assistant to distinguish what a part can generally do from what this occurrence does here, so that a capability is not presented as the build's reason.
4. As a child, I want to see the source instruction for how a part is installed, so that I can follow the actual build rather than a guessed tip.
5. As a child, I want to find which session uses a build step, so that I can relate the model to what my team is learning.
6. As a child, I want a rationale tied to a session outcome only when the curriculum supports that link, so that mechanical details are not forced into an unrelated lesson.
7. As a child, I want an unknown or unreviewed reason marked as such, so that the assistant does not invent why a part was chosen.
8. As a coach, I want every selection rationale linked to a source occurrence, step, and evidence locator, so that I can review the explanation against the instructions.
9. As a coach, I want the source's explicit reason kept distinct from a reviewed or derived explanation, so that the assistant communicates its certainty accurately.
10. As a coach, I want to review multiple distinct reasons for one occurrence separately, so that one claim does not conceal conflicting evidence.
11. As a coach, I want occurrences to remain useful when their global part concept is unresolved, so that valid step evidence is not discarded because identity mapping is incomplete.
12. As a retrieval designer, I want rationale claims to have a deterministic text/metadata projection, so that existing hybrid retrieval can find them without changing its ranking rules.
13. As a future co-creation designer, I want T-041 to consume approved rationale and source-located installation evidence, so that build-related choices and prompts stay source-grounded.
14. As a maintainer, I want existing version 0.2 vocabulary seeds to remain loadable, so that adding rationales does not require a destructive migration.
15. As an operator, I want schema/index version changes to rebuild derived retrieval data deterministically, so that source records remain unchanged.

### Implementation Decisions

#### PartSelectionRationale claim

Each rationale is a stable, typed claim with:

| Field | Meaning |
|---|---|
| `rationale_id` | Stable identity for this reason claim |
| `occurrence_id` | Contextual `PartOccurrence`; concept identity may remain unresolved |
| `step_id` | Source-located build step where the occurrence is selected/used |
| `goal` | Step need or goal, only when source-stated or reviewed |
| `rationale_text` | Concise normalized explanation; not a substitute for evidence |
| `basis_claim_ids` | Optional references to supported attribute, capability, or function claims |
| `function_claim_id` | Optional link to a distinct function-in-build claim; do not copy it into rationale text as a second fact |
| `outcome_ids` | Optional Guide-sourced outcome references, only where the crosswalk is evidenced |
| `no_direct_outcome` | Explicit flag when no outcome link is supported |
| `no_direct_outcome_rationale` | Required explanation when `no_direct_outcome` is true |
| `claim_type` | Existing claim types: `source_stated`, `reviewed`, `derived`, or `unverified` |
| `review_state` | Existing review vocabulary; unknown and `needs_review` remain explicit |
| `evidence` | Source document/hash, step/page, text span or diagram locator, method, and review state |

Use the existing capability, attribute, and functional-role vocabularies as the rationale's basis. Do not invent a parallel free-text category taxonomy for “why”. If a reason cannot be expressed by existing supported properties, retain the source phrase and mark it `needs_review` rather than creating a confident new category.

#### Claim references in the v0.3 seed

The loader resolves `basis_claim_ids` and `function_claim_id` locally so a dangling reference fails at load time:

- Attribute and capability basis IDs use a deterministic namespace: `concept:<concept_id>:<field>`, `concept:<concept_id>:capability:<name>`, `concept:<concept_id>:role:<name>`, `element:<element_id>:<field>`, `element:<element_id>:capability:<name>`, `element:<element_id>:role:<name>`, and `occurrence:<occurrence_id>:attribute:<key>`.
- A v0.3 seed may declare optional `function_claims` records with `claim_id`, `occurrence_id`, `role`, `goal`, `step`, `claim_type`, `review_state`, and `evidence`. `function_claim_id` must resolve to one of those records for the same occurrence.
- `step_sessions` `step_id` values must match a step recorded on a known occurrence; the loader does not copy build-step records into the registry.
- The v0.2 seed remains loadable because all new collections are optional and default to empty.

#### Occurrence and step boundaries

- Attach a rationale to a contextual occurrence and step, never to a reusable concept alone.
- Add rationales only where the source establishes that a part is selected or used; a mention as an anchor, already-placed part, or spatial reference is not sufficient by itself.
- Group repeated occurrences only when the source supports the shared action/rationale and count.
- A source-labelled occurrence may carry a valid source-grounded rationale even when `concept_id` is unresolved. Do not infer a canonical identity to make the rationale fit.
- A `FunctionClaim` remains separate. It describes the role achieved by the occurrence; selection rationale describes why supported properties make it suitable for the step.

#### Session and outcome links

Represent session use as an evidence-bearing relationship from a build step to a `session_id`:

- retain the source locator and claim/review state for each step-to-session link;
- resolve an occurrence's session use through its `used_in_step` relationship;
- do not attach session IDs to `PartConcept`;
- link a selection rationale to one or more content-ontology outcome IDs only when the Guide/slide crosswalk supports it; otherwise use explicit no-direct-outcome state.

Session and outcome IDs reference the content ontology; their authoritative text remains in the curriculum content records.

#### Evidence, uncertainty, and child-facing use

- Explicit instruction text is `source_stated` with its exact source span and a concise normalized rationale.
- Coach-checked explanations are `reviewed` and retain the evidence checked.
- Derived rationales identify their inputs and derivation; they remain suppressed while required inputs or review are incomplete.
- `unknown`, `unresolved`, and `needs_review` are not paraphrased as confident reasons.
- T-041 and child-facing semantic answers may use only `source_stated` or coach-reviewed claims. Installation guidance cites actual build steps; no generic step-free tips are added in this amendment.

#### Versioning, retrieval, and downstream use

- Extend the existing vocabulary JSON seed/export additively to schema version `0.3`, with a distinct `selection_rationales` collection and evidence-bearing step/session links.
- Version `0.2` seeds remain loadable and are interpreted as containing no selection-rationale records; no destructive migration or source rewrite is allowed.
- The public `load_vocabulary(path)` boundary loads both versions into the typed registry and validates local occurrence, claim, and evidence references. Source build-step IDs remain locators, not copied build records.
- Build a deterministic textual/metadata projection of approved rationale claims into the associated existing build-step retrieval unit. T-013 uses its existing vector/FTS, RRF, and filters; no part-specific ranking rule is added.
- T-041 may consume approved typed rationale/session links and source-located installation steps, but keeps its current game flow, materials, age, time, safety, and no-scoring constraints.
- SQLite remains the system of record where the production registry is persisted; versioned JSON remains a deterministic import/export and review format. No RDF/OWL runtime is required.

### Testing Decisions

- Test the public `load_vocabulary(path)` boundary, not private parser helpers.
- Good tests assert observable loading, validation, claim resolution, evidence retention, and deterministic projection; they do not depend on internal class layout.
- Accept existing version 0.2 seeds unchanged and version 0.3 seeds with selection rationales/session links.
- Reject duplicate/missing rationale IDs, dangling occurrence/basis/function references, missing source evidence, unsupported claim/review states, and invalid session/outcome link evidence.
- Verify unresolved concept identity does not suppress valid occurrence-level source evidence.
- Verify anchors/mentions without evidence of use do not receive fabricated selection rationales.
- Verify source-stated reasons preserve their locator and remain distinct from FunctionClaim, capabilities, and derived explanations.
- Verify derived or `needs_review` rationales are unavailable to child-facing/T-041 answer behavior; approved source/reviewed rationale retains its citation.
- Verify session links attach to steps and are inherited by occurrences through `used_in_step`; no session tag is added to the global concept.
- Validate the Bag 7 lift pilot against production source build records and Guide/slide crosswalks. T-045's fixture is test reference only.
- Prior art: T-044 vocabulary registry tests cover seed loading, unresolved identity, review queues, claims, and deterministic output; T-045 lift-slice tests cover occurrence/function claims, causal-chain evidence, and unknown suppression; T-040 tests cover step locators and explicit unresolved relations.

### Acceptance Criteria

| ID | Criterion |
|---|---|
| SPO-17 | A versioned `PartSelectionRationale` is distinct from `FunctionClaim`, capability, and idea-use claims and attaches to a specific occurrence/step |
| SPO-18 | Each rationale records its step goal, concise reason, optional supporting claim references, claim/review state, and source evidence |
| SPO-19 | Valid occurrence-level rationale remains representable when the global part concept is unresolved; no canonical identity is inferred |
| SPO-20 | Rationale claims are emitted only for supported part uses, not incidental mentions or anchors; repeated parts are grouped only when source evidence supports it |
| SPO-21 | Step-to-session links carry their own evidence and review state; occurrences inherit session use through their step, not through the global concept |
| SPO-22 | Rationale-to-outcome links use content ontology IDs only where the Guide/slide crosswalk supports them; unsupported links remain explicitly absent/unresolved |
| SPO-23 | Existing claim and review vocabularies are reused; derived/unreviewed reasons remain suppressed from child-facing and T-041 use |
| SPO-24 | Version 0.2 vocabulary seeds remain loadable; version 0.3 supports the new rationale collection and step/session evidence links |
| SPO-25 | The Bag 7 Lift Research Device pilot uses production source step evidence; T-045's hand-curated fixture is not treated as production provenance |
| SPO-26 | Approved rationale data has a deterministic text/metadata projection for existing retrieval; T-013's RRF ranking and filters are unchanged |
| SPO-27 | T-041 can consume approved rationale and installation evidence without adding game mechanics or relaxing its existing constraints |

### Out of Scope

- Replacing or merging the PartConcept, PartOccurrence, FunctionClaim, capability, or idea-use layers.
- Assigning a rationale to every inventory element or guessing why an unsupported part was chosen.
- Building a second controlled taxonomy for rationale kinds when existing attributes/capabilities/roles suffice.
- Generalized installation-pattern rules or free-floating LEGO tips; installation remains in source-located actions and relations.
- Reconstructing the full Book 2 parser, repairing sub-build extraction, or copying build-step records into the vocabulary registry.
- New T-013 ranking algorithms, part-specific ranking signals, or retrieval filters.
- New T-041 game mechanics, UI, scoring, assessment, physical build verification, or runtime vision/web access.
- RDF/OWL reasoning, a new database/system of record, or modifying source documents.

### Further Notes

- T-013 is hybrid retrieval with RRF. This extension must be completed first and must not broaden T-013's algorithmic scope.
- T-041 is the later consumer of approved part rationale and build-step evidence; it does not implement this ontology.
- T-052 (#57) is the tracking parent; T-053 (#58) defines the backward-compatible claim contract, and T-054 (#59) populates/projects the source-backed Bag 7 slice.
- T-054 blocks T-013 (#13); T-013's RRF ranking and filters remain unchanged. T-041 (#41) consumes approved part-selection claims under its existing co-creation constraints.
