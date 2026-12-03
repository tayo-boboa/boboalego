# ADR-0010: Source-located build knowledge, targeted vision

- **Status:** Accepted
- **Date:** 2026-12-03

## Context

The build books have OCR-readable text instructions as well as scanned
diagrams. The existing ingestion contract requires a prose vision caption for
every step. The owner wants reusable part taxonomy and step relationships for
retrieval, future study guides, and games, without runtime vision-model costs.

Captions can repeat facts already stated in text or shown in callouts, while
typed records make parts, counts, actions, sequence, and placement relationships
more directly queryable. Some visual-only facts may remain unavailable from
text, and OCR or relational extraction can be uncertain.

## Decision

- The required build knowledge output is a source-located step record with
  typed part concepts/occurrences, actions, and relations.
- Each populated fact/relation retains source provenance and review status;
  unknown or ambiguous values remain explicitly unknown/unresolved.
- Preserve original OCR text and page/crop evidence. Vision is targeted at
  unresolved image-grounded fields or sampled QA during ingestion; a prose
  caption is not mandatory for every step.
- Build-step retrieval, Build Mode, and future study-guide/game runtime paths
  use stored records and make no vision-model calls. Optional text generation
  and unrelated product vision features remain separately accounted.
- Future games/study guides are enabled by the data contract but are not new
  scope here; existing curriculum and safety constraints remain in force.

## Consequences

- Part, step, sequence, and relation queries can use structured data and
  deterministic verbalizations rather than depending on caption phrasing.
- Every derived statement must retain evidence and distinguish source text,
  OCR, visual observation, and uncertainty.
- Targeted visual extraction may still incur one-time ingestion cost; runtime
  vision cost for build knowledge is zero.
- Existing T-009 caption acceptance and dependent implementation notes must be
  revised through the issue/ticket workflow before implementation is considered
  aligned.
- Changing the chunk/record contract requires re-ingestion and index rebuild,
  consistent with ADR-0003.
