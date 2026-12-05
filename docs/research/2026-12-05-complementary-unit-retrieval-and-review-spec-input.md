# 2026-12-05 — Complementary unit retrieval and review evidence (spec input)

- **Status:** Owner decisions settled through grilling. No spec and no implementation yet.
- **Purpose:** Give a spec author everything needed to write the next spec/ticket for indexing approved complementary semantic units and recording review evidence.
- **Baseline:** merged `main` at `4044aef` plus the T-013 FTS migration fix `b6e9e5d`.
- **Related specs:** 0017 (complementary sources), 0017A (page/text/image/visual annotations), 0016 (ELR supplemental pattern).
- **Related tickets:** T-070 / #76 (parent), T-071 / #79, T-072 / #78, T-076 / #82, T-013 / #13.

## 1. Problem

Complementary semantic units exist in the governed registry, and T-013 can gate them through `RegisterEligibility`, but they are not indexed as retrieval chunks. A query such as “animal adaptations” returns only canonical Session 3 content; the WWF candidate `XLR-002-U008` is not searchable.

The owner has now reviewed the complementary registry and approved content/retrieval use. The work must:

1. Record that review explicitly and reproducibly.
2. Make approved complementary units retrievable from the existing `bioglow_v1` index.
3. Keep rights pending and keep every release/child-facing path blocked.
4. Leave visual/page annotations untouched.

## 2. Verified facts

| Fact | Value |
|---|---|
| Source families | 6 (`XLR-001`–`XLR-006`) |
| Snapshots | 9 |
| Semantic units | 63 |
| Unit status today | 63 `candidate` / `needs_review`; 63 `reviewer=null` |
| Family/snapshot status today | all `candidate` / `needs_review` |
| Rights today | all families/snapshots `rights_state=pending`; all `redistribution=not_allowed`; all `adaptation=permission_required` |
| Snapshot storage | all 9 `metadata_only` |
| Unit audience | 33 learner, 19 mixed, 11 coach; all inferred review pending |
| Unit safety | 49 of 63 have no safety note |
| Unit ages | 13 source strings, including `adult facilitator`, `PreK-5`, `grades 3-8` |
| Page annotations | 141 layers, 161 assets, 48 descriptions, 103 regions — all `needs_review` |
| Coverage | 6 families, 9 snapshots, 63 units all `needs_review`; 0 crosswalks |
| Canonical index | 262 chunks |
| Complementary chunks | none |

Coverage detail: after approval, expect 6/6 families covered, 7/9 snapshots covered, 2 snapshots `not_applicable` because they have no units (`XLR-005-S001`, `XLR-006-S001`), 63/63 units covered, 0 crosswalks.

## 3. Settled owner decisions

