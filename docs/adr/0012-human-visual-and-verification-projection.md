# ADR-0012: Human visual precedence and verification claims

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

Two kinds of visual description now exist:

- Derived page descriptions from the #136/#138 extraction path
  (`supplement-build-annotations.json`), generated from page images and text.
- Human guide descriptions in the semantic page records
  (`supplement-build-pages.json`), written while building the model.

The human guides also contain assembly verification and safety prose. Those
statements are not printed source steps, but they are the checks a coach would
actually use.

## Decision

### Visual descriptions

- The human guide `visual_representation.what_it_shows` **takes precedence for
  build-step answers**.
- Derived image descriptions remain as **supporting provenance** and are not
  overwritten.
- Conflicts are recorded, not silently resolved: the human text wins for
  learner- or coach-facing narration, while the derived record keeps its
  evidence and limitations.
- Every page carries `visual_representation.precedence = "human"` and a
  `derived_comparison` marker; the artifact carries a `visual_policy` block.
- Visual records stay coach-only and `needs_review`.

### Verification and safety claims

- Every verification line becomes a `verification_check` claim with:
  - `check_id`, `text`, `claim_type=verification_check`
  - `citation` containing guide path, source PDF, PDF page, printed page,
    record ID, step, and section
  - `relationship=verifies_assembly_instructions`
  - `coach_only=true`, `review_state=needs_review`, `rights_status=pending`
- Every safety line becomes a `safety_note` claim with the same citation shape
  plus a `safety_category` (`choking_hazard`, `pinch_point`, `projectile`,
  `electrical`, `fall_or_stability`, or `supervision`).
- Verification and safety claims are coach-only. They do not become
  child-facing instructions and do not approve the underlying build.

## Consequences

- The answer builder can cite a specific page and section for a check without
  inventing a source step.
- Derived visual evidence is preserved for audit while human text drives
  narration.
- Acceptance can test claim shape and citation completeness deterministically.
- Rights and review gates are unchanged: no release, no redistribution.
