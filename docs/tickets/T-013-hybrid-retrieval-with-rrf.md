# T-013 - Hybrid retrieval with RRF

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#13](https://github.com/tayo-boboa/boboalego/issues/13)
- **Depends on:** T-006, T-048 (#53 schema), T-050 (#55 cross-source pilot), T-051 (#56 visual-region metadata), T-054 (#59 rationale retrieval projection), T-071 (#79 source-family/snapshot register 1.1), T-072 (#78 semantic-unit register 1.1), T-073 (#77 content ontology 1.3)
- **Spec:** 0003 §4; RET-01..RET-03; 0017 §4.2–4.5, §4.7; CMP-02, CMP-04, CMP-16
- **Estimate:** 1 day (revised from 0.75 day for register/ontology compatibility)

## Schema inputs

- [T-071 / #79](https://github.com/tayo-boboa/boboalego/issues/79) — source-family and snapshot register 1.1. **Closed.**
- [T-072 / #78](https://github.com/tayo-boboa/boboalego/issues/78) — semantic-unit register 1.1 with structured profiles. **Closed.**
- [T-073 / #77](https://github.com/tayo-boboa/boboalego/issues/77) — content ontology 1.3 additive fields and compatibility. **Closed.**

These artifacts are complete. This ticket consumes them; it does not reopen them
or change RRF ranking.

## Goal

Retrieve with vector and BM25, fuse, filter, and diversify across canonical Guide
content and read-only supplemental registers, without changing the RRF ranking
rule, Guide authority, or T-041 constraints.

## Scope

- Vector top-20 and FTS5 top-20.
- RRF k=60; final 6-8 chunks.
- Filters: approved, visibility, age band, session.
- Max 3 chunks per doc unless named.
- Latency instrumentation.
- Load both governed register instances under the same 1.0/1.1 contract:
  - `extended-learning-resources` — schema 1.0, 57 local files, closed.
  - `complementary-learning-resources` — schema 1.1, six source families and
    immutable snapshots.
- Consume content ontology 1.3 metadata when present; keep 1.0, 1.1, and 1.2
  documents loadable without guessed fields.
- Apply supplemental eligibility gates before fusion, without changing canonical
  ranking or existing canonical filters:
  - `source_kind`/`authority_role` is supplemental;
  - `approval_state` and `review_state` are eligible;
  - `source_use` and `delivery_lane` are allowed for the retrieval consumer;
  - the referenced snapshot exists and is approved/reviewed;
  - rights, redistribution, and storage constraints permit retrieval.
- Preserve source/snapshot locators. External citations use `snapshot_id` plus a
  locator and do not require a local source path.
- Label supplemental chunks explicitly; never return them as Guide-authoritative
  or silently merge them into canonical results.
- Treat a changed snapshot as a new `snapshot_id`; old units remain attached to
  the old snapshot.
- Keep RRF scoring, final chunk count, and the diversity rule unchanged; the new
  gates only remove ineligible supplemental records.

## Out of scope

- Changing RRF k, score normalization, final count, or chunk-diversity behavior.
- Crosswalk approval (T-074) or release-seam gating (T-075).
- Indexing unapproved/candidate units, committing source bytes, or changing
  `data/manifest.json`.
- T-041 game mechanics or Guide curriculum authority.

## Deliverables

- `src/bioglow/retrieval.py`
- `tests/test_retrieval.py`

## Acceptance

- [x] Golden set hit@5 >= 9/10.
- [x] Unapproved and other-age chunks are excluded.
- [x] Retrieval p95 < 300 ms.
- [x] Diversity rule is enforced.
- [x] Schema 1.0 and 1.1 registers load side by side; the existing 57-file
      corpus behaves unchanged.
- [x] Content ontology 1.3 metadata is honored, and 1.0–1.2 documents still
      retrieve without guessed fields.
- [x] Supplemental chunks are excluded when approval, review, source use,
      delivery lane, snapshot, or rights/storage gates fail.
- [x] External citations retain `snapshot_id` and locator; no local file path is
      required.
- [x] Supplemental results are visibly labelled and cannot be presented as
      Guide-authoritative.
- [x] A rebuilt or changed snapshot is not silently re-pointed; old snapshot
      citations remain resolvable.
- [x] RRF ranking, final count, and diversity behavior are unchanged for
      canonical content.
- [x] T-041 and existing T-013 constraints are unchanged.

## Closeout evidence

- `src/bioglow/retrieval.py` adds `Index.hybrid_search()` for vector+FTS5 fusion with RRF `k=60`, deterministic tie-breaking, 6–8 final chunks, and the max-3-per-doc diversity rule with an explicit named-document override.
- `retrieve()` applies the default approved/kid filter, excludes supplemental chunks unless a policy approves their metadata, and labels supplemental results explicitly.
- `RegisterEligibility` gates supplemental chunks against the schema 1.0/1.1 source register, source family, snapshot, semantic unit, approval/review state, rights, redistribution, source use, and delivery lane. Missing evidence denies by default.
- `IndexFilters` now supports `approved` and `age_band` in both Chroma and FTS5. `age_band` includes `all` plus the requested member band.
- Chunk metadata and the FTS5 mirror now carry `source_id`, `snapshot_id`, `unit_id`, `source_kind`, `authority_role`, `approval_state`, `review_state`, `source_use`, and `delivery_lane`. Existing FTS tables are migrated by rename/create/copy, preserving lexical rows.
- `tests/test_retrieval.py` — 11 tests covering RRF scores and ranks, approved/visibility/age filters, diversity and named-doc override, default policy filters, supplemental labelling, candidate-unit denial, approved family/snapshot/unit eligibility, end-to-end supplemental exclusion with metadata preservation, a 10-query top-5 fixture, p95 latency under 300 ms, and legacy FTS migration.
- The fixture golden set is deterministic and local; the official evaluation harness remains T-017.
- Full suite, Ruff, and strict mypy pass. No source file, manifest, T-041 mechanics, or canonical Guide ranking was changed.

## Notes

- Supplemental chunks must carry `source_id`, `snapshot_id`, and `unit_id` in chunk metadata. Chunks without that evidence are treated as canonical and remain governed only by the standard index filters.
- Snapshot identity is preserved as metadata. A changed snapshot gets a new `snapshot_id`; retrieval never re-points an old citation.
