# T-076 — Populate the six source families and 63 candidate units

- **Milestone:** M3
- **Status:** Todo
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

- [ ] All six source families are registered with stable `XLR-*` IDs.
- [ ] Every populated unit resolves to a source family and snapshot.
- [ ] The unit count is 63 and every unit is `candidate`/`needs_review`.
- [ ] Rights/storage modes match the source: no copyrighted full PDFs committed.
- [ ] WWF and Build the Change are reviewed manually where automated access or
  forms block retrieval.
- [ ] Visual-review status is explicit; no visual meaning is inferred from text.
- [ ] No source/unit is approved; no T-041 or T-013 change.
- [ ] Coverage reports account for all six families and all 63 units.

## Blocked by

- T-071 source/snapshot contract.
- T-072 semantic-unit contract.
- T-073 ontology 1.3.
- T-074 crosswalk contract.
- Source rights/content review remains an owner/content-owner gate.
