# ADR-0014: Human-verify publication clearance

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

The human-verify collection had remained `needs_review` / `rights_status=pending`
even after the guides were built and checked. The owner has now verified the
collection and cleared it for child-facing use, publication, download, and
redistribution, including the source PDFs, page images, and part images.

## Decision

- Apply a single owner clearance to the human-verify collection:
  - `review_state=reviewed`
  - `rights_status=provided`
  - `approval_state=approved`
  - `redistribution=allowed`
  - `publication_allowed=true`
  - `child_facing=true`
  - `downloadable=true`
- Record the decision in
  `data/review/human-verify-rights-clearance.json` with reviewer, date, scope,
  and attribution.
- Publish a deterministic download manifest at
  `data/publication/human-verify-manifest.json` listing every guide, source
  PDF, page image, part image, and ontology artifact with size and SHA-256.
- Keep attribution to the LEGO Education source material and the
  BIOGLOW/First Inspires curriculum.
- Allow child retrieval of cleared supplement chunks and child-safe part lists
  and substitute suggestions.
- Keep the rest of the foundation release gate unchanged: XLR rights, the
  grades 2–5 teacher corpus, and the internal-only session outline still block
  a foundation-wide release.

## Consequences

- The human-verify collection can be served to children and downloaded.
- Source PDFs and images are cleared for redistribution through the manifest.
- Acceptance now checks `reviewed`, `provided`, publication flags, and the
  download manifest.
- The global `release_blocked` flag remains true for unrelated pending rights.
