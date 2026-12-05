# 0017B — Approved Supplemental-Unit Retrieval and Review Evidence

- **Status:** Owner-directed addendum to 0017; approved for ticketing 2026-12-05.
- **Version:** 0.1
- **Date:** 2026-12-05
- **Depends on:** 0017; 0017A; T-071 source-family register; T-072 semantic-unit register 1.1; T-076 populated units; T-013 retrieval seams.
- **Related:** T-070 / #76 (parent); T-081 (proposed implementation ticket); T-041 and Guide authority unchanged.
- **Scope:** the 6 source families, 9 snapshots, and 63 semantic units in the complementary registry.
- **Input evidence:** `docs/research/2026-12-05-complementary-unit-retrieval-and-review-spec-input.md`.

## 1. Why this addendum exists

Spec 0017 created the complementary-source registry, semantic units, page annotations, coverage, and release seam. Spec 0017A added page/text/image/visual annotations. Neither makes the 63 complementary semantic units retrievable as chunks.

The owner has reviewed the complementary registry and approved content/retrieval use. This addendum records that review explicitly, indexes only the approved units, and keeps rights, release, visual review, safety, and child-facing use gated.

The work is retrieval-only. It does not approve redistribution, course release, family release, or child-facing use.

## 2. Owner decisions

| Decision | Value |
|---|---|
| Review scope | 63 semantic units, 6 source families, 9 snapshots. |
| Visual scope | 141 page layers, 161 assets, 48 descriptions, and 103 regions stay `needs_review`. |
| Reviewer | Coach Tayo, certified coach, content and rights authority. |
| Review date | 2026-12-05. |
| Review evidence | Per-item decisions, not a wildcard or bulk status flip. |
| Unit approval | `approval_state=approved`, `review_state=reviewed`, `reviewer="Coach Tayo"`. |
| Family/snapshot approval | `approval_state=approved`, `review_state=reviewed` for content/retrieval. |
| Rights | `rights_state` stays `pending`; `redistribution` stays `not_allowed`. |
| Retrieval | Approved units become searchable in the existing `bioglow_v1` index. |
| Release | No course, family, game, or child-facing release is authorized. |
| Chunk granularity | One chunk per unit: `<unit_id>#c01`. |
| Chunk text | Unit metadata only; no full page text or source bytes. |
| Session linkage | None. Units remain sessionless; no crosswalk or session hint is invented. |
| Future units | Never auto-approved; they require a new review-evidence entry. |

The exact statement to store:

> Coach Tayo (certified coach; content and rights authority) reviewed all 63 complementary semantic units, 6 source families, and 9 snapshots on 2026-12-05 for content and retrieval use. Rights remain pending and redistribution is not allowed. No child-facing release is authorized.

## 3. Current state

| Record | Today | Required after this spec |
|---|---|---|
| Source families | 6 candidate / needs_review; rights pending | 6 approved / reviewed; rights remain pending |
| Snapshots | 9 candidate / needs_review; rights pending | 9 approved / reviewed; rights remain pending |
| Semantic units | 63 candidate / needs_review; reviewer null | 63 approved / reviewed; reviewer Coach Tayo |
| Unit evidence | `needs_review` | `reviewed` |
| Unit inference / controlled-intent review | pending | **unchanged** |
| Page/visual artifacts | all `needs_review` | **unchanged** |
| Coverage | 6/9/63 needs_review; 0 crosswalks | 6 families covered; 7 snapshots covered + 2 N/A; 63 units covered; crosswalks 0 N/A |
| Retrieval chunks | 262 canonical; 0 complementary | 262 canonical + 63 supplemental |

The two `not_applicable` snapshots are `XLR-005-S001` and `XLR-006-S001`; they have no semantic units.

## 4. Review evidence artifact

