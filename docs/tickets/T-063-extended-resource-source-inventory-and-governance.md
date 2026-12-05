# T-063 — Inventory and govern extended learning resource sources

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#70](https://github.com/tayo-boboa/boboalego/issues/70)
- **Parent:** T-062 / #68
- **Blocked by:** None for inventory; source approval remains an owner gate
- **Spec:** 0016; ELR-01..ELR-03, ELR-15

## Goal

Give reviewers a complete, deterministic source register for the 57 newly added
resources while preventing unreviewed sources from silently entering the
approved manifest or downstream use.

## Scope

- Account for all 57 files, including PDFs, spreadsheets, slide decks, and
  nested archive guidebooks.
- Preserve repository-relative paths, hashes, source format/counts, aliases,
  related-format relationships, extraction status, and meaningful-unit
  coverage.
- Record declared versus inferred audience, source role, rights/provenance
  state, approval state, visual-review state, and disposition.
- Keep byte-identical deduplication separate from probable related-format or
  subject overlap.
- Record source failures, unreadable content, and residual pages/sheets as
  explicit gaps.
- Do not add sources to `data/manifest.json` or publish/approve any source
  before owner/content-owner approval.

## Acceptance criteria

- [x] Every file in the research inventory resolves to one stable source ID and
  exact path/hash.
- [x] Rebuilds produce the same IDs, hashes, aliases, and coverage from
  unchanged source files.
- [x] Byte-identical duplicates are deduplicated with aliases preserved;
  non-identical related formats remain distinct.
- [x] Audience confidence distinguishes declared metadata from inferred
  audience; family remains `unknown` pending the caregiver schema decision.
- [x] Rights approval is explicit and auditable; content, audience, and
  semantic review remain pending.
- [x] Visual inspection and extraction methods are stated per source; text
  extraction is not represented as visual review.
- [x] OCR and image-layer availability are recorded separately from native text
  extraction and visual review.
- [x] All unresolved extraction/locator gaps have explicit coverage states.
- [x] No source file or existing manifest entry is modified by this ticket.

## Closeout evidence

- `src/bioglow/source_register.py` — public `build_source_register(root, research)`, `load_source_register(path)`, and deterministic `write_source_register(...)` seams. The loader validates duplicate IDs/hashes, path safety, aliases, related-source symmetry, audience confidence, separate text/OCR/image-layer states, rights/approval, and the no-manifest-mutation policy.
- `data/ontology/extended-learning-source-register.json` — 57 governed sources: 48 PDF, 7 XLSX, 2 PPTX. The owner approved rights and child-safety use for all 57 on 2026-12-05; `approval_state` is `approved_for_processing`, while content/audience review remains `needs_review`. Text extraction is recorded as complete, but OCR is `not_run` and image layers are `not_extracted` for all 57. 548 meaningful units and 448 grouped variants are linked to source scope. Nine sources carry explicit residual-scope gaps; 51 have incomplete visual review. The family sources remain audience `unknown`.
- `scripts/build_extended_source_register.py` — hashes current bytes, checks them against research metadata, and rebuilds deterministically without timestamps.
- `tests/test_source_register.py` — 19 tests covering valid/invalid loading, exact corpus coverage, duplicate/hash behavior, related-format symmetry, family audience, approval/rights gates, explicit text/OCR/image-layer states, residual/visual gaps, deterministic rebuild, deterministic writes, and unchanged `data/manifest.json`.
- Full suite, Ruff, and strict mypy pass. No source file, manifest entry, source approval, or downstream eligibility was changed.

## Correction note

The first closeout used a single `extraction_status=complete` for all sources, which was too coarse. The register now separates native text extraction, OCR status, visual-review status, and image-layer availability. For this corpus, OCR is `not_run` and image layers are `not_extracted`; visual review does not imply extracted image layers. OCR/image-layer production is tracked separately in T-068 / #74.\n\n## Processing-outcome precedence\n\nThe register's `ocr_status` and `image_layer_status` fields are a pre-processing governance snapshot, not live processing results. T-068 / #74 records actual extraction/OCR/image outcomes in `data/ontology/extended-learning-extraction.json`, and T-069 / #75 records visual review in `data/ontology/extended-learning-visual-descriptions.json`. Those artifacts supersede the register fields for processing outcomes. The register now carries a `processing_outcomes` pointer documenting this precedence; its per-source status fields are intentionally left unchanged so governance state and processing state stay distinct.

The owner approved source rights and child-safety use for all 57 sources on 2026-12-05. The register records this with reviewer/date/scope evidence. It does not approve content interpretations, audience assignments, or BIOGLOW alignment, and it does not authorize child-facing release.

## Blocked by

- T-062 owner approval.
- Owner/content-owner provenance, rights, and source-role review before source
  onboarding or downstream release.
