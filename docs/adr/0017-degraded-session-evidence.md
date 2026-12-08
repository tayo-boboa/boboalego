# ADR-0017: Degraded-session evidence tiers

- **Status:** Accepted
- **Date:** 2026-12-08
- **Ticket:** [#98 Define the degraded-session content policy](https://github.com/tayo-boboa/boboalego/issues/98)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](0015-buildplan-object.md)
- **Design:** [T-041 degraded-session content policy](../design/t041-degraded-sessions.md)

## Context

Six sessions have no source build-text: 3, 4, 7, 8, 9, and 10. They still need a
child-facing `BuildPlan` for the bounded activity patterns. The content plan
forbids inventing build steps, part identities, placement, verification, safety,
or rationale for them.

The evidence is uneven. Many slide and page units are `needs_review`. The
Student Engineering Book pages 9 and 23 exist in the workbook but are missing
from the page-unit pack; page 23 is also mislabeled by its slide as a drawing
page. Session 6’s camera is a slide question, not a build instruction.

Without a tier model, an author or test can silently turn a slide into a build
step, or a `needs_review` unit into a child claim.

## Decision

### Four tiers

| Tier | Meaning |
|---|---|
| `build_backed` | Source build-text and visual records. |
| `lesson_backed` | SPIKE App lesson; reviewed slides and notebook pages; no build-text. |
| `slide_backed` | Guide/slide/notebook-shaped; no build-text or lesson text. |
| `coach_only` | Only `needs_review`/candidate units, or no reviewed source. |

A child-facing plan is at best `slide_backed`; `coach_only` never reaches the
child. The child never sees the tier; the coach does.

### Plan and claim tiers

`BuildPlan.evidence_tier` is the session’s tier. `Provenance.evidence_tier` is
the claim’s tier. A claim may be weaker than the plan, never stronger. A
build-backed kit does not upgrade a slide-backed session; a slide prompt does not
downgrade a build-backed session, but the claim is marked.

### Claim allowlist

A build step, part identity, placement, or verification requires
`build_backed` and a `build_guide` or `content_pack` source. A slide or lesson
supplies only the session goal, summary, rules, roles, prompts, and one
source-supported adaptation. It never supplies a build fact, safety claim, or
source-stated rationale. Safety in a degraded plan is coach-authored.

### Page-unit states

`indexed`, `page_present_unindexed`, `page_absent`, `page_mislabeled`. A page
that exists in the workbook but not in the pack is cited as a printed page with a
coach diagnostic. A missing page is never replaced with the nearest page. The
current p9 and p23 cases are `page_present_unindexed`; p23 is also
`page_mislabeled`.

### Discussion prompts

The Session 6 camera is a `DiscussionPrompt`, not a `Step` or `Requirement`. It
has a slide locator and null material, placement, verification, and safety. It
appears in the notice or choose turn, never in the build phase.

### Marking

A session record carries `evidence_tier` and
`build_support: build_text | kit | none`. A claim carries
`Provenance.evidence_tier`. `source_step.source_kind` gains `slide` and `lesson`.
`goal`, `summary`, and `rules[]` become `SourcedText` (`text`, `speech`,
`provenance[]`). A content lint rejects a build claim from a slide/lesson and a
child claim from a `needs_review`/candidate unit.

### Mapping to the four classes

No fifth class is added:

| Class | Source kind |
|---|---|
| `source_step` | `build_guide`, `content_pack`, `slide`, or `lesson` |
| `substitution` | Reviewed material stand-in |
| `household_recipe` | Coach-authored household stand-in |
| `child_extra` | Child-authored variation |

`needs_review` and `candidate` are surfacing states, not classes.

### Locator floors

- `slide`: `source_id`, `slide` or `page`, `chunk_id`, `hash`, `review_state`,
  `evidence_tier`.
- `lesson`: `source_id`, `page` or `section`, `chunk_id`, `hash`,
  `review_state`, `evidence_tier`.

## Consequences

- A slide-backed or lesson-backed plan can ship without pretending to be
  build-backed.
- A build-backed kit keeps its own provenance inside a degraded session.
- A coach can see the plan tier, the claim tier, the page status, and the hidden
  `needs_review` units.
- A test or author cannot silently upgrade a slide into a build step; the lint
  fails.
- Page extraction gaps become visible diagnostics instead of invented content.
- The four provenance classes and #93’s evidence contract remain intact.
- No code, data, or release state changes in this ticket.

## Amendment: page-unit correction

- **Date:** 2026-12-08
- **Ticket:** [#159 Extract and label Student Engineering Book pages 9 and 23](https://github.com/tayo-boboa/boboalego/issues/159)
- **Design:** [T-041 degraded-session content policy](../design/t041-degraded-sessions.md) §5.1

Pages 9 and 23 were not absent. The PDF chunker merged page 9 into
`student-engineering-book#p008` (pages 8–9) and page 23 into `#p022`
(pages 22–24), and labelled each chunk with its first page.

#159 added page units `student-engineering-book#p009` and `#p023` with a
`page_span` and split the activity/requirements labels. Both are `indexed`.
Page 23 is the **Team Model Requirements** page; the Session 8 slide’s “draw on
pages 22 and 23” is a slide-copy note, not a page-unit label. The page-state
model is unchanged.