| # | Decision |
|---|---|
| Q1 | No blanket status flip across every artifact. Approval is recorded per item with evidence. |
| Q2 | Review order: families/snapshots, then units, then retrieval indexing. Page/visual artifacts remain pending. |
| Q3 | `review_state=reviewed` means evidence was checked. `approval_state=approved` is separate authorization. |
| Q4 | Index only unit-level metadata/evidence. No full page text or source bytes. |
| Q5 | First index layer is one supplemental chunk per semantic unit. |
| Q6 | Reviewer is Coach Tayo; approval needs reviewer/date/scope/evidence, not a bulk flag. |
| Q7 | The registry has been reviewed; approved units should become retrievable. |
| Q8 | New ticket under T-070. Do not reopen T-013. |
| Q9 | Approval scope: 63 units + 6 families + 9 snapshots. Page layers, assets, descriptions, and regions stay `needs_review`. |
| Q10 | Content/retrieval approval only. Family/snapshot `rights_state` stays `pending`, `redistribution=not_allowed`. |
| Q11 | Coach Tayo holds both content and rights roles and is a certified coach. |
| Q12 | Per-item evidence; reviewer and date must be stored. |
| Q13 | Content approval does not mean safety approval. Safety profiles remain explicit. |
| Q14 | This approval authorizes retrieval indexing only. No course/family/child-facing release. |
| Q15 | Approved units join the existing `bioglow_v1` Chroma/FTS index, not a separate collection. |
| Q16 | Chunk text is unit metadata, not full page text. |
| Q17 | Coverage mirrors approved units. Crosswalks stay empty/`not_applicable`. |
| Q18 | Tests must prove both retrieval inclusion and release blocking. |
| Q19 | Rights authority is held by Coach Tayo, but rights stay `pending` because the licence does not permit redistribution. |
| Q20 | Families/snapshots become `approval_state=approved` and `review_state=reviewed` for content/retrieval while rights stay pending. |
| Q21 | Store family/snapshot evidence in one top-level `review_evidence` block; do not add fields to the 1.1 family/snapshot records. |
| Q22 | Approval statuses live in a separate overlay applied by builders; do not hand-edit generated artifacts. |
| Q23 | One unit chunk: `chunk_id="<unit_id>#c01"`, `doc_id=unit_id`. |
| Q24 | Chunk text: title + what + how + materials + age + time + source locator. |
| Q25 | Only approved units enter the index; no candidates, no page text. |
| Q26 | Page layers, assets, visual descriptions, and regions remain `needs_review`. |
| Q27 | Use the exact evidence statement in §4.1. |
| Q28 | Approve the unit and its `evidence.review_state`; leave `inference_review_state` and `controlled_intent_review_state` pending. |
| Q29 | Units stay sessionless. A Session 3 supplement requires a separate supplemental query. Do not invent session linkage. |
| Q30 | `coach` units → `visibility="coach"`; `learner`/`mixed` → `visibility="kid"`. |
| Q31 | `age_band="all"` only for source ranges covering 5–12 (`5-12`, `6-12`, `7-12`); all other units keep the raw source age string and add `source_age`. |
| Q32 | External chunks use `source_path=""`, `source_url=<snapshot URL>`, plus `snapshot_id` and source locator. No fake local path. |
| Q33 | Review overlay lists all IDs explicitly; no wildcard. Future units are not auto-approved. |
| Q34 | Retrieval-only rights allowance: pending rights are accepted only for explicitly approved units; release stays blocked by `rights_not_cleared`. |

## 4. Proposed contract

### 4.1 Review evidence artifact

New file: `data/ontology/complementary-review-evidence.json`

Required fields:

```json
{
  "schema_version": "1.0",
  "review_id": "complementary-review-evidence",
  "source_register_id": "complementary-learning-resources",
  "reviewer": "Coach Tayo",
  "reviewer_roles": ["content", "rights"],
  "date": "2026-12-05",
  "statement": "Coach Tayo (certified coach; content and rights authority) reviewed all 63 complementary semantic units, 6 source families, and 9 snapshots on 2026-12-05 for content and retrieval use. Rights remain pending and redistribution is not allowed. No child-facing release is authorized.",
  "retrieval_use_allowed": true,
  "release_use_allowed": false,
  "rights_policy": {
    "rights_state": "pending",
    "redistribution": "not_allowed"
  },
  "families": [
    {"source_id": "XLR-001", "approval_state": "approved", "review_state": "reviewed"}
  ],
  "snapshots": [
    {"snapshot_id": "XLR-001-S001", "approval_state": "approved", "review_state": "reviewed"}
  ],
  "units": [
    {"unit_id": "XLR-001-U001", "approval_state": "approved", "review_state": "reviewed", "reviewer": "Coach Tayo"}
  ]
}
```

Rules:

- Exactly 6 family decisions, 9 snapshot decisions, 63 unit decisions.
- IDs must match the register/unit artifact exactly; no duplicates, no omissions, no extras.
- `retrieval_use_allowed` must be `true`; `release_use_allowed` must be `false`.
- `rights_state` must remain `pending`; `redistribution` must remain `not_allowed`.
- Unit reviewer must equal the top-level reviewer.
- A future unit must not inherit approval.

### 4.2 Applying the overlay

A deterministic builder should:

1. Load the source register and semantic units through their public loaders.
2. Load and validate the review overlay.
3. Set families/snapshots to `approval_state=approved`, `review_state=reviewed`.
4. Set units to `approval_state=approved`, `review_state=reviewed`, `reviewer="Coach Tayo"`.
5. Set each unit’s `evidence.review_state="reviewed"`.
6. Leave `inference_review_state`, `controlled_intent_review_state`, `visual_review_status`, rights fields, and redistribution unchanged.
7. Rewrite the register and units deterministically.
8. Rebuild `complementary-coverage.json`; do not hand-edit it.
9. Leave `complementary-page-annotations.json` byte-identical.

