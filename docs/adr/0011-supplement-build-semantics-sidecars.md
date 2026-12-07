# ADR-0011: Sidecar artifacts for supplement-build semantics

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

The human-verify guides add build knowledge, part candidates, orientation,
spatial actions, verification checks, safety notes, and substitute edges. The
content ontology (`src/bioglow/assets/content_ontology.schema.json`, version
1.4) has no native fields for these records. Two options were considered:

1. Extend the content ontology to schema 1.5 and migrate existing records.
2. Keep the ontology stable and publish sidecar artifacts keyed by canonical
   build and record IDs.

The uploader verified the guides by building them, but that is not owner
sign-off, and the source rights remain unresolved. The field shapes are still
being validated against 42 builds, so a schema migration now would freeze
unstable fields.

## Decision

- Keep the content ontology at **1.4** for this phase.
- Publish **sidecar artifacts** with `schema_version: "1.0"`:
  - `data/ontology/supplement-build-registry.json`
  - `data/ontology/supplement-build-pages.json`
  - `data/ontology/supplement-build-parts.json`
  - `data/ontology/part-substitutions.json`
  - `data/ontology/book2-inventory-reconciliation.json`
- Key sidecar records by `build_id`, `record_id`, `part_id`, or `edge_id` so
  the index and answer builder can join without changing ontology records.
- Revisit a native schema version only after the sidecar fields survive review
  and acceptance.
- Keep `review_state="needs_review"` for every new record. Do not introduce a
  `human_verified` review state yet: uploader verification is recorded as
  provenance, not as approval.
- Keep `rights_status="pending"` and coach-only projection. No release or image
  redistribution is authorized.

## Consequences

- No migration or re-index is required for schema 1.4.
- Downstream code must join sidecars explicitly rather than expect native
  ontology fields.
- Acceptance and review evidence must validate the sidecars separately.
- The review policy is auditable in each artifact's `review_policy` block:
  uploader verification is true, owner sign-off is false, and approval stays
  false.
- If a native schema is adopted later, the sidecars become the migration input
  rather than throwaway data.
