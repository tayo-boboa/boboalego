# T-068 — Extract OCR text and image layers for approved extended resources

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#74](https://github.com/tayo-boboa/boboalego/issues/74)
- **Parent:** T-062 / #68
- **Depends on:** T-063 / #70 corrected source register; T-064 / #69 ontology contract; owner rights/safety approval
- **Rights/safety:** Approved by owner on 2026-12-05 for all 57 sources; content and audience review remain separate
- **Spec:** 0016; ELR-01..ELR-03, ELR-08, ELR-15
- **Related:** T-008 OCR worker; T-043 part image assets; T-051 visual regions; T-056 visual context

## Goal

Produce real extraction, OCR, and image-layer artifacts for approved extended
resources, with explicit provenance and review state. This is a processing
ticket; T-063 remains the governance registry and T-066 remains semantic-only.

## Scope

- Run native text extraction for approved sources that do not already have it.
- Run OCR only for scanned/image-only pages where native text is insufficient.
- Produce source-located image pages/crops/regions with stable locators and
  review state where the approved use requires them.
- Record per-source text, OCR, and image-layer outcomes, including failures,
  low-confidence pages, and unavailable content.
- Reuse the existing ingestion/OCR/visual pipelines rather than creating a
  parallel extractor. Do not add sources to `data/manifest.json` until the
  owner approves the source.
- Do not infer visual meaning or BIOGLOW alignment from OCR text.

## Acceptance criteria

- [ ] Only owner-approved, rights-cleared sources are processed.
- [ ] Every processed source records text-extraction, OCR, and image-layer
      outcome separately.
- [ ] Native text is preferred; OCR runs only where justified and records page,
      confidence, method, and source hash.
- [ ] Image pages/crops/regions have stable source locators and explicit
      review state; no visual observation is invented from OCR.
- [ ] Failed, partial, low-confidence, and unavailable results remain visible.
- [ ] Rebuilds are deterministic and never modify source files.
- [ ] No source is auto-added to the manifest, approved, or released.
- [ ] T-013 ranking, T-041 constraints, and T-066 semantic artifacts remain
      unchanged.

## Blocked by

- T-063 and T-064 are complete.
- Owner rights/safety approval was received on 2026-12-05; content and audience review remain separate.
- Any manifest ingestion or downstream release requires separate owner approval.