New committed artifact: `data/ontology/complementary-review-evidence.json`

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
    {
      "source_id": "XLR-001",
      "approval_state": "approved",
      "review_state": "reviewed"
    }
  ],
  "snapshots": [
    {
      "snapshot_id": "XLR-001-S001",
      "approval_state": "approved",
      "review_state": "reviewed"
    }
  ],
  "units": [
    {
      "unit_id": "XLR-001-U001",
      "approval_state": "approved",
      "review_state": "reviewed",
      "reviewer": "Coach Tayo"
    }
  ]
}
```

The committed file must contain exactly 6 family, 9 snapshot, and 63 unit decisions.

### 4.1 Validation rules

The loader rejects:

- wrong or missing `schema_version`, `review_id`, or `source_register_id`;
- missing reviewer, date, or statement;
- duplicate, missing, or extra IDs;
- any decision not `approved` / `reviewed`;
- a unit reviewer that differs from the top-level reviewer;
- `retrieval_use_allowed != true`;
- `release_use_allowed != false`;
- any rights value other than `pending` / `not_allowed`.

### 4.2 Application rules

Applying the overlay:

1. Sets family/snapshot `approval_state=approved`, `review_state=reviewed`.
2. Sets unit `approval_state=approved`, `review_state=reviewed`, `reviewer="Coach Tayo"`.
3. Sets each unit `evidence.review_state="reviewed"`.
4. Leaves `inference_review_state`, `controlled_intent_review_state`, `visual_review_status`, `rights_state`, `redistribution`, `adaptation`, and storage unchanged.
5. Rebuilds `complementary-coverage.json`; never hand-edits coverage.
6. Leaves `complementary-page-annotations.json` byte-identical.
7. Is deterministic and survives a full artifact rebuild.

## 5. Supplemental chunk contract

One chunk per approved unit. Source: `data/ontology/complementary-semantic-units.json`; snapshot URL from `complementary-learning-source-register.json`.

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
| `source_age` | raw source age string |
| `visibility` | `coach` for coach audience; `kid` for learner/mixed |
| `rights_status` | `pending` |
| `approved` | `true` |
| `retrieved_at` | `null` |
| `sha256` | unit source hash |
| `embedding_model` | `bge-small-en-v1.5` |
| `chunker_version` | `1` |
| `source_id` | unit source ID |
| `snapshot_id` | unit snapshot ID |
| `unit_id` | unit ID |
| `source_kind` | `supplemental` |
| `authority_role` | `supplemental` |
| `approval_state` | `approved` |
| `review_state` | `reviewed` |
| `source_use` | unit source-use list |
| `delivery_lane` | unit delivery-lane list |

Text composition:

- Join non-empty parts in the order above with `\n`.
- Deduplicate identical consecutive parts.
- Do not include page text, OCR text, visual descriptions, or source bytes.
- Sort chunks by `chunk_id`; write sorted JSON keys.

Index integration:

- Emit JSONL under `data/chunks/` (git-ignored) from a committed builder.
- `scripts/index.py` loads every `data/chunks/*.jsonl`; no separate collection.
- Add `source_age` to retrieval metadata.
- Only approved units are emitted; candidates are skipped or rejected.

## 6. Retrieval policy

`RegisterEligibility` currently requires `family.rights_state == "approved"`. This addendum adds a retrieval-only allowance:

- The policy accepts explicit `retrieval_allowed_unit_ids` from the review evidence.
- A supplemental unit with `rights_state=pending` is eligible only when its unit ID is explicitly listed **and** family, snapshot, unit, source use, and delivery lane gates pass.
- Units not listed remain denied.
- Canonical chunks are unaffected.
- Results keep `supplemental=True` and `label="supplemental"`.
- Default `retrieve()` filters remain `approved=True`, `visibility="kid"`.
- Coach-visibility chunks never enter kid retrieval.

### 6.1 Release boundary

The release seam is unchanged. Approved-but-rights-pending units must still be excluded with `rights_not_cleared`. No course/family/child release is enabled by this addendum.

### 6.2 Session boundary

Units have no `session` field and no session hint. A Session 3 supplemental query must run without a session filter and use semantic terms such as “animal adaptations” or “camouflage”. No crosswalk is created.

## 7. Requirements

| ID | Requirement | Acceptance test |
|---|---|---|
| CMP-19 | The review-evidence artifact records explicit decisions for exactly 6 families, 9 snapshots, and 63 units, with reviewer, date, statement, rights policy, and retrieval/release flags. | Loader rejects missing/extra/duplicate IDs, wrong reviewer, wrong states, changed rights, or release authorization. |
| CMP-20 | Applying the overlay changes only family/snapshot/unit approval and review states, unit reviewer, and approved unit evidence state. | Diff shows rights, redistribution, adaptation, storage, inference, controlled intent, and visual states unchanged. |
| CMP-21 | Coverage is rebuilt from approved records and reports 6/6 families, 7/9 snapshots covered with 2 N/A, 63/63 units, and 0 crosswalks. | Coverage test asserts status counts and not-applicable snapshot IDs. |
| CMP-22 | A committed builder emits exactly 63 supplemental chunks with the contract in §5. | Builder test asserts count, identity, locator, metadata, and text. |
| CMP-23 | Visibility and age mapping follow §5: coach-only stays coach; raw source age stays raw except full 5–12 ranges. | Tests cover coach, learner, mixed, `5-12`, `3-5`, `PreK-5`, and `adult facilitator`. |
| CMP-24 | Retrieval accepts pending rights only for explicitly approved supplemental unit IDs. | End-to-end test retrieves `XLR-002-U008` with the allowance and denies it without. |
| CMP-25 | Release remains blocked for approved-but-rights-pending units. | Release-seam test returns `rights_not_cleared`; child-game and T-041 behavior unchanged. |
| CMP-26 | Supplemental units remain sessionless; no crosswalk or session hint is created. | Unit/chunk metadata has `session=null`; coverage crosswalks remain `not_applicable`. |
| CMP-27 | Rebuilds are deterministic and do not mutate source files, page annotations, or `data/manifest.json`. | Repeated apply/build produces identical bytes; manifest and annotations unchanged. |
| CMP-28 | Future units are never auto-approved. | Adding an unreviewed unit without an evidence entry fails validation or remains candidate. |
| CMP-29 | No full page text or source bytes enter the index. | Chunk text test asserts only metadata fields; no page/OCR/visual text. |
| CMP-30 | T-013 RRF ranking, diversity, and T-041 mechanics are unchanged. | Existing retrieval and T-041 tests pass unchanged. |
| CMP-31 | Coach-visibility units are excluded from child retrieval. | `retrieve()` kid test does not return coach-only units. |
| CMP-32 | The exact owner statement and reviewer are stored once in review evidence and referenced by per-unit reviewer fields. | Test asserts statement, reviewer, date, and roles. |

## 8. Failure modes

| Failure | Required behavior |
|---|---|
| Review overlay missing or malformed | Build fails; no status changes. |
| Overlay ID set does not match artifacts | Build fails with missing/extra IDs. |
| Rights set to approved or redistribution changed | Validation fails. |
| Release flag true | Validation fails. |
| Candidate unit lacks evidence | Not indexed; remains candidate. |
| Supplemental chunk has a local `source_path` | Validation fails. |
| Page text or source bytes present in chunk | Test/build fails. |
| Rights-pending unit not in allowance | Retrieval denies. |
| Release attempted | `rights_not_cleared`; no release. |
| FTS schema older than new fields | Open/build migrates without losing rows. |
| Future unit added without review | Not auto-approved. |

## 9. Determinism and storage

- Canonical output uses sorted IDs and keys; no timestamps or HTTP headers.
- Loading performs no network call.
- Source bytes, prepared PDFs, and page images remain in the git-ignored private cache.
- `data/chunks/` output is git-ignored; the builder script is committed.
- The review-evidence artifact, register, units, and coverage are committed.

## 10. Non-goals

- Rights clearance or redistribution approval.
- Visual review of page layers, assets, descriptions, or regions.
- Crosswalks, session linkage, or Guide alignment.
- Course, family, game, or child-facing release.
- Full-text or page-text indexing.
- Reopening T-013 or changing RRF/diversity.
- Changing T-041 mechanics or Guide authority.

## 11. Open items

| Item | Needed by | Owner |
|---|---|---|
| Formal rights clearance / redistribution decision | Before any release or public use | Owner/Coach Tayo |
| Visual review of page layers, assets, descriptions, regions | Before visual claims or child-facing visuals | Owner/Coach |
| Crosswalk approval for session/outcome alignment | Before course/family alignment claims | Owner/Coach |
| Safety review for units without safety notes (49/63) | Before any release | Coach/content owner |
| Final issue number for T-081 | Ticketing | Owner |

No product decision remains for retrieval indexing; the open items block release, not indexing.

## 12. Ticket plan

Ticket: **T-081 — Index approved supplemental units with review evidence** ([#90](https://github.com/tayo-boboa/boboalego/issues/90))

- **Parent:** T-070 / #76
- **Depends on:** T-071 / #79, T-072 / #78, T-076 / #82, T-013 / #13
- **Deliverables:**
  - `data/ontology/complementary-review-evidence.json`
  - `src/bioglow/complementary_review.py`
  - `src/bioglow/complementary_chunks.py`
  - `scripts/apply_complementary_review.py`
  - `scripts/build_complementary_chunks.py`
  - retrieval-allowance update in `src/bioglow/retrieval.py`
  - tests for review evidence, chunks, retrieval allowance, release blocking, and determinism
- **Order:** overlay validation → apply statuses → coverage rebuild → chunk builder → retrieval allowance → index rebuild → spot check → closeout.

## 13. Traceability

- **0017 CMP-17** required named review before approval; CMP-19/CMP-32 record it.
- **0017 CMP-14** requires deterministic rebuilds; CMP-27 preserves it.
- **0017 CMP-10–CMP-13** govern release gating; CMP-25 keeps it closed.
- **0017A** governs unpublished page/visual layers; CMP-20/CMP-26 keep them unchanged.
- **0013 RET-01–RET-03** and T-013 govern retrieval; CMP-24/CMP-30 extend eligibility without changing ranking.
- **0011/T-041** remain unchanged.
