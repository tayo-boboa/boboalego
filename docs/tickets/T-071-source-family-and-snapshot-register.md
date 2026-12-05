# T-071 — Source-family and snapshot register 1.1

- **Milestone:** M3
- **Status:** Todo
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

- [ ] A 1.1 source family validates and loads with stable `XLR-*` identity.
- [ ] A snapshot validates and resolves to exactly one family.
- [ ] Existing 1.0 registers load unchanged; local-file fields are not required
  on web sources.
- [ ] Non-`https`, local-path, credential, `..`, and non-canonical query URLs
  are rejected.
- [ ] A web source cannot use a local `path`; a local file cannot require a
  snapshot.
- [ ] Storage modes (`metadata_only`, `private_cache`, `tracked`) are validated
  against the rights basis.
- [ ] Rebuilds are deterministic; retrieval timestamps do not affect canonical
  output.
- [ ] No source file or `data/manifest.json` is modified; no network call is
  made at load time.

## Blocked by

- T-070 parent coordination.
- Owner approval of the spec/ticket decomposition.
