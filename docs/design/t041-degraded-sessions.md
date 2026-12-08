# T-041 degraded-session content policy

- **Status:** Accepted content policy. No source or registry change.
- **Date:** 2026-12-08
- **Ticket:** [#98 Define the degraded-session content policy](https://github.com/tayo-boboa/boboalego/issues/98)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](../adr/0015-buildplan-object.md)
- **Decision:** [ADR-0017](../adr/0017-degraded-session-evidence.md)
- **Depends on:** [activity patterns](t041-activity-patterns.md), [evidence and provenance](t041-evidence-provenance.md), [materials resolver](t041-materials-resolver.md), [content plan](t041-game-co-creation-content-plan.md)

## 1. Scope

Sessions 1, 2, 5, and 6 have source build-text records. Sessions 3, 4, 7, 8, 9,
and 10 do not. This document defines how those six sessions stay
Guide/slide/lesson-grounded in a `BuildPlan` without inventing build steps, part
identities, placement, verification, safety, or rationale.

It defines no new source content and changes no registry or ontology record.

## 2. Evidence baseline

| Session | Build-text | Source support | Notes |
|---|---|---|---|
| 1 Canopy | Yes | Book 1 `book-1-explore-set`; 109 steps, 159 occurrences | Slide says Bags 1–2 and 1–3; preserve the tension |
| 2 Creatures | Yes | Book 2 creatures; 159 steps | 0 selection rationales |
| 3 Animal Alarm | No | SPIKE App lesson; slides and notebook pages 12–13 | Lesson-shaped |
| 4 Treehouse Camp | No | SPIKE App lesson; slides and notebook pages 14–15 | Lesson-shaped |
| 5 Science Helpers | Yes | Book 2 Bag 7; 41 steps, 10 source-stated rationales | The rationale pilot is #97 |
| 6 Research Tools | Yes | Book 2 Bag 8; 13 steps | Camera is a slide prompt, not a build step |
| 7 Dream Treehouse | No | Slides and notebook pages 20, 28–29 | Slide-shaped |
| 8 Team Model | No | Slides and notebook page 22; page 23 exists but is unindexed | Page 23 is the Team Model Requirements page |
| 9 Team Poster | No | Slides and notebook pages 25–26 | Slide-shaped |
| 10 Prepare for Event | No | Slides and notebook page 27 | Slide-shaped |

Review state matters. Sessions 1–3 contain 76 `needs_review` units out of 135;
Sessions 4/6/7 contain 60 of 108; Sessions 8–10 contain 12 of 52. A
`needs_review` or `candidate` unit is never a child claim.

## 3. The four tiers

| Tier | Meaning |
|---|---|
| `build_backed` | The session has source build-text and visual records. |
| `lesson_backed` | The session is a SPIKE App lesson; the plan uses its reviewed slides and notebook pages. No build-text exists. |
| `slide_backed` | The session is Guide/slide/notebook-shaped. No build-text or lesson text exists. |
| `coach_only` | The only available unit is `needs_review` or `candidate`, or no reviewed source exists. The child sees “Ask your coach”; the coach sees the source. |

A **child-facing** plan is at best `slide_backed`; `coach_only` means no plan
reaches the child. The child never sees the tier label. The coach sees a
`Build-backed`, `Lesson-backed`, `Slide-backed`, or `Coach-only` badge.

### 3.1 Plan tier and claim tier

- `BuildPlan.evidence_tier` is the **session's** tier.
- A claim carries `Provenance.evidence_tier`; it may be weaker than the plan.
  For example, Session 6 is `build_backed`, but its camera prompt is
  `slide_backed`.
- A claim is never stronger than the plan. A build-backed kit does **not** upgrade
  a slide-backed session; a slide prompt does **not** downgrade a build-backed
  session, but the claim is marked.
- If a claim depends on a unit that is not reviewed, the claim is `coach_only`
  and does not surface.

## 4. Claim allowlist

| Claim | `build_backed` | `lesson_backed` | `slide_backed` | `coach_only` |
|---|---|---|---|---|
| Goal, summary, rules | Yes | Yes, reviewed | Yes, reviewed | No |
| Roles and discussion prompts | Yes | Yes | Yes | No |
| One source-supported adaptation | Yes | Yes | Yes | No |
| Build step | Yes, from build-text or a content-pack primitive | No | No | No |
| Part identity | Yes, from build-text or the resolver | No | No | No |
| Placement | Yes, from a primitive or content pack | No | No | No |
| Verification | Yes, from build-text or content pack | No | No | No |
| Safety | Yes, from a source step or a coach-authored profile | Coach-authored only | Coach-authored only | No |
| Source-stated rationale | Yes, per #97 | No | No | No |
| Material substitution | Yes, via the resolver | Yes, but the build facts still belong to the kit | Yes, but the build facts still belong to the kit | No |

Consequences:

- A slide showing a model cannot become a build step.
- A visible part in a slide image cannot become a requirement.
- A slide/lesson cannot supply a verification, a placement, a safety claim, or a
  rationale.
- A degraded plan with no build kit has **no build steps**; it is a discussion,
  role-play, matching, or planning plan.
- If a degraded plan uses a build-backed kit, the kit steps keep their
  `build_guide` provenance. The plan's own session claims stay slide/lesson.

## 5. Missing page units

The source workbook and the page-unit pack can disagree. Three states:

| State | Meaning | Behaviour |
|---|---|---|
| `indexed` | The page unit exists and is reviewed. | Use it normally. |
| `page_present_unindexed` | The page exists in the workbook but has no extracted page unit. | Cite the printed page; the coach sees `page_unit_unindexed`; no invented page content. |
| `page_absent` | The page does not exist in the source. | A prompt that depends on it goes to “Ask your coach”. |
| `page_mislabeled` | The page exists but its label or role is wrong. | Use the corrected label; the coach sees the correction. |

Rules:

- Never substitute the nearest extracted page.
- A `page_present_unindexed` claim keeps the slide text and the printed page
  reference. The child can use the workbook. There is no page hash.
- A `page_absent` claim is not fabricated; the dependent prompt is coach-only.
- The coach sees the status and the exact source.

### 5.1 The two current cases

Both pages exist in `bioglow-student-engineering-book.pdf` and in
`data/raw/student-engineering-book/pages.json`. The PDF chunker merged page 9
into `#p008` (pages 8–9) and page 23 into `#p022` (pages 22–24). #159 added
page units `student-engineering-book#p009` and `#p023` with a `page_span` and
split the activity/requirements labels.

- **Session 1, page 9.** `slides-1#s09` tells the team to draw the animals on
  workbook page 9. The page is Session 1 Activity 2, “Canopy Connections.” State:
  `indexed`, `page_span: [8, 9]`. The plan cites workbook page 9; the slide's
  drawing instruction is valid.
- **Session 8, page 23.** `slides-8#s07` says to draw ideas on pages 22 and 23,
  but page 23 is the **Team Model Requirements** page, not a drawing page.
  State: `indexed`, `page_span: [22, 24]`. The page unit is correctly labelled;
  the slide copy is the mislabel. The plan cites page 22 for drawing and page 23
  for the requirements, and the coach sees the slide note. It never presents
  page 23 as a drawing surface.

The source-pack fix is [#159](https://github.com/tayo-boboa/boboalego/issues/159).

## 6. Session 6 camera

The camera is a **discussion prompt**, not a build step or a material.

`slides-6#s08` asks: “Why do scientists use cameras to learn about nature?” It
is reviewed and slide-backed. The plan carries it as a `DiscussionPrompt`:

```json
{
  "prompt_id": "prompt-s6-camera",
  "turn": "notice",
  "text": {
    "text": "Why do scientists use cameras to learn about nature?",
    "speech": "Why do scientists use cameras to learn about nature?",
    "provenance": [
      {
        "class": "source_step",
        "source_kind": "slide",
        "source_id": "slides-6",
        "slide": 8,
        "chunk_id": "slides-6#s08#c01",
        "hash": "sha256:...",
        "review_state": "reviewed",
        "evidence_tier": "slide_backed"
      }
    ]
  },
  "coach_note": "A research-tool discussion, not a build instruction.",
  "material": null,
  "placement": null,
  "verification": null,
  "safety": null
}
```

Rules:

- It may appear in the notice or choose turn; it never appears in the build
  phase.
- It has no material, placement, verification, or safety.
- It never becomes a requirement or a household “camera” material.
- The child sees a question; the coach sees the slide locator.

## 7. Marking degraded evidence

A session record carries:

| Field | Type | Meaning |
|---|---|---|
| `evidence_tier` | `build_backed` \| `lesson_backed` \| `slide_backed` \| `coach_only` | The session's support. |
| `build_support` | `build_text` \| `kit` \| `none` | Whether the session has source build-text, only a kit, or no build. |

A claim carries `Provenance.evidence_tier`. The plan carries
`BuildPlan.evidence_tier`.

The content pack is rejected when any of these fails:

1. A build step, part identity, placement, or verification has an
   `evidence_tier` other than `build_backed`.
2. A build claim's `source_kind` is `slide` or `lesson`.
3. A slide/lesson claim asserts a build step, part, placement, verification,
   safety, or rationale.
4. A `needs_review` or `candidate` unit is used as a child claim.
5. A `page_present_unindexed` or `page_absent` reference is replaced with a
   different page.
6. A `DiscussionPrompt` carries a material, placement, verification, or safety.
7. A degraded plan has no `evidence_tier` or no page status on a page-dependent
   claim.
8. A child-facing string has no spoken form.

## 8. Mapping to the four provenance classes

No fifth class is added. `source_kind` distinguishes the source.

| Class | `source_kind` | Used for |
|---|---|---|
| `source_step` | `build_guide` | Build-text steps, parts, verification, source-stated rationale. |
| `source_step` | `content_pack` | Authored primitives, pattern rules, test steps. |
| `source_step` | `slide` | Guide, slide, or notebook page units: goal, rules, roles, prompts. |
| `source_step` | `lesson` | SPIKE App lesson/notebook text: goal, activity, roles, prompts. |
| `substitution` | — | Reviewed material stand-ins. |
| `household_recipe` | — | Coach-authored household stand-ins. |
| `child_extra` | — | Child-authored variations. |

Locator floors:

| Source kind | Required locator fields |
|---|---|
| `slide` | `source_id`, `slide` or `page`, `chunk_id`, `hash`, `review_state`, `evidence_tier` |
| `lesson` | `source_id`, `page` or `section`, `chunk_id`, `hash`, `review_state`, `evidence_tier` |

`needs_review` and `candidate` are surfacing states, not classes. They never
reach the child.

## 9. `SourcedText` and `DiscussionPrompt`

`goal`, `summary`, and each rule become `SourcedText`:

```json
{
  "text": "Choose a rainforest research question.",
  "speech": "Choose a rainforest research question.",
  "provenance": [
    {
      "class": "source_step",
      "source_kind": "slide",
      "source_id": "slides-6",
      "slide": 6,
      "chunk_id": "slides-6#s06#c01",
      "hash": "sha256:...",
      "review_state": "reviewed",
      "evidence_tier": "slide_backed"
    }
  ]
}
```

- The child view unwraps `text` and `speech`.
- The coach view shows the provenance.
- A rule with no provenance is a content-pack rule, not a slide claim.
- A `DiscussionPrompt` has `prompt_id`, `turn`, `text: SourcedText`,
  `coach_note`, and null material, placement, verification, and safety.

## 10. Child and coach display

### 10.1 Child

- The goal, rules, roles, and prompts from reviewed slides/lessons.
- Build steps only when the plan has a build-backed kit or content-pack
  primitives.
- No tier label, no `needs_review`, no source code, no page-extraction note.
- Safety copy is coach-authored; it is not presented as a slide fact.
- A page that exists but is unindexed is referenced as a normal workbook page.

### 10.2 Coach

- The plan tier badge and the per-claim tier.
- `build_support`.
- Every source locator.
- The `page_unit_status` and any `page_unit_unindexed` or `page_mislabeled`
  diagnostic.
- `needs_review` units that were hidden.
- The `Reviewed`, `Source-stated`, `Cleared`, `Coach only`, and `Extra` badges
  from the evidence contract.

## 11. Invariants

1. A plan's tier is its session's tier; a claim may be weaker, never stronger.
2. A build step, part identity, placement, or verification requires a
   build-backed source or a content-pack primitive.
3. A slide or lesson never supplies a build fact or a source-stated rationale.
4. A `needs_review` or `candidate` unit never surfaces to the child.
5. A missing page is never replaced with another page.
6. A discussion prompt has no material, placement, verification, or safety and
   never sits in the build phase.
7. Safety in a degraded plan is coach-authored, not inferred from a slide.
8. The child never sees the tier; the coach does.
9. The four provenance classes are unchanged; `source_kind` distinguishes
   build-guide, content-pack, slide, and lesson sources.
10. The content lint rejects a silent upgrade.

## 12. What this does not decide

- The exact wording, tone, and theme frame per session and band.
- The source-pack extraction fix for pages 9 and 23 ([#159](https://github.com/tayo-boboa/boboalego/issues/159)).
- The internal shape of the session record artifact; that is implementation.
- The UI panel for the tier badge or the page diagnostic.
- The optional text-generation adapter ([#99](https://github.com/tayo-boboa/boboalego/issues/99)).
- The A-Maze-Ing sample ([#96](https://github.com/tayo-boboa/boboalego/issues/96)).
- The acceptance fixtures ([#101](https://github.com/tayo-boboa/boboalego/issues/101)).

## 13. Acceptance implications

#101 must assert at least:

- Sessions 3, 4, 7, 8, 9, and 10 produce lesson-backed or slide-backed plans with
  no invented build steps, parts, placement, verification, or rationale.
- Sessions 1, 2, 5, and 6 still produce build-backed plans.
- A build-backed kit inside a slide-backed session keeps its build provenance and
  does not upgrade the plan tier.
- A `needs_review` slide is coach-only and never appears in child copy.
- Session 1 page 9 and Session 8 page 23 are marked unindexed; p23 is not a
  drawing page; no nearest-page substitution.
- Session 6’s camera is a discussion prompt with no material, placement,
  verification, or safety.
- A slide/lesson claim cannot be a build step or a rationale; the lint rejects
  it.
- The coach sees the plan tier, per-claim tier, page status, and hidden units;
  the child sees none of them.
- The same inputs replay the same tiers, locators, and diagnostics.
