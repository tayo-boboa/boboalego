# T-046 - Match inventory part images to text-build concepts

- **Milestone:** M2
- **Status:** In Progress (implementation and QA complete; real-corpus links await reviewed evidence)
- **GitHub issue:** [#46](https://github.com/tayo-boboa/boboalego/issues/46)
- **Parent:** T-044 / #44
- **Depends on:** T-040, T-043, T-044
- **Spec:** 0013; MATCH-01..MATCH-10
- **Estimate:** 1.5 days

## Goal

Match the 277 inventory element images to text-build part concepts and occurrences using the ontology plus source-located instructions, without forcing an unsupported identity match.

## Scope

- Exact SHA-256 raster identity first; perceptual hash only as a reviewable candidate.
- Bind element/concept links only with source evidence and explicit review state.
- Check text constraints for category, colour, and dimensions; missing attributes downgrade a reviewed link to `needs_review`.
- Propose occurrence-to-element candidates only from reviewed links; never rewrite raw OCR or text records.
- Keep multiple candidates, conflicts, and missing evidence in a deterministic review queue.
- Report exact/ambiguous/unmatched coverage and unsupported links.

## Deliverables

- `src/bioglow/matching/part_matching.py`
- `scripts/match_inventory_parts.py`
- Deterministic link loader and QA report
- `tests/test_part_matching.py`

## Acceptance

- [x] MATCH-01: exact raster or reviewed perceptual-hash identity links a callout image to the corresponding inventory element.
- [x] MATCH-02: a text concept plus a callout image binds `concept_id` to `element_id` with source evidence and a match method.
- [x] MATCH-03: multiple candidates, missing evidence, or conflicting colour/dimensions remain `needs_review`; no forced identity.
- [x] MATCH-04: quantity and colour/page-grouping conflicts are flagged, not silently resolved.
- [x] MATCH-05: no element ID, official name, or design ID is inferred from an image alone or from an element-ID prefix.
- [x] MATCH-06: occurrence-to-element links appear only after review; raw OCR/text remains unchanged.
- [x] MATCH-07: repeated runs over unchanged inputs produce deterministic matches and a deterministic review queue.
- [x] MATCH-08: exact matching works with no vision key; visual observation remains optional and reviewed.
- [x] MATCH-09: QA reports exact/ambiguous/unmatched coverage and unsupported links.
- [x] MATCH-10: existing registry, image, and step-record tests remain green.

## Dependencies and status

- #40 provides source-located text records and callout crops.
- #43 provides 277 native image assets and hashes.
- #44 provides the project-scoped registry and reviewed profiles.
- All three dependencies are closed; implementation is complete. The real registry currently has no reviewed callout-to-inventory evidence, so all 277 elements remain queued rather than guessed.

## Out of scope

- Full manual review of all 277 elements.
- Official catalogue/design-ID lookup.
- Runtime vision or web calls.
- Rewriting raw OCR or source text.
- A new ontology; this consumes the #44 registry and #40 records.

## References

- `docs/spec/0013-part-vocabulary-and-semantic-ontology.md`
- `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md`
- `docs/research/2026-12-04-part-taxonomy-from-text-builds.md`
- `docs/research/2026-12-04-part-vocabulary-and-ontology.md`

## TDD evidence

- 14 focused tests cover exact SHA-256 identity, perceptual candidates, evidence-required links, text-constraint conflicts, missing-attribute downgrade, occurrence enrichment, ambiguity, pending-link suppression, conflict queue, report counts, link-file loading, real-seed asset resolution, and deterministic reports.
- Full suite: 162 passed, 1 skipped; Ruff and strict mypy clean.
- Real corpus: 277 inventory assets resolved, 122 concepts, 0 reviewed links, 277 unmatched elements, 0 unsupported links.
- The real QA report intentionally queues all 277 elements because no callout-to-inventory evidence is reviewed yet; no identity is inferred from image alone.
