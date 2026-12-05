# T-071 — Source-family and snapshot register 1.1

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#79](https://github.com/tayo-boboa/boboalego/issues/79)
- **Parent:** T-070 / [#76](https://github.com/tayo-boboa/boboalego/issues/76)
- **Depends on:** None for the schema; spec 0017 approval
- **Spec:** 0017 §4.2, §4.6, §4.9; CMP-01..CMP-03, CMP-07, CMP-08, CMP-14
- **Related:** T-063 / [#70](https://github.com/tayo-boboa/boboalego/issues/70) (closed baseline)

## Goal

Extend the governed source-register schema and loader additively to 1.1 so that
external sources can be represented as source families with immutable snapshots,
while existing 1.0 local-file registers remain loadable.

## Scope

- Add `source_families` and `snapshots` to the source-register contract.
- Add source-family fields for publisher, canonical URL, source type, rights
  basis, licence/terms, attribution, redistribution, adaptation, approval, and
  audience.
- Add snapshot fields for URL, retrieval time, HTTP status, media type, content
  hash, storage mode, rights/approval, and locator.
- Add URL/path safety validation: `https`, no credentials, no `..`, no local
  path for web sources, no non-canonical query identity.
- Add a second register instance `complementary-learning-resources` using the
  same schema; keep the 57-file `extended-learning-resources` instance closed.
- Add deterministic build/load/write seams.
- Do not populate the six source families in this ticket; that is T-076.

## Acceptance criteria

- [x] A 1.1 source family validates and loads with stable `XLR-*` identity.
- [x] A snapshot validates and resolves to exactly one family.
- [x] Existing 1.0 registers load unchanged; local-file fields are not required
  on web sources.
- [x] Non-`https`, local-path, credential, `..`, and non-canonical query URLs
  are rejected.
- [x] A web source cannot use a local `path`; a local file cannot require a
  snapshot.
- [x] Storage modes (`metadata_only`, `private_cache`, `tracked`) are validated
  against the rights basis.
- [x] Rebuilds are deterministic; retrieval timestamps do not affect canonical
  output.
- [x] No source file or `data/manifest.json` is modified; no network call is
  made at load time.

## Closeout evidence

- `src/bioglow/source_register.py` adds `SourceFamily` and `Snapshot` records,
  additive 1.1 register fields, URL/path validation, schema 1.0/1.1
  compatibility, family/snapshot cross-reference checks, rights-aware storage
  checks, and deterministic 1.1 write support. Existing 1.0 build/write output
  omits the new collections.
- `tests/test_source_register.py` adds 20 source-family/snapshot tests covering
  valid load, 1.0 compatibility, URL/path safety, field enums, snapshot fields,
  family/snapshot links, duplicates, storage/rights, and deterministic
  write/load round trips.
- Full suite passes; Ruff passes. Mypy passes for `source_register.py`; the
  repository-wide mypy run retains pre-existing unrelated errors in
  `ingest/pdf.py` and `ingest/xlsx.py`.
- No source file, `data/manifest.json`, T-013 ranking, T-041 constraint, or
  existing register was modified.

## Blocked by

- None for the schema/loader. T-076 owns population of the six families.
