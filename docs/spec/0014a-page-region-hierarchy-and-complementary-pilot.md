# 0014A — Page-Region Hierarchy and Complementary Session 5 Pilot

- **Status:** Owner-directed addendum to 0014, 2026-12-05.
- **Version:** 0.1
- **Date:** 2026-12-05
- **Depends on:** 0014; 0017; 0017A; T-071, T-076, T-078.
- **Related:** T-047 (original pilot, closed); T-079 (this rework); T-013,
  T-041 (unchanged).

## 1. Why this addendum exists

The original T-047 Session 5 pilot was built before the complementary-source
registry and page/image/region annotations existed. The owner asked to rework
the pilot around those newer inputs while keeping Session 5 as curriculum
authority and leaving the approved 1.0 pilot untouched.

This addendum adds:

- a page → region visual hierarchy alongside the existing slide → region
  hierarchy;
- a new content-ontology 1.3 pilot instance that adds the six complementary
  source families, their nine snapshots, and their annotated pages/regions as
  supplemental records;
- explicit `no_direct_outcome` for complementary visual units, with Session 5
  outcome links deferred to the separate crosswalk register.

## 2. Compatibility and non-goals

- `data/ontology/session-5.json` remains the approved 1.0 pilot and is not
  rewritten.
- Existing 1.0–1.2 content ontology documents remain loadable.
- T-013 ranking/filtering and T-041 mechanics are unchanged.
- No source, image, manifest entry, or approved spec is modified.
- No complementary unit receives a Session 5 outcome or session ID. A future
  approved crosswalk is required before any alignment claim.

## 3. Page → region hierarchy

The loader and schema now accept a `page` parent for a `region`, matching the
existing `slide` parent for slide-based content:

- `region` parent may be `slide` or `page`.
- A page-parented region locator must contain `page`, `shape_name`, `chunk_id`,
  and normalized `bbox`; its `page` must match the parent page.
- A slide-parented region keeps the existing `slide` locator and match rules.
- A `diagram` parent remains a `region`; its `slide` or `page` locator must
  match the parent region.

All visual bounds remain normalized `{x, y, width, height}` values in `[0, 1]`.
Page locators are source coordinates; they are not UI overlay styling.

## 4. Pilot instance

Artifact: `data/ontology/session-5-complementary.json`

The pilot starts from the approved Session 5 1.0 document and adds:

- **6 family sources** (`XLR-001`…`XLR-006`) with supplemental authority,
  family rights/storage metadata, and a deterministic composite hash of their
  snapshot hashes.
- **9 snapshot sources** (`XLR-###-S###`) with the register’s exact content
  hash, URL scope, rights/approval state, and metadata-only storage.
- **141 page units** with page/snapshot locators and page-image hashes.
- **103 region units** parented to their page, using the curated page-annotation
  region boxes, labels, and asset hashes.
- **1 `supplemental` coverage entry** covering all 244 complementary page and
  region units with `needs_review` status.

Each complementary region unit carries:

- `visual_role=example`;
- `visual_message` equal to the curated visible-object label;
- normalized `bounds` and a matching source `bbox`;
- `pedagogical_intent.no_direct_outcome=true` and a rationale that no Session 5
  crosswalk is approved;
- `outcome_ids=[]` and no `session_ids`.

## 5. Determinism and review state

- The builder is a pure function over the Session 5 document, the source
  register, and the typed page annotations.
- Output is sorted and written with sorted keys; retrieval timestamps and
  volatile headers are not included.
- Rebuilding unchanged inputs is byte-identical
  (`9c0e154387cab47f303a9141cc6f202994f3781bb88e3b26d8f936c026c6e94c`).
- Every complementary unit remains `candidate`/`needs_review`.
- No source or unit approval, redistribution, child-facing release, or
  curriculum alignment is granted.

## 6. First result

- 20 sources: 5 Session 5 sources + 6 family sources + 9 snapshot sources.
- 280 units: 36 original Session 5 units + 141 page units + 103 region units.
- 244 supplemental unit IDs in the `supplemental` coverage entry.
- Session 5 sources, outcomes, and original units are preserved byte-for-byte
  inside the new pilot.
