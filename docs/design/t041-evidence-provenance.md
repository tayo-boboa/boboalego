# T-041 evidence and provenance contract

- **Status:** Accepted content contract. No code, data, or release state changed.
- **Date:** 2026-12-08
- **Ticket:** [#93 Define the evidence and provenance contract for composed plans](https://github.com/tayo-boboa/boboalego/issues/93)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](https://github.com/tayo-boboa/boboalego/blob/main/docs/adr/0015-buildplan-object.md)
- **Depends on:** [kits and placement](t041-build-kits-placement.md), [household catalogue](t041-household-catalogue.md), [age bands](t041-age-bands.md), [step image pipeline](t041-step-image-pipeline.md)

## 1. Scope

This document defines what a composed `BuildPlan` may state as a fact, how each
fact is cited, what the child sees, and what the coach sees. It covers:

- the four provenance classes and a `source_kind` discriminator;
- the review-state rule that decides whether a claim may surface;
- which fact categories each class may assert;
- the minimum locator set, the computed hash, and the derived chunk ID;
- child and coach display;
- `Extra` ideas and suppressed claims;
- the two known source tensions;
- the household exception.

It changes no registry, ontology, page, part, or chunk record. The one data
defect it uncovers is routed to a separate cleanup ticket.

## 2. Evidence baseline

Measured on the current artifacts:

| Fact | Value |
|---|---|
| Builds / pages / steps | 42 / 1,020 / 1,062 |
| Step crops | 1,085, all `status: ok`, review queue empty |
| Cleared page-image files | 1,014 |
| Page records | 1,020, all `review_state: reviewed`, `approval_state: approved`, `claim_type: derived`, `rights_status: provided` |
| Part rows | 1,185, all reviewed and approved |
| Substitute edges | 127, all reviewed and approved |
| Verification / safety checks | 1,400 / 262, both `coach_only: true` |
| Supplement chunks | 4,604, all reviewed and approved |
| Session-build chunks | 98, all `review_state: needs_review`, `approval_state: candidate` |

Three shape facts matter to the contract:

1. **Page records carry one `provenance` object, not an array.** It holds
   `guide_path`, `pdf_page`, `printed_page`, `source_pdf`, `step`, and `span`.
   It has no class, chunk ID, hash, or per-claim review state.
2. **No source record stores a hash.** Crops store a PNG sha256; semantic chunks
   store `sha256: ""`; only some session-build chunks store a PDF hash.
3. **Page records do not store a chunk ID.** The build-page chunk ID is
   deterministic from the record ID, so composition derives it.

## 3. The four classes

| Class | What it means | Source |
|---|---|---|
| `source_step` | A build or primitive step taken from an authored source. | A human-verify build guide or the content pack. |
| `substitution` | A material stand-in recorded as a reviewed edge. | `part-substitutions.json`. |
| `household_recipe` | A coach-authored, cleared household stand-in. | The household catalogue. |
| `child_extra` | A child-authored variation or preference. | The child, through the build surface. |

A class describes the evidence, not the display. A step or candidate may mix
classes, for example a sourced instruction whose part was swapped.

### 3.1 `source_kind`

`source_step` carries a `source_kind`:

| `source_kind` | Source | Page fields |
|---|---|---|
| `build_guide` | A human-verify build guide. | Required: `pdf_page`, `printed_page`, `step_key`. |
| `content_pack` | An authored primitive, pattern, seed, or fragment. | Not applicable; page fields are `null`. |

[#143](https://github.com/tayo-boboa/boboalego/issues/143) already decided that
authored primitives are `source_step` points at the content pack. `source_kind`
makes that difference explicit instead of leaving page fields accidentally
empty. No fifth class is added.

## 4. Surfacing rule

A claim may surface to the child only when it is **surfaceable**:

| Class | Surfaceable when |
|---|---|
| `source_step` (`build_guide`) | `review_state: reviewed`, `approval_state: approved`, `rights_status: provided` |
| `source_step` (`content_pack`) | The fragment is in a content-pack version whose `review_state` is `reviewed` and `approval_state` is `approved` |
| `substitution` | `review_state: reviewed`, `approval_state: approved` |
| `household_recipe` | `review_state: cleared` and a valid `clearance_id` |
| `child_extra` | Always, as a child idea; never as a source fact |

`claim_type: derived` is **not** a review state. A derived page or chunk is
surfaceable only when it also passes the review/approval test above. The current
corpus satisfies that; the rule exists so a future derived record cannot
surface by accident.

Everything else is non-surfaceable:

- `needs_review`, `unknown`, `unresolved`;
- `approval_state: candidate`;
- `rights_status` or `rights_state` other than `provided`/cleared;
- a missing locator or a hash mismatch.

The child never sees those words. A non-surfaceable claim is omitted or
replaced by the ask-coach path in §8, and the plan records it in
`review.suppressed_claims[]`.

## 5. Fact categories per class

A class may not assert a fact outside this table.

| Fact | `source_step` | `substitution` | `household_recipe` | `child_extra` |
|---|---|---|---|---|
| Build instruction | yes | no | no | no |
| Material requirement | yes | yes, the candidate only | yes, the candidate only | preference only |
| Placement | yes, primitives only | no | no | no |
| Verification | yes | no | no | no |
| Safety / allergens | yes | no | yes | no |
| Diagnostic | yes | no | no | no |
| Rationale (“why this part”) | yes, only when source-stated | relation and limits only | prep and limits only | no |
| Extend idea | yes | no | no | yes |

Consequences:

- A substitution can never become a build step, a placement, a verification, or
  a safety claim. The edges do not carry that evidence.
- A household recipe can never become a build instruction or a placement. It
  carries prep, limits, safety, and cleanup.
- A child idea can never become a sourced instruction, verification, or safety
  claim. It is an `ExtendIdea`, not a step rewrite.

## 6. Locators

Locators are copied into the plan as an immutable snapshot. Full source text is
not copied.

### 6.1 Minimum set

| Class | Required locator fields |
|---|---|
| `source_step` / `build_guide` | `source_path`, `source_pdf`, `pdf_page`, `printed_page`, `step_key`, `step_id`, `chunk_id`, `hash`, `review_state` |
| `source_step` / `content_pack` | `pack_id`, `content_version`, `fragment_id`, `chunk_id`, `hash`, `review_state`; page fields `null` |
| `substitution` | `edge_id`, `from_part_id`, `to_part_id`, `relation`, `hash`, `review_state`; plus the `source_step` locator of the step it applies to when one exists |
| `household_recipe` | `household_id`, `recipe_version`, `clearance_id`, `review_state: cleared` |
| `child_extra` | `plan_id`, `draft_id`, `created_by: child` |

Additional rules:

- `step_id` is the indexed step identity, `build_id#<sub_key>`; `step_key` is
  the `(sub_build, step)` key. Both are retained.
- The crop path from the step-image pipeline is **display-only**. It is not a
  locator and never appears in provenance.
- A part row's page is retained when the row has one; its `step_key` is `null`
  when the row does not name a step.
- An edge's endpoint IDs are required even when the edge has no page.

### 6.2 Chunk IDs are derived

Page records do not store a chunk ID. Composition derives it from the record:

| Claim | Chunk ID |
|---|---|
| Build page semantic claim | `<record_id>#semantic` |
| Build page activity claim | `<build_id>#p<NNN>#build` |
| Part row | `<build_id>#part-<NNN>` |
| Substitution edge | `part-card:<part_id>#substitutes` |
| Content-pack fragment | `<pack_id>#<fragment_id>` |

If a future artifact changes the chunk naming, the resolver updates one
function; the plan stores the resolved value, not a guess.

### 6.3 The hash is computed at composition time

No source record stores a claim hash. Composition computes:

> `sha256:<hex>` over the UTF-8 canonical JSON of the exact cited record — the
> page record, part row, substitution edge, availability row, or content-pack
> fragment — with sorted keys and compact separators.

The crop PNG hash is separate and display-only. It is never used as a claim
hash unless the claim itself is the image. Hashing the whole source file or the
rendered child string would make the hash change for reasons that do not affect
the fact, so neither is used.

A hash mismatch between composition runs is a replay failure, not a child-facing
error. The coach sees the mismatch; the child does not.

## 7. Child and coach display

### 7.1 Child

`source_step` is the unlabelled default. Only a departure gets an inline
prefix:

| Class | Child prefix |
|---|---|
| `source_step` | none |
| `substitution` | “Swap:” |
| `household_recipe` | “Maker idea:” |
| `child_extra` | “Your idea:” |

A “Why?” control opens the detail:

- a class phrase (“From the Build Guide.”, “A swap.”, “A maker idea.”, “Your
  idea.”);
- one plain sentence about why it is there;
- a reference: “Build guide, page 75, step 21.” or “Content pack 1.0, fragment
  `path-wall-01`.”

The child never sees a hash, URL, chunk ID, or raw review state.

### 7.2 Coach

The coach view always shows:

- the class and `source_kind`;
- the full locator;
- one review badge: `Reviewed`, `Cleared`, `Coach only`, or `Extra`;
- the edge ID or household ID when applicable;
- any suppression reason.

The four badges map to the four classes plus suppression. They are not scores
and never appear in child copy.

## 8. Suppression and the ask-coach path

When a claim is non-surfaceable and the step cannot be completed without it:

- the child sees a neutral “Ask your coach”;
- the plan sets `ask_coach_reason` on the affected requirement or step;
- `review.suppressed_claims[]` records `claim_ref`, `class`, `reason_code`,
  `locator`, and a short `coach_note`.

Stable reason codes:

| Code | Meaning |
|---|---|
| `needs_review` | The record has not been reviewed. |
| `approval_candidate` | The record is only a candidate. |
| `rights_pending` | Rights are not cleared. |
| `unknown` | The state is unknown. |
| `unresolved` | The record is unresolved. |
| `locator_missing` | A required locator field is absent. |
| `hash_mismatch` | The computed hash does not match the snapshot. |

The child never sees “unverified”, “needs review”, or a reason code.

## 9. `Extra`

A child variation never rewrites a sourced step. It is an `ExtendIdea` with:

- `extra: true`;
- `provenance.class: child_extra`;
- `applies_to_step_id`: the sourced step it modifies, or `null`;
- `replaces: true` only when the child intends to replace that step’s action.

The original step keeps its `source_step` provenance. If the idea needs a
material the plan does not have, composition adds a new requirement and
candidate with `child_extra` provenance; the sourced requirement stays in place.
The child sees “Your idea:”; the coach sees `Extra` plus the modified step.

An `Extra` is never presented as a source fact, and it never changes the
verification or safety of the sourced step.

## 10. Source tensions

The two known tensions:

| Session | Conflict | Build-backed value |
|---|---|---|
| 1 | Slide title says Bags 1–2; the task line, build text, and outline say Bags 1–3. | Bags 1–3 |
| 5 | Slide says Bag 2 & 7; the build text, session map, and outline say Bag 7. | Bag 7 |

Neither has a preferred-source marker today. The policy is:

1. The content pack **pins the build-backed value** for every plan input.
2. The child sees one consistent value.
3. The coach sees both locators in `review.source_tensions[]`:

```json
{
  "topic": "session-1-bags",
  "chosen": { "value": "1-3", "locator": { "...": "..." } },
  "other": { "value": "1-2", "locator": { "...": "..." } },
  "reason": "build_backed",
  "child_visible": false
}
```

4. Quantities are never blended or summed.
5. A shortage under the pinned value shows the shortfall or asks the coach; it
   never switches to the other source at runtime.

`child_visible` is always `false` for a tension note. The slide wording is
retained as the `other` locator, not discarded.

## 11. Household exception

A household recipe is coach-authored original text under
`household-recipes-original-v1`. It has:

- `review_state: cleared`, distinct from `reviewed`;
- no author review gate;
- catalogue-level safety, choking, allergen, tool, and age-floor gates;
- text-only build guidance; one optional `material_photo` of the item itself,
  never a build diagram.

The child sees “Maker idea:”. The coach sees `Cleared` plus the clearance ID and
any safety flags. A household recipe never borrows source-review credibility and
never claims to click into LEGO.

## 12. Known data defects

These do not change during #93:

1. **Chunk prose contradicts structured fields.** Some `build_semantic` chunk
   text ends “coach-only” while its fields say `visibility: "kid"`; some
   `build_activity` text says “needs_review; rights: pending” while its fields
   say `reviewed`/`provided`.
   **Policy:** structured fields are authoritative. The kid-facing chunks are
   approved for kids and their review is approved; the prose is corrected in a
   separate data ticket.
2. **No stored hashes or chunk IDs.** Composition computes and derives them per
   §6. This is by design, not a gap.
3. **`requires_coach_confirmation: true` on all 127 edges** is a legacy field.
   It is ignored at render time and is not a gate.
4. **Session-build chunks are `needs_review` / `candidate`.** They stay
   coach-only until reviewed; they are not a child-facing source.

## 13. Determinism

Given the same source records, content version, and choice path, composition
produces the same classes, locators, hashes, suppression list, and tension list.
The plan stores the resolved values so a later run can detect drift rather than
silently changing a child’s plan.

## 14. What this does not decide

- Exact UI layout or the “Why?” panel’s visual design.
- The prose fix for the chunk contradiction; that is a separate data ticket.
- Which record wins for a tension beyond “build-backed”; the content pack
  declares it per input.
- The free-text-to-pattern threshold and keyword set ([#142](https://github.com/tayo-boboa/boboalego/issues/142)).
- The tier resolver algorithm ([#94](https://github.com/tayo-boboa/boboalego/issues/94)).
- The public surface and state machine ([#95](https://github.com/tayo-boboa/boboalego/issues/95)).
- Acceptance fixtures ([#101](https://github.com/tayo-boboa/boboalego/issues/101)).

## 15. Acceptance implications

[#101](https://github.com/tayo-boboa/boboalego/issues/101) must assert at least:

- no non-surfaceable claim appears in child copy;
- a suppressed claim carries a stable reason code;
- every sourced claim has its class, `source_kind`, locator, and computed hash;
- a content-pack step has `source_kind: content_pack` and null page fields;
- a household recipe has `review_state: cleared` and no image or build step;
- a child `Extra` never replaces a sourced step’s provenance;
- the source tension is present for the coach and `child_visible: false`;
- a swap needs no coach confirmation;
- deterministic replay yields the same locators, hashes, and suppression list.