Expected coverage after rebuild: families 6 covered; snapshots 7 covered + 2 not applicable; units 63 covered; crosswalks 0 not applicable.

### 4.3 Supplemental chunk contract

One chunk per approved unit.

| Field | Value |
|---|---|
| `chunk_id` | `<unit_id>#c01` |
| `doc_id` | `<unit_id>` |
| `source_path` | `""` |
| `source_url` | snapshot URL |
| `doc_type` | `web` |
| `title` | unit title |
| `session` | `null` |
| `page`, `slide`, `step`, `row`, `sheet`, `bbox`, `crop_path` | `null` |
| `text` | title + what + how + materials + age + time + `Source: <locator>` |
| `age_band` | `all` only for `5-12`, `6-12`, `7-12`; otherwise raw source age |
| `source_age` | raw source age |
| `visibility` | `coach` for coach audience; `kid` otherwise |
| `rights_status` | `pending` |
| `approved` | `true` |
| `retrieved_at` | `null` |
| `sha256` | unit `sha256` |
| `embedding_model` | `bge-small-en-v1.5` |
| `chunker_version` | `1` |
| `source_id` | unit source ID |
| `snapshot_id` | unit snapshot ID |
| `unit_id` | unit ID |
| `source_kind` | `supplemental` |
| `authority_role` | `supplemental` |
| `approval_state` | `approved` |
| `review_state` | `reviewed` |
| `source_use` | unit list |
| `delivery_lane` | unit list |

Index integration:

- Generate a JSONL file under `data/chunks/` (git-ignored) via a committed builder script.
- `scripts/index.py` already loads every `data/chunks/*.jsonl`; no new collection.
- Add `source_age` to the retrieval metadata fields.
- Rebuild/verify the index after generation.

### 4.4 Retrieval eligibility

Current `RegisterEligibility` requires `family.rights_state == "approved"`. The spec must add a retrieval-only allowance:

- The policy accepts `retrieval_allowed_unit_ids` (or equivalent) from the review overlay.
- A supplemental unit with rights `pending` is eligible only if its ID is explicitly listed and all other gates pass: approved/reviewed family, snapshot, unit; source use; delivery lane.
- Units not listed remain denied.
- Results remain labelled `supplemental`.
- Default `retrieve()` remains approved/kid.
- Release paths remain unchanged and must still return `rights_not_cleared` for pending rights.

### 4.5 Session linkage

Supplemental units remain sessionless. They do not appear when `session=3` is applied. A supplemental query for Session 3 must run without the session filter and use semantic terms such as “animal adaptations” or “camouflage”. Do not add session hints or crosswalks in this work.

## 5. Requirements

### Review evidence

- **REV-01:** Commit an explicit overlay with exact IDs for 6 families, 9 snapshots, and 63 units.
- **REV-02:** Loader rejects missing/extra/duplicate IDs, wrong reviewer, wrong states, rights changes, or release authorization.
- **REV-03:** Applying the overlay changes only the approved status fields, unit reviewer, and approved unit evidence state.
- **REV-04:** Page annotations and visual artifacts remain unchanged.
- **REV-05:** Rebuilding the register/units/coverage is deterministic.

### Indexing

- **IDX-01:** A committed builder emits exactly 63 supplemental chunks.
- **IDX-02:** Chunk identity, text, visibility, age, and locator mappings match §4.3.
- **IDX-03:** Candidate or unapproved units are never emitted.
- **IDX-04:** The builder writes deterministic sorted JSONL.
- **IDX-05:** Supplemental chunks join `bioglow_v1` and carry `authority_role=supplemental`.
- **IDX-06:** No page text, source bytes, or manifest changes.

### Retrieval

- **RET-01:** Approved supplemental units are retrievable with the explicit allowance.
- **RET-02:** Rights-pending units not in the overlay are denied.
- **RET-03:** Supplemental results keep the `supplemental` label.
- **RET-04:** Coach-only units never get `visibility=kid`.
- **RET-05:** Release still blocks approved-but-rights-pending units with `rights_not_cleared`.
- **RET-06:** T-041 and child-game behavior remain unchanged.

### Tests

