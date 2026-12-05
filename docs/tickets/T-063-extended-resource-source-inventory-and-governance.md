# T-063 — Inventory and govern extended learning resource sources

- **Milestone:** M3
- **Status:** Todo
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

- [ ] Every file in the research inventory resolves to one stable source ID and
  exact path/hash.
- [ ] Rebuilds produce the same IDs, hashes, aliases, and coverage from
  unchanged source files.
- [ ] Byte-identical duplicates are deduplicated with aliases preserved;
  non-identical related formats remain distinct.
- [ ] Audience confidence distinguishes declared metadata from inferred
  audience; family remains `unknown` pending the caregiver schema decision.
- [ ] Rights, provenance, and source approval remain unknown/pending until
  reviewed by the owner.
- [ ] Visual inspection and extraction methods are stated per source; text
  extraction is not represented as visual review.
- [ ] All unresolved extraction/locator gaps have explicit coverage states.
- [ ] No source file or existing manifest entry is modified by this ticket.

## Blocked by

- T-062 owner approval.
- Owner/content-owner provenance, rights, and source-role review before source
  onboarding or downstream release.
