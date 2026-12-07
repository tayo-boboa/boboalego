# ADR-0013: Project supplement sidecars into coach-only retrieval

- **Status:** Superseded by ADR-0014 for rights and audience scope
- **Date:** 2026-12-07

## Context

The supplement sidecars contain 978 page/step records, 1,185 part-candidate
rows, and 30 substitute cards, but `supplement-corpus.jsonl` previously indexed
only the 196 derived page annotations. The richer human semantics, verification
checks, and substitutes were therefore not answerable through retrieval.

## Decision

- `build_supplement_index` projects the sidecars into the same coach-only
  corpus as the teacher markdown:
  - `build_semantic` chunks from `supplement-build-pages.json`
  - `part_candidate` chunks from `supplement-build-parts.json`
  - `part_substitution` chunks from `part-substitutions.json`
- Every projected chunk keeps the existing supplement boundaries:
  `visibility=coach`, `review_state=needs_review`, `rights_status=pending`,
  `approval_state=candidate`, sessionless with reason `supplemental`.
- Chunk IDs are deterministic and derived from `record_id`, build/part row
  order, or `part-card:<part_id>#substitutes`.
- `answer_question` adds a substitution intent. A part query returns
  child-safe part suggestions in two ordered groups:
  - curriculum parts first, with the main-inventory and 45345/45401 quantities
    attached;
  - replacement ideas only if no curriculum part fits.
- Every suggestion still says a coach must confirm the swap; nothing applies
  automatically.
- Full guide prose, verification checks, and safety notes remain coach-only.
  Children receive only the part IDs, names, quantities, and replacement
  labels needed to choose a part.
- A named-build part question returns a short child-safe part list, limited to
  the most useful candidates, again without guide prose.
- Acceptance adds a seven-question supplement-build golden set that runs
  through the real answer builder and index, including child part-list and
  substitution questions.

## Consequences

- Build pages, part candidates, verification checks, safety notes, and
  substitute cards are retrievable by coaches with citations back to the
  sidecar record.
- Children can ask for part replacements and receive curriculum-first,
  coach-confirmed suggestions; full guide prose stays coach-only.
- The answer path keeps core evidence ahead of supplement evidence and keeps
  child output clean.
- Rebuilding the supplement corpus now requires the three sidecars. They are
  deterministic outputs of the guide semantics and inventory generators.
- Rights and review gates are unchanged. Nothing becomes releasable.