- **TEST-01:** Overlay validation and rejection cases.
- **TEST-02:** Apply overlay → statuses, reviewer, evidence, rights unchanged, visual artifact unchanged.
- **TEST-03:** Coverage rebuild counts.
- **TEST-04:** 63 chunks, mappings, deterministic output.
- **TEST-05:** End-to-end retrieval of `XLR-002-U008` for “animal adaptations”.
- **TEST-06:** Denial without allowance; release blocked; coach visibility excluded from kid retrieval.
- **TEST-07:** Full suite, Ruff, strict mypy.

## 6. Acceptance criteria

- [ ] Review overlay exists with explicit 6/9/63 IDs and the exact statement.
- [ ] Families/snapshots/units are approved/reviewed; rights remain pending.
- [ ] 63 units have `reviewer="Coach Tayo"` and reviewed evidence; inference/intent review states remain pending.
- [ ] Page/visual artifacts remain `needs_review`.
- [ ] Coverage reports 6/6 families, 7/9 snapshots (+2 N/A), 63/63 units.
- [ ] 63 supplemental chunks are generated with correct identity, text, visibility, age, and locators.
- [ ] Retrieval returns `XLR-002-U008` for an animal-adaptations query with the allowance.
- [ ] Without the allowance, the same unit is denied.
- [ ] Release still returns `rights_not_cleared`.
- [ ] No source bytes, page text, manifest, T-041, or T-013 ranking changes.
- [ ] Full suite, Ruff, and strict mypy pass.

## 7. Non-goals

- Rights clearance or redistribution approval.
- Child-facing, course, family, or game release.
- Crosswalk creation or session linkage.
- Visual review of pages/assets/descriptions/regions.
- Full-text indexing.
- Reopening T-013 or changing RRF/diversity.
- Changing T-041 mechanics.

## 8. Risks and follow-ups

- **Rights:** retrieval remains internal-only while rights are pending. Downstream child-facing answer generation must explicitly block pending-rights results until rights are approved.
- **Safety:** 49 units have no safety note. Approval does not assert safety. Release gates must continue to require safety review.
- **Age:** raw age strings are conservative; many units will not match `5-7`/`8-12` filters. That is intentional.
- **Visibility:** coach units are indexed with `visibility=coach`; child retrieval filters must not include them.
- **Session fit:** units are sessionless; the Session 3 supplement is a separate semantic query, not a session-filtered result.
- **Future units:** new units require a new review evidence entry; they are never auto-approved.
- **Coverage summary:** rebuild coverage rather than hand-editing; expected counts are stated above.

## 9. Suggested implementation order (TDD)

1. Write failing overlay-loader tests: exact coverage, reviewer, rights, release flag.
2. Add overlay loader and apply function.
3. Write failing apply tests: statuses, reviewer, evidence, rights unchanged, visual artifact unchanged.
4. Add apply script; regenerate register/units/coverage; assert deterministic.
5. Write failing chunk-builder tests: 63 chunks, identity, text, visibility, age, determinism.
6. Add chunk builder; generate JSONL.
7. Write failing retrieval tests: allowance inclusion, non-allowance denial, coach visibility, release block.
8. Add retrieval-only allowance to `RegisterEligibility`.
9. Rebuild the index and run the spot check.
10. Full suite, Ruff, mypy; close the ticket.

## 10. Suggested ticket

- **Title:** T-081 — Index approved supplemental units with review evidence
- **Parent:** T-070 / #76
- **Depends on:** T-071 / #79, T-072 / #78, T-076 / #82, T-013 / #13
- **Spec:** proposed 0017B (or next approved spec number)
- **Deliverables:**
  - `data/ontology/complementary-review-evidence.json`
  - `src/bioglow/complementary_review.py`
  - `src/bioglow/complementary_chunks.py`
  - `scripts/apply_complementary_review.py`
  - `scripts/build_complementary_chunks.py`
  - tests for review evidence, chunks, retrieval allowance, release blocking
- **Do not touch:** source bytes, manifest, page annotations, T-041, T-013 ranking, visual review states.

## 11. Exact owner statement to store

> Coach Tayo (certified coach; content and rights authority) reviewed all 63 complementary semantic units, 6 source families, and 9 snapshots on 2026-12-05 for content and retrieval use. Rights remain pending and redistribution is not allowed. No child-facing release is authorized.
