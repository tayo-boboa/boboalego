# 0017 — First-Batch Complementary-Source Integration and Ontology 1.3

- **Status:** Approved for ticketing on 2026-12-05; parent [#76](https://github.com/tayo-boboa/boboalego/issues/76); rollout #77–#83.
- **Version:** 0.2
- **Date:** 2026-12-05
- **Depends on:** 0013, 0014, 0015, 0016; T-063/#70, T-064/#69, T-067/#72, T-068/#74, T-069/#75.
- **Related:** T-041/#41, T-013/#13, T-015/#15, T-062/#68 (closed).
- **Umbrella requirements:** FR-09, FR-10, FR-14, FR-20.
- **Research basis:** `docs/research/2026-12-05-first-batch-complementary-source-spec-input.md`; `docs/research/2026-12-05-first-batch-source-review.md`; `docs/research/2026-12-05-complementary-learning-resource-landscape.md`.
- **Baseline:** `content-ontology-spec` at `4eda394` (which includes `f6b4559`, T-067, and T-062 closeout). Re-check HEAD before implementation; the branch is active.

## 1. Problem

The BIOGLOW corpus now has a governed pattern for first-party curriculum, build
steps, part vocabulary, and the 57 local Extended-Learning-Resources files. It
does not yet have a governed way to represent the six complementary sources
selected for first review:

1. Rainforest Alliance Environmental Curriculum
2. WWF Wild Classroom Biodiversity Toolkit
3. PBS Kids Design Squad
4. Exploratorium Tinkering Studio and Science Snacks
5. LEGO Build the Change
6. Institute of Play — Games and Learning Design Pack

These sources are mostly **websites with multiple page or PDF snapshots**, not
single local files. Their meaningful units are mostly lessons, activities,
games, challenges, and practices, which the current content ontology does not
accept as unit types. Their materials, time, safety, accessibility, and game
structure are recorded as free text, if at all. The current semantic-unit
loader also requires every unit to remain `needs_review`, so it cannot represent
a reviewed or approved complementary unit.

Without a contract, four failures are likely:

- copyrighted pages are committed or reproduced as if free access were an open
  licence;
- a whole website is treated as one source, losing the exact page/PDF that
  supported a unit;
- a source unit is forced into a session/outcome alignment that the evidence
  does not support;
- household, printed, water, food, electrical, or device-based activities leak
  into T-041's inventory-only child game flow.

## 2. Goal and boundaries

### 2.1 Goal

Extend the existing register and ontology pattern additively so that the six
sources can be:

- registered as source families with immutable snapshots;
- annotated as meaningful units with structured material, time, age, safety,
  accessibility, and game metadata;
- reviewed and approved without conflating evidence maturity with authorization;
- released to course-authoring and family-engagement consumers when approved;
- excluded from child game suggestions by default;
- crosswalked to Guide sessions/outcomes only through a separate,
  evidence-bearing register.

### 2.2 In scope

- Source-family/snapshot register 1.1 and loader extensions.
- Semantic-unit register 1.1 with structured profiles.
- Content ontology 1.3 additive fields and values.
- Separate crosswalk register.
- Release seam for `course_authoring`, `family_engagement`, and
  `child_game_suggestion`.
- Rights-safe storage and determinism rules.
- Coverage, requirements, tests, and ticket decomposition.

### 2.3 Out of scope

- Changing T-041 mechanics, materials, age, time, safety, scoring, or
  co-creation rules.
- Changing T-013 ranking, filtering, or retrieval behavior.
- UI, deck, poster, or runtime implementation.
- Ingesting or approving the six sources.
- Rewriting `0013`, `0014`, `0015`, `0016`, or existing approved records.
- OCR, visual-layer extraction, or visual review of the six sources.
- Creating implementation tickets before owner approval.

## 3. User stories

1. As a source reviewer, I want each of the six sources represented as a source
   family with a canonical URL, publisher, rights basis, and snapshot list, so
   that I can review the collection without treating a whole website as one
   file.
2. As a source reviewer, I want every snapshot to retain URL, retrieval time,
   HTTP status, media type, hash, storage mode, and review state, so that a
   citation can be checked against the exact reviewed content.
3. As a curriculum reviewer, I want meaningful units with exact page/PDF
   locators and source-stated evidence, so that I can review a lesson or
   activity without approving the whole site.
4. As a coach, I want material, time, age, safety, and accessibility profiles,
   so that I can judge whether a course or family activity fits my team.
5. As a game designer, I want a small game profile that distinguishes a game
   from an activity and records the no-score/source-scored boundary.
6. As a family coordinator, I want a `family_engagement` consumer that accepts
   only approved caregiver units with optional framing.
7. As a child-game consumer, I want complementary-source units excluded by
   default with an explicit reason, so that household or printed materials do
   not enter T-041.
8. As a maintainer, I want every new unit to remain `candidate`/`needs_review`
   until reviewed, so that extraction or annotation never becomes approval.
9. As a maintainer, I want `approval_state` separate from `review_state`, so
   that “reviewed” does not silently mean “approved.”
10. As a rights owner, I want redistribution and adaptation permissions plus a
    storage mode, so that free-access copyrighted sources are not committed or
    redistributed.
11. As a course designer, I want crosswalks to sessions/outcomes in a separate
    evidence-bearing register, so that source units stay source-only.
12. As an operator, I want deterministic rebuilds and explicit coverage, so
    that unchanged snapshots produce identical output and partial coverage is
    never reported as complete.

## 4. Implementation decisions

### 4.1 Baseline and compatibility

- `0013`, `0014`, `0015`, and `0016` remain authoritative for their domains.
  This spec extends them additively; it does not replace or rewrite them.
- Existing 1.0 source and semantic-unit registers remain loadable unchanged.
- Existing content ontology 1.0, 1.1, and 1.2 documents remain loadable
  unchanged.
- Existing 57-source records, hashes, approvals, and review states are not
  rewritten.
- T-041 and T-013 behavior is unchanged.

### 4.2 Source-family and snapshot register 1.1

Add a `source_families` collection and a `snapshots` collection to the source
register schema. Keep the existing `sources` collection for local files.

**Source family fields:**

| Field | Type | Rule |
|---|---|---|
| `source_id` | string | Stable `XLR-###`; unique across the register. |
| `title` | string | Publisher-facing collection title. |
| `publisher` | string | Organisation or programme. |
| `canonical_url` | string | `https` URL; no query-string identity. |
| `source_type` | enum | `web`, `api`, `local_file`. |
| `source_kind` | enum | `link` or `supplemental` for the six sources. |
| `authority_role` | enum | `supplemental`. |
| `rights_state` | enum | `approved`, `pending`, `not_permitted`, `unknown`. |
| `rights_basis` | enum | `open_license`, `free_access`, `official_program`, `api_terms`, `permission`, `unknown`. |
| `license_id` | string? | Stable terms/licence identifier. |
| `attribution` | string? | Required attribution text. |
| `redistribution` | enum | `allowed`, `allowed_with_conditions`, `not_allowed`, `unknown`. |
| `adaptation` | enum | `allowed`, `allowed_with_conditions`, `permission_required`, `unknown`. |
| `approval_state` | enum | `candidate`, `approved`, `retired`. |
| `review_state` | enum | `needs_review`, `reviewed`, `unknown`. |
| `audience` | object | `declared`, `inferred`, `confidence`, `review_state`. |
| `scope` | string[] | Reviewed age/grade/topic scope. |
| `snapshot_ids` | string[] | Ordered snapshot references. |
| `related_sources` | string[] | Known related families, not duplicates. |

**Snapshot fields:**

| Field | Type | Rule |
|---|---|---|
| `snapshot_id` | string | Stable `XLR-###-S###`; unique. |
| `source_id` | string | Resolves to a source family. |
| `url` | string | Exact reviewed URL; `https`. |
| `retrieved_at` | string | ISO-8601 UTC; stored in the snapshot manifest, not canonical unit output. |
| `http_status` | integer | Last observed status. |
| `media_type` | string | `text/html`, `application/pdf`, etc. |
| `content_hash` | string | SHA-256 of the reviewed response/PDF. |
| `storage` | enum | `metadata_only`, `private_cache`, `tracked`. |
| `rights_state` | enum | Same values as the family; snapshot may be stricter. |
| `approval_state` | enum | `candidate`, `approved`, `retired`. |
| `review_state` | enum | `needs_review`, `reviewed`, `unknown`. |
| `locator` | object | Optional page/section hints. |

**ID and instance rules:**

- New sources use `XLR-001`…`XLR-006`; do not continue `ELR-058+`.
- Keep the 57-file `extended-learning-resources` register closed.
- Add a second register instance, `complementary-learning-resources`, using the
  same schema 1.1 and loader. Do not fork the schema.
- URL validation rejects non-`http(s)` schemes, local paths, `..`, credentials,
  and non-canonical query strings.
- Local-file records keep `path`, `sha256`, `size`, and `format`; web records
  use `snapshots` and never a local `path`.
- A changed snapshot gets a new `snapshot_id`; old citations remain attached to
  the old snapshot.

### 4.3 Semantic-unit register 1.1

Keep the existing unit fields and add the following.

| Field | Type | Rule |
|---|---|---|
| `snapshot_id` | string? | Required for external sources; resolves to the family’s snapshot. |
| `approval_state` | enum | `candidate`, `approved`, `retired`. |
| `material_profile` | object | `material_class` (controlled), `items`, `substitutions`, `availability`, `cost`, `prep`. |
| `time_profile` | object | `source_stated_minutes`, `estimate_minutes`, `time_band`. |
| `age_profile` | object | `source_stated`, `reviewed`. |
| `safety_profile` | object | `hazards`, `supervision`, `mitigations`, `review_state`. |
| `adaptation_profile` | object | `tags`, `notes`. |
| `game_profile` | object? | `structure`, `mechanic`, `scoring_policy`, `players`, `end_condition`, `reflection_prompt`. |
| `source_use` | enum[] | `curriculum_subject`, `coach_practice`, `optional_learner_activity`, `family_engagement`, `game_inspiration`, `part_ontology_reference`, `visual_support`, `reference_only`. |
| `delivery_lane` | enum[] | `course`, `coach_challenge`, `family`, `game_design`, `reference`. |

**Rules:**

- Every new unit starts `review_state=needs_review` and
  `approval_state=candidate`.
- Unit IDs use `XLR-###-U###`; snapshots use `XLR-###-S###`.
- No `session_ids` or `outcome_ids` on units. Crosswalks are separate.
- No flat `scoring`, `points`, or `t041_eligible` fields. Scoring is nested in
  `game_profile.scoring_policy` so the T-067 family loader remains compatible.
- `material_class` is unit-level with an optional source-family default.
- `time_profile.source_stated_minutes` is `null` when the source does not state
  it; `estimate_minutes` is an editorial estimate.
- `safety_profile` is required for any household, food, water, electrical,
  outdoor, or tool-using unit.
- `adaptation_profile` tags are design lenses, not an accessibility guarantee.
- `game_profile.scoring_policy` uses `no_score` or
  `source_scored_reference_only`; the latter must never become a BIOGLOW score.
- Family units keep `controlled_value=null` until caregiver review; an
  `inferred_audience=caregiver` value may be recorded but is not release
  eligibility.

**Unit types to add:** `lesson`, `activity`, `game`, `challenge`, `practice`,
`story`, `template`, `reference`, `family_prompt`. Existing types remain.

### 4.4 Content ontology 1.3

Add the following additively. Existing 1.0–1.2 documents remain loadable.

**Source fields:** `source_type`, `snapshot_id` (optional), `rights_basis`,
`license_id`, `attribution`, `redistribution`, `adaptation`, `storage`.

**Unit fields:** `approval_state`, `snapshot_id`, `material_profile`,
`time_profile`, `age_profile`, `safety_profile`, `adaptation_profile`,
`game_profile`, `source_use`, `delivery_lane`.

**Unit types:** the 4.3 additions.

**Material classes:** `team_inventory`, `household_reusable`,
`household_consumable`, `natural_found`, `printed_paper`, `digital`,
`purchased_kit`, `dangerous_tool`.

**Consumers:** `course_authoring`, `family_engagement`,
`child_game_suggestion`.

**Exclusion reason codes:** add `lane_not_eligible`,
`source_use_not_allowed`, `rights_not_cleared`, `approval_missing`,
`material_not_inventory`, `safety_not_reviewed`, `scoring_not_allowed`,
`snapshot_unavailable`, `crosswalk_not_approved`. Keep existing codes.

**Compatibility:** the loader must accept 1.0, 1.1, and 1.2 without guessed
fields. A 1.3 document may use the new fields; a 1.2 document must not be
silently interpreted as if it had them.

### 4.5 Review and approval model

Separate evidence maturity from authorization.

**Source states:**

| State | Meaning |
|---|---|
| `candidate` | Reviewed or listed; no processing or release approval. |
| `approved_for_processing` | Rights/safety cleared for extraction/annotation; content/audience still pending. |
| `approved` | Source, rights, audience, and content reviewed for the stated use. |
| `retired` | Superseded; terminal. |

**Unit states:**

| State | Meaning |
|---|---|
| `candidate` | Extracted/annotated; not approved. |
| `approved` | Reviewed for its declared audience and use. |
| `retired` | Superseded; terminal. |

**Eligibility:** a unit is eligible only when the source is `approved` (or
`approved_for_processing` for an explicitly processing-only operation, never
release), the unit is `approved`, `review_state` is `source_stated` or
`reviewed`, the audience is allowed, and the source use/lane is allowed.

`reviewed` alone is not release eligibility.

### 4.6 Rights and storage

| Source family | Rights basis | Redistribution | Adaptation | Storage |
|---|---|---|---|---|
| Rainforest Alliance | Free access; terms review | `not_allowed` | `permission_required` | Metadata + short excerpts |
| WWF Wild Classroom | Free access; some sign-in | `not_allowed` | `permission_required` | Metadata + short excerpts |
| PBS Kids Design Squad | Free access; WGBH/Intel | `allowed_with_conditions` | `allowed_with_conditions` | Metadata + short excerpts |
| Exploratorium Science Snacks | CC BY-NC-SA 4.0 | `allowed_with_conditions` | `allowed_with_conditions` | Extracted text/units with attribution/share-alike |
| Exploratorium Tinkering Studio | Free educational use; per-guide terms | `allowed_with_conditions` | `permission_required` | Metadata + short excerpts |
| LEGO Build the Change | Free access; LEGO terms | `not_allowed` | `permission_required` | Metadata + short excerpts |
| Institute of Play | CC BY-NC-SA 4.0 | `allowed_with_conditions` | `allowed_with_conditions` | Extracted text/units with attribution/share-alike |

**Storage rules:**

- `docs/source/` remains immutable for approved local sources.
- External copyrighted PDFs are never committed there.
- Free-access copyrighted sources use `metadata_only` or a git-ignored private
  cache.
- Only open-licence sources may have extracted text/units stored.
- Attribution and share-alike obligations must be preserved in stored records.
- A snapshot’s `storage` value must be compatible with its rights basis.

### 4.7 Release consumers

**Course authoring:** may receive approved `coach`, `learner`, or `mixed` units
with `source_use` in `curriculum_subject`, `coach_practice`,
`optional_learner_activity`, or `game_inspiration`, and `delivery_lane` in
`course`, `coach_challenge`, or `game_design`. Supplemental units remain
labelled `supplemental` and cannot be described as Guide-aligned without a
reviewed crosswalk.

**Family engagement:** may receive approved caregiver units with
`source_use=family_engagement`, `delivery_lane=family`, and
`controlled_value=caregiver`. Units with `controlled_value=null` remain
ineligible even when `inferred_audience=caregiver`. Family participation is
optional; no learner path may require it.

**Child game suggestion:** no unit from the six sources is eligible by default.
The seam must exclude with `lane_not_eligible`, `material_not_inventory`,
`source_use_not_allowed`, `safety_not_reviewed`, or `scoring_not_allowed`.
T-041 remains inventory-only, no-score, ≤20 minutes, age-adjusted, and
child-choice preserving.

**Release algorithm:**

1. Resolve source family and snapshot.
2. Check snapshot existence and review/approval.
3. Check source approval, rights, audience, redistribution, and adaptation.
4. Check unit approval, review state, and evidence.
5. Check source use and delivery lane against the consumer.
6. For child game, check material class, scoring policy, safety, time, and
   inventory.
7. Return eligible records or explicit exclusions with stable reasons.

### 4.8 Crosswalk register

Create a separate `complementary-crosswalks.json` register. It must not live on
the semantic units.

Fields: `crosswalk_id`, `unit_id`, `session_id`, `outcome_ids`, `claim_type`,
`review_state`, `approval_state`, `evidence` (`source_id`, `snapshot_id`,
`locator`, `quote_or_paraphrase`).

Rules:

- Crosswalks are evidence-bearing and may be many-to-many.
- A unit may have zero or many crosswalks.
- `no_direct_outcome` is explicit, not a silent absence.
- A crosswalk cannot be approved unless the unit is approved and the
  Guide/slide evidence is reviewed.
- No keyword, proximity, or shared-skill inference.

### 4.9 Determinism and rebuild

- Canonical register/unit/crosswalk output is deterministic: sorted IDs, sorted
  keys, no retrieval timestamps, no volatile HTTP headers.
- Retrieval time and HTTP status live in the snapshot manifest; they do not
  affect canonical unit output.
- A changed snapshot creates a new `snapshot_id`; old units remain attached to
  the old snapshot.
- No network calls at load time.
- No source file, image, PDF, or existing record is modified.

### 4.10 Source inventory

| ID | Source family | Canonical URL | Rights basis | Units (first pass) | Lanes |
|---|---|---|---|---|---|
| XLR-001 | Rainforest Alliance Environmental Curriculum | https://www.rainforest-alliance.org/environmental-curriculum | Free access; terms review | 6 lessons | Course / coach |
| XLR-002 | WWF Wild Classroom Biodiversity Toolkit | https://www.worldwildlife.org/teaching-resources/toolkits/biodiversity | Free access; some sign-in | 17 activities/resources | Course / coach |
| XLR-003 | PBS Kids Design Squad | https://pbskids.org/designsquad/ | Free access; WGBH/Intel | 10 challenges | Coach challenge |
| XLR-004 | Exploratorium Tinkering Studio + Science Snacks | https://www.exploratorium.edu/tinkering/projects | CC BY-NC-SA (Science Snacks); free educational use (Tinkering) | 12 projects/snacks | Coach / family |
| XLR-005 | LEGO Build the Change | https://www.lego.com/sustainability/buildthechange/courses | Free access; LEGO terms | 7 packs | Course / coach / family |
| XLR-006 | Institute of Play — Games and Learning | https://clalliance.org/institute-of-play/ | CC BY-NC-SA 4.0 | 11 sections/tools | Game design |

The first pass yields **63 candidate units**. Counts are coverage indicators,
not an approved unit inventory. Re-count at implementation start.

## 5. Requirements and acceptance

| ID | Requirement / acceptance |
|---|---|
| CMP-01 | A source-family register accounts for all six sources with stable ID, title, publisher, canonical URL, source type, authority role, rights basis, licence/terms, attribution, redistribution, adaptation, approval state, audience, scope, related sources, and snapshot IDs. |
| CMP-02 | A snapshot model records URL, retrieval time, HTTP status, media type, content hash, storage mode, rights/approval state, and locator without forcing web sources into local-file fields. |
| CMP-03 | URL/path validation rejects non-`http(s)` schemes, local paths, `..`, credentials, and non-canonical query strings; local-file records retain `path`/`sha256`/`size`. |
| CMP-04 | A semantic-unit register 1.1 records source/snapshot/unit IDs, unit type, audience, intents, evidence, material/time/age/safety/accessibility/game profiles, source use, delivery lane, review state, and approval state. |
| CMP-05 | Content ontology 1.3 additively supports the new unit types, material classes, source-use/lane values, profiles, and game metadata; 1.0–1.2 remain loadable. |
| CMP-06 | Review state and approval state are distinct; a unit is not eligible merely because it is `reviewed`. |
| CMP-07 | Existing 1.0 source and semantic-unit registers and 1.0–1.2 content ontology documents remain loadable without guessed fields. |
| CMP-08 | Web snapshots respect rights: free-access copyrighted sources are metadata-only/private-cache and never committed; open-licence sources retain attribution and share-alike. |
| CMP-09 | A separate crosswalk register links units to sessions/outcomes only with evidence; no `session_ids`/`outcome_ids` appear on units. |
| CMP-10 | `course_authoring` releases approved coach/learner/mixed units with source use/lane filters and visible supplemental labelling. |
| CMP-11 | `family_engagement` releases only approved `controlled_value=caregiver` units with optional framing; unknown/null caregiver units remain ineligible. |
| CMP-12 | `child_game_suggestion` excludes all six source families by default with explicit reason codes; no household/printed/device material enters T-041. |
| CMP-13 | Exclusion reasons are stable and include lane, source use, rights, approval, material, safety, scoring, snapshot, and crosswalk. |
| CMP-14 | Rebuilds are deterministic; retrieval timestamps do not affect canonical output; source files are never mutated and no network call is made at load time. |
| CMP-15 | Coverage reports account for all six source families and all candidate units, distinguishing covered, not applicable, unavailable, and needs-review states. |
| CMP-16 | The spec does not change T-013 ranking/filtering, T-041 mechanics, source documents, or existing approved specs. |
| CMP-17 | Every source and unit remains `candidate`/`needs_review` until a named reviewer approves it; extraction or annotation is not approval. |
| CMP-18 | The spec is ticketable without further product decisions; remaining defaults are recorded explicitly. |

## 6. Testing decisions

- Test the public source-register loader with valid and invalid families,
  snapshots, URLs, hashes, storage modes, rights states, and approvals.
- Test that existing 1.0 registers and 1.0–1.2 content ontology documents load
  unchanged.
- Test that a web source cannot use a local `path` and a local file cannot
  require a snapshot.
- Test semantic-unit loading with valid/invalid profiles, dangling
  source/snapshot references, missing safety for household units, invalid
  material classes, invalid game structures, and missing evidence.
- Test that `approval_state` cannot be `approved` without a reviewed evidence
  state and a named reviewer.
- Test `course_authoring`, `family_engagement`, and `child_game_suggestion`
  eligibility with representative combinations of source approval, rights,
  audience, unit approval, review state, source use, lane, material, safety,
  scoring, and time.
- Test that all six source families are excluded from `child_game_suggestion`
  with explicit reasons.
- Test that family units with `controlled_value=null` are excluded even when
  `inferred_audience=caregiver`.
- Test crosswalk validation: dangling unit/session/outcome refs, unsupported
  alignment, `no_direct_outcome`, and approval gating.
- Test deterministic rebuild from unchanged snapshots; confirm timestamps are
  excluded from canonical output.
- Test that no source file, image, PDF, manifest entry, existing register, or
  approved spec is mutated.
- Test that the loader makes no network call.

## 7. Ticket decomposition

The spec was approved for ticketing on 2026-12-05. T-070 / #76 is the new
parent; T-062/#68 is closed and must not be reopened. T-069/#75 is already used.

| Ticket | Workstream | Depends on |
|---|---|---|
| [T-070 / #76](https://github.com/tayo-boboa/boboalego/issues/76) | First-batch complementary-source integration (parent) | Spec 0017 approval |
| [T-071 / #79](https://github.com/tayo-boboa/boboalego/issues/79) | Source-family/snapshot register 1.1 and loader | T-070 |
| [T-072 / #78](https://github.com/tayo-boboa/boboalego/issues/78) | Semantic-unit register 1.1 with structured profiles | T-071 |
| [T-073 / #77](https://github.com/tayo-boboa/boboalego/issues/77) | Content ontology 1.3 schema/loader additive fields | T-071, T-072 |
| [T-074 / #80](https://github.com/tayo-boboa/boboalego/issues/80) | Separate crosswalk register and validation | T-072 |
| [T-075 / #83](https://github.com/tayo-boboa/boboalego/issues/83) | Release seam: course, family, and T-041 exclusion | T-073, T-074 |
| [T-076 / #82](https://github.com/tayo-boboa/boboalego/issues/82) | Populate the six source families and 63 candidate units | T-071–T-074 |
| [T-077 / #81](https://github.com/tayo-boboa/boboalego/issues/81) | Coverage, deterministic rebuild, and full tests | T-075, T-076 |

## 8. Open items

| Item | Proposed default | Owner |
|---|---|---|
| G1 ID prefix | `XLR-*` source families, `XLR-*-S*` snapshots, `XLR-*-U*` units | Product owner |
| G2 Register instances | Two instances, one schema: keep ELR closed; add `complementary-learning-resources` | Product owner |
| G6 Game profile | Include minimal fields now | Product owner |
| G7 BIOGLOW alignment | Separate crosswalk register; units stay source-only | Product owner |
| G8 Source inclusion | All six as candidate families/units; only open-licence sources eligible for text ingestion | Product owner |
| G9 Material class | Unit-level with source default | Product owner |
| G10 Locale availability | Defer, or minimal `global|local|unknown` | Product owner |
| G11 Time bands | `under_5`, `5_10`, `10_20`, `20_40`, `40_plus`, `NS` | Product owner |
| G12 Source granularity | Family + snapshot | Product owner |
| Rights review | Manually review Rainforest Alliance, WWF, PBS, Tinkering Studio, and Build the Change terms | Owner/content owner |
| Visual review | Review the six sources' pages/PDFs; text extraction is not visual review | Owner/content owner |
| Family caregiver value | Review family units from `controlled_value=null` to `caregiver` before family release | Owner/content owner |
| Pilot subset | Start with Rainforest Alliance layers + Exploratorium Creature Construction | Coach/content owner |
| New parent issue | Published as T-070 / #76; do not reopen T-062 | Product owner |

## 9. Out of scope

- Changing T-041 mechanics, materials, scoring, age, time, safety, or
  co-creation.
- Changing T-013 ranking/filtering/retrieval.
- UI, deck, poster, or runtime implementation.
- Ingesting, adapting, or approving the six sources.
- Rewriting `0013`–`0016` or any approved record.
- OCR, visual-layer extraction, or visual review.
- Creating tickets or implementation code before owner approval.
- Required family participation or a caregiver-facing runtime product.
- A new database, RDF/OWL reasoner, or system of record.

## 10. Further notes

- The six sources are complementary, not curriculum authority. The Team Session
  Guide remains authoritative for outcomes, sequence, and philosophy.
- The first pass has 63 candidate units: Rainforest Alliance 6, WWF 17, PBS 10,
  Exploratorium 12, Build the Change 7, Institute of Play 11. These are coverage
  indicators, not approved units.
- The research handoff contains the per-unit tables, exact URLs, materials,
  times, and safety notes. This spec is the normative contract; the research is
  evidence.
- T-067 family engagement is already implemented and keeps caregiver units at
  `controlled_value=null` until review. This spec preserves that boundary.
- T-069 visual descriptions cover only eight text-missing extracted layers; it
  is not visual review of the six new sources.
- T-062/#68 is closed. T-070/#76 is the new parent; T-071–T-077 are the rollout
  tickets.
- No source, rights, audience, alignment, or release approval is granted by
  this spec.
