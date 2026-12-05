# T-076 — Populate the six source families and 63 candidate units

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#82](https://github.com/tayo-boboa/boboalego/issues/82)
- **Parent:** T-070 / [#76](https://github.com/tayo-boboa/boboalego/issues/76)
- **Depends on:** T-071, T-072, T-073, T-074
- **Spec:** 0017 §4.2, §4.3, §4.6, §4.10; CMP-01, CMP-04, CMP-15, CMP-17
- **Related:** T-069 / [#75](https://github.com/tayo-boboa/boboalego/issues/75) (visual descriptions, closed; not review of these six)

## Goal

Populate the six selected complementary source families and their first-pass
candidate units under the 1.1 source/snapshot and semantic-unit contracts,
without downloading copyrighted files into the repository or approving any
source or unit.

## Scope

- Register the six families: Rainforest Alliance, WWF Wild Classroom, PBS Kids
  Design Squad, Exploratorium Tinkering/Science Snacks, LEGO Build the Change,
  Institute of Play.
- Record snapshots for reviewed pages/PDFs with URL, retrieval time, HTTP
  status, media type, hash, storage, rights, and review state.
- Populate the 63 candidate units: Rainforest Alliance 6, WWF 17, PBS 10,
  Exploratorium 12, Build the Change 7, Institute of Play 11.
- Record structured material, time, age, safety, accessibility, game, source-use,
  and lane profiles only where the source supports them.
- Keep every source and unit `candidate`/`needs_review`; no approval.
- Use metadata-only/private-cache storage for free-access copyrighted sources;
  only open-licence sources may have extracted text/units stored.
- Do not bulk-download or commit copyrighted PDFs.
- Do not claim visual review; record `not_visually_reviewed` where applicable.
- Do not add session/outcome links; crosswalks are T-074.
- Do not modify `docs/source/`, `data/manifest.json`, T-041, or T-013.

## Acceptance criteria

- [x] All six source families are registered with stable `XLR-*` IDs.
- [x] Every populated unit resolves to a source family and snapshot.
- [x] The unit count is 63 and every unit is `candidate`/`needs_review`.
- [x] Rights/storage modes match the source: no copyrighted full PDFs committed.
- [x] WWF and Build the Change are reviewed manually where automated access or
  forms block retrieval.
- [x] Visual-review status is explicit; no visual meaning is inferred from text.
- [x] No source/unit is approved; no T-041 or T-013 change.
- [x] Coverage reports account for all six families and all 63 units.

## Closeout evidence

- `src/bioglow/complementary_corpus.py` builds the deterministic first-pass
  corpus from six source families and 63 candidate units.
- `data/ontology/complementary-learning-source-register.json` registers 6
  families and 9 metadata-only snapshots with real landing-page/PDF hashes.
- `data/ontology/complementary-semantic-units.json` contains 63 units:
  XLR-001 6, XLR-002 17, XLR-003 10, XLR-004 12, XLR-005 7, XLR-006 11.
- Every unit is `candidate`/`needs_review`, resolves to its family/snapshot,
  carries explicit material/time/age/safety/adaptation/game profiles where
  applicable, and has no session/outcome links.
- `tests/test_complementary_corpus.py` adds 7 tests covering family/unit
  counts, resolution, no alignment fields, rights-safe storage, deterministic
  builder output, and deterministic writes.
- `scripts/build_complementary_corpus.py` deterministically rebuilds both
  artifacts. No source file, `data/manifest.json`, T-041, or T-013 artifact was
  modified.

## Blocked by

- None for the first-pass corpus. Source rights/content review and T-075 release
  remain separate gates.
