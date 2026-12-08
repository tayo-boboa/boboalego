# T-041 Session 5 Bag 7 rationale projection

- **Status:** Accepted projection contract. No new rationale data.
- **Date:** 2026-12-08
- **Ticket:** [#97 Define Session 5 Bag 7 rationale projection](https://github.com/tayo-boboa/boboalego/issues/97)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](../adr/0015-buildplan-object.md)
- **Depends on:** [evidence and provenance](t041-evidence-provenance.md), [materials resolver](t041-materials-resolver.md), [age bands](t041-age-bands.md), [content plan](t041-game-co-creation-content-plan.md) §8

## 1. Scope

This document defines how the ten Session 5 Bag 7 rationales become “Why this
part?” answers, how the two no-rationale occurrences are described, and how the
pilot is framed so it never reads as a complete bill of materials.

It adds no rationale data and changes no source record.

## 2. Evidence baseline

| Fact | Value |
|---|---|
| Source | `build-text-2`, Book 2 text PDF, pages 12–16 |
| Sub-build | `lift-research-device`, Bag 7 |
| Sub-build steps | 41 |
| Rationale pilot occurrences | 12 |
| Source-stated rationales | 10 |
| Function claims | 10 |
| Reviewed step/session links | 12 |
| No-rationale occurrences | 2: `occ:bag7:step01.1-tan-2x8-plate`, `occ:bag7:step30-pin` |

The 10 rationales are `claim_type: source_stated` and `review_state:
source_stated`. The 12 step/session links are `reviewed`. The source is approved
and rights-provided. The pilot covers 12 of the sub-build's 41 steps; it is not a
bill of materials.

## 3. The rationale record

The projection reads `data/ontology/bag7-selection-rationales.json`:

```json
{
  "rationale_id": "rat:bag7:step05.1.2-attachment-plate",
  "occurrence_id": "occ:bag7:step05.1.2-attachment-plate",
  "step_id": "build-text-2#p013-step05.1.2-lift-research-device",
  "goal": "add the attachment point for the scissor portion of the lift",
  "rationale_text": "The dark gray 1x2 plate with a hole provides the attachment point where the scissor portion connects to the lift.",
  "claim_type": "source_stated",
  "review_state": "source_stated",
  "evidence": {
    "source_id": "build-text-2",
    "page": 13,
    "step": "5.1.2",
    "span": "Now, we'll add the attachment point for the scissor portion of the lift!"
  }
}
```

The `rationale_text` is the quote. `goal` is the short source-stated purpose.
The engine may shorten either for a band, but it may not add a reason.

## 4. Surfacing rule

A rationale surfaces as a **verbatim quote** when:

- the source record is approved and rights-provided;
- the step/session link is `reviewed`;
- the rationale's `claim_type` is `source_stated`.

This is a narrow refinement of the evidence contract, not a fifth provenance
class. #93 requires `reviewed` for derived claims; a source-stated quote is not
derived. The coach sees the distinction as a `Source-stated` tag, never as
`Reviewed`.

If any condition fails, the rationale is coach-only. The child sees the step
without a “Why this part?” answer.

## 5. Attachment

A rationale attaches to two surfaces:

- the exact `(build_id, sub_build, step)` occurrence;
- the requirement that the occurrence introduces.

If a requirement spans several steps, attach to the **first** step that
introduces it. If that step or requirement is not in the plan, the rationale is
not shown. There is no plan-level rationale blurb.

The child can ask “Why this part?” on the requirement tile or on the step; both
open the same record.

## 6. Retention

`Step` and `Requirement` gain an optional `rationale`:

```json
{
  "rationale_id": "rat:bag7:step05.1.2-attachment-plate",
  "occurrence_id": "occ:bag7:step05.1.2-attachment-plate",
  "goal": "add the attachment point for the scissor portion of the lift",
  "rationale_text": "The dark gray 1x2 plate with a hole provides the attachment point where the scissor portion connects to the lift.",
  "claim_type": "source_stated",
  "review_state": "source_stated",
  "availability_independent": true,
  "rationale_status": "source_stated",
  "evidence": {
    "source_id": "build-text-2",
    "page": 13,
    "step": "5.1.2",
    "span": "Now, we'll add the attachment point for the scissor portion of the lift!"
  },
  "provenance": {
    "class": "source_step",
    "source_kind": "build_guide",
    "source_path": "Session Material/bioglow-building-instrction-Text-2.pdf",
    "source_pdf": "bioglow-building-instrction-Text-2.pdf",
    "pdf_page": 13,
    "printed_page": 13,
    "step_key": "5.1.2",
    "step_id": "build-text-2#p013-step05.1.2-lift-research-device",
    "chunk_id": "build-text-2#p013-step05.1.2-lift-research-device",
    "hash": "sha256:...",
    "review_state": "source_stated",
    "approval_state": "approved",
    "rights_status": "provided"
  }
}
```

Rules:

- `hash` is computed at composition time from the **rationale record**, using
  #93's canonical JSON rule.
- `printed_page` equals the PDF page for the Book 2 text source. If a future
  source separates them, carry both.
- `occurrence_id` and `evidence.span` are retained even when the projection is
  shortened for the child.
- The crop or page image is display-only and is not a locator.
- The rationale is copied into the plan; the source record is not.

## 7. No-rationale occurrences

The tan 2×8 plate at step 1.1 and the step-30 pin have no stated reason. The
engine says so:

| Band | Child copy |
|---|---|
| Sprout | “The guide does not say why.” |
| Builder | “The guide lists this part but does not say why.” |
| Innovator | “The guide lists the tan 2×8 plate at step 1.1 but gives no selection reason.” |

- `rationale_status: absent` on the step/requirement.
- The occurrence locator is retained for the coach.
- The function claim is **not** reused as a reason. “Place the part” is an action,
  not a selection rationale.
- The child is not sent to “Ask your coach” unless the child asks a question the
  source cannot answer.

## 8. Coverage framing

The plan carries a coach-only coverage object when a Bag 7 kit is used:

```json
{
  "sub_build_id": "lift-research-device",
  "sub_build_steps": 41,
  "occurrences": 12,
  "rationales": 10,
  "absent": 2,
  "complete_bom": false,
  "scope": "pilot"
}
```

- It lives in `review.rationale_coverage`.
- The child never sees the counts. The child sees the plan's own requirements
  and the available reasons.
- The plan's requirements are complete for the composed game. The pilot is a
  subset of the source sub-build, not the plan's bill of materials.
- The coach sees a scope note: “12 of 41 steps; 10 reasons; not a complete bill
  of materials.”
- The engine never says “these are all the parts” or “the guide uses only these
  parts.”

## 9. Availability independence

A rationale explains the **source build's** choice. It is not an inventory or
substitution claim.

- Child copy is scoped: “In the guide, the dark gray 1×2 plate…” — never “You
  have…”.
- The rationale never resolves a requirement, adds stock, or changes a
  candidate. The resolver alone decides availability.
- If the child swaps the part:
  - the source rationale stays about the guide's part;
  - the substitute gets its own relation sentence (`Swap:`);
  - a `representation_only` substitute never inherits the rationale;
  - a `function_preserving` substitute does not receive a source-stated reason
    it never had.
- The coach sees the source rationale and the swap as separate facts.

## 10. Child and coach display

### 10.1 Child

- A “Why this part?” control on the requirement tile and on the step.
- The answer is a shortened quote, a class phrase (“From the Build Guide.”), and
  a reference: “Build guide, page 13, step 5.1.2.”
- The child never sees `source_stated`, a rationale ID, an occurrence ID, a hash,
  or a coverage count.
- The band transform may shorten; it may not add a reason.

### 10.2 Coach

- The full `rationale_text` and `goal`.
- `rationale_id`, `occurrence_id`, page, step, and evidence span.
- The `Source-stated` tag, plus `Reviewed` on the step link.
- `availability_independent: true`.
- `rationale_status` (`source_stated` or `absent`) and the coverage object.

## 11. Invariants

1. A rationale is source-stated; no derived reason is presented as source.
2. `source_stated` surfaces only as a quote when the source is approved and
   rights-provided and the step link is reviewed.
3. A rationale attaches only to its occurrence's first step and requirement.
4. A part or step outside the 12 occurrences has no rationale.
5. A no-rationale occurrence says so; the function claim is never substituted.
6. A rationale never changes availability, a candidate, or an allocation.
7. The 12-occurrence pilot is never presented as a complete bill of materials.
8. Coverage counts are coach-only.
9. A band transform may shorten a rationale but never add one.
10. The source record is copied as an immutable snapshot; the plan does not read
    it at render time.

## 12. What this does not decide

- New rationale data for Book 1, the Book 2 creatures, Bag 8, or any other
  sub-build; all remain at zero.
- The exact child wording for every theme and band; that is content.
- The visual design of the “Why this part?” panel.
- The page/crop pipeline.
- The A-Maze-Ing prototype ([#96](https://github.com/tayo-boboa/boboalego/issues/96)).
- The resolver algorithm; the rationale never changes it.

## 13. Acceptance implications

#101 must assert at least:

- all 10 rationales surface with a `source_step`/`build_guide` locator, a computed
  hash, and the `Source-stated` tag;
- the two no-rationale occurrences produce the “does not say why” copy and no
  function-claim reason;
- a rationale appears on both the step and the requirement;
- no rationale appears for a step or part outside the 12 occurrences;
- the coverage object is 41 / 12 / 10 / 2 with `complete_bom: false` and is
  coach-only;
- a short or swapped requirement does not turn the rationale into an
  availability claim;
- a `representation_only` swap does not inherit a rationale;
- the child view has no rationale ID, hash, or coverage count;
- the same plan inputs replay the same rationale text, locator, and hash.
