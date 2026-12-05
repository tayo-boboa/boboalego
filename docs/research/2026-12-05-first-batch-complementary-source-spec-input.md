# First-Batch Complementary-Source Spec Input

- **Status:** Research input for the spec author. This is **not** a source approval, rights decision, ontology import, implementation authorization, or replacement for `0013`, `0014`, `0015`, or `0016`.
- **Date:** 2026-12-05
- **Spec target:** `0017 — First-Batch Complementary-Source Integration and Ontology 1.3` (working title).
- **Baseline:** local `content-ontology-spec` HEAD `4eda394` — 34 commits ahead of `main` (`b61db70`) and 11 commits ahead of `origin/content-ontology-spec` (`3e504f5`). This is the `f6b4559` handoff baseline plus T-067 family engagement and T-062 closeout. The branch is active; re-check HEAD before the spec author starts. `main` does not contain the content-ontology rollout, the 57-source register, or the extended-resource work.
- **Scope:** the six sources selected for the first review batch:
  1. Rainforest Alliance Environmental Curriculum
  2. WWF Wild Classroom Biodiversity Toolkit
  3. PBS Kids Design Squad
  4. Exploratorium Tinkering Studio and Science Snacks
  5. LEGO Build the Change
  6. Institute of Play — Games and Learning Design Pack
- **Unit evidence:** [`2026-12-05-first-batch-source-review.md`](2026-12-05-first-batch-source-review.md). That file contains the per-source unit tables, exact titles/URLs, stated times, materials, safety notes, and T-041 columns.
- **Landscape:** [`2026-12-05-complementary-learning-resource-landscape.md`](2026-12-05-complementary-learning-resource-landscape.md).
- **Method:** inspected the branch, the existing source register, semantic-unit registers, content-ontology loader/schema, release seam, spec index, and ticket patterns; reviewed the six sources at unit level on 2026-12-05. No source was ingested; no code, spec, ticket, glossary, or ontology file was modified by this research.
- **Limits:** some source sites block automated access (notably WWF); licence summaries are a screening aid, not legal advice; visual review of third-party PDFs was not performed.

---

## 1. Executive synthesis

The spec author should write **one narrow spec** that does four things:

1. **Governs the six external sources as source families with snapshots**, without forcing web pages into the existing local-file `path`/`sha256`/`size` fields.
2. **Registers their meaningful units** using the existing semantic-unit register pattern, extended with structured material, time, safety, accessibility, and game profiles.
3. **Adds ontology 1.3 additively**, so content ontology 1.0–1.2 and semantic-register 1.0 remain loadable.
4. **Defines the release boundary**: course/family consumers may receive approved supplemental units; the T-041 child game flow receives none of these units by default.

**Owner-confirmed 2026-12-05:** units carry a separate `approval_state` (`candidate`, `approved`, `retired`); `family_engagement` is a third release consumer; and free-access copyrighted sources are metadata-only/private-cache, with full PDFs never committed.

The central architectural finding is that the existing registers are **two different shapes**:

- the source register is built for **local files** (`path`, `sha256`, `size`, `format` in `pdf|pptx|xlsx`);
- the content ontology is built for **curriculum units** (`slide`, `page`, `build_step`, `transcript_window`, `link_section`, `region`, `diagram`) and a fixed set of pedagogical intents.

The six sources are mostly **websites with multiple page/PDF snapshots**, and their units are mostly **activities, lessons, games, practices, and challenges** — unit types the content ontology does not yet accept. A spec that simply appends `ELR-058+` local-file records will fail to represent them. A spec that adds new unit types to the content ontology without a snapshot model will lose provenance. Both must be solved together.

**Recommendation:** extend the **schema** to 1.1/1.3, keep the existing **register instances** closed and loadable, add a **second register instance** for the six sources using the same schema, and add a **separate crosswalk register** for session/outcome links. Do not fork the register pattern and do not put session IDs on source units.

---

## 2. Baseline state the spec author must respect

### 2.1 Branch and artifacts

| Artifact | Version | State | What it already does |
|---|---|---|---|
| `docs/spec/0013-part-vocabulary-and-semantic-ontology.md` | 0.3 | Approved | Part concepts, occurrences, capabilities, function, rationale, idea uses |
| `docs/spec/0014-curriculum-content-intent-ontology.md` | 0.1 | Approved | Content units, pedagogical intent, outcomes, visual regions, Session 5 pilot |
| `docs/spec/0015-corpus-wide-content-and-part-ontology-rollout.md` | 0.3 | Approved for ticketing | Corpus-wide rollout, audience 1.1, visual context, release seam |
| `docs/spec/0016-extended-learning-resources-for-course-and-family-engagement.md` | 0.3 | Approved for ticketing | 57-resource governance, caregiver/supplemental 1.2, optional family lane |
| `src/bioglow/assets/content_ontology.schema.json` | 1.2 | Current | Documents content ontology 1.2; Python loader is authoritative |
| `src/bioglow/content_ontology.py` | — | Current | Loads 1.0–1.2, validates, releases course/game batches |
| `src/bioglow/source_register.py` | 1.0 | Current | Governed source register for the 57 local files |
| `src/bioglow/coach_archive_annotations.py` | 1.0 | Current | Coach/archive semantic-unit register |
| `src/bioglow/learner_activity_annotations.py` | 1.0 | Current | Learner-activity semantic-unit register |
| `src/bioglow/vocabulary/registry.py` | 0.3 | Current | Part vocabulary 0.2/0.3, rationales, projection |
| `data/ontology/extended-learning-source-register.json` | 1.0 | 57 sources | Rights/safety approved for processing; content/audience `needs_review` |
| `data/ontology/coach-archive-semantic-units.json` | 1.0 | 246 units | All `needs_review`, 0 approved |
| `data/ontology/learner-activity-semantic-units.json` | 1.0 | 274 units | All `needs_review`, 0 approved |
| `data/ontology/extended-learning-extraction.json` | T-068 | New | OCR text and image layers for approved sources |
| `data/ontology/extended-learning-visual-descriptions.json` | T-069 | New | Reviewed visual descriptions for text-missing page layers |
| `data/ontology/family-engagement-semantic-units.json` | T-067 | 28 units | Optional family prompts/game tasks; all `needs_review`; caregiver `controlled_value=null` |

### 2.2 Branch delta

- `main` lacks the content-ontology rollout. The spec must **not** baseline on `main`.
- Local HEAD is **11 commits ahead of origin**. The spec author should work from a worktree or wait for a push; do not overwrite the current checkout.
- **T-069 / #75** is committed and registered for “Reviewed visual descriptions for text-missing extracted page layers.” Do not reuse the T-069 ticket ID.
- The working tree contains in-progress **T-067 family-engagement** work (`data/ontology/family-engagement-semantic-units.json`, `scripts/build_family_engagement_annotations.py`, `src/bioglow/family_engagement_annotations.py`, `tests/test_family_engagement_annotations.py`, and modified T-067/README ticket docs). This research did not create it; coordinate with the owner before touching family annotations.
- The only uncommitted files from this research are the three dossiers (this file, the landscape, and the first-batch review). They are not part of the spec contract.

### 2.3 What is already decided

- `0016` and T-062–T-069 define the extended-resource pattern: source register → semantic-unit registers → content ontology → consumer release.
- Rights/child-safety for the existing 57 sources are approved **for processing**, not for content release. Content/audience review remains pending.
- The semantic-unit registers intentionally **do not** carry `session_ids` or `outcome_ids`; the loader rejects BIOGLOW alignment fields on units.
- The semantic-unit loader currently requires every unit to be `review_state=needs_review`. It cannot represent a reviewed or approved extended unit.
- `bioglow_alignment` currently accepts only `comparative_only` or `not_established`. It cannot represent an approved BIOGLOW alignment.
- The source register does not support URLs, snapshots, media types, or web retrieval metadata.
- The content ontology `UNIT_TYPES` does not include `activity`, `game`, `challenge`, `practice`, `story`, `template`, `reference`, `family_prompt`, or `lesson`.

These are the gaps the spec must close.

---

## 3. What the spec must solve

| Gap | Why it matters | Spec decision needed |
|---|---|---|
| Web sources vs local files | Six sources are websites with multiple pages/PDFs; the source register expects one file per source | Add source-family + snapshot model; keep local-file records unchanged |
| Unit types | Activities, games, challenges, and practices are not accepted by content ontology 1.2 | Add additive unit types and a mapping to existing types |
| Structured materials | The register stores `materials` as a free string | Add `material_profile` with class, items, substitutions, availability, cost, prep |
| Structured time | `time` is a free string | Add `time_profile` with source-stated minutes, estimate, band |
| Structured safety | `safety` is a free string | Add `safety_profile` with hazards, supervision, mitigations, review |
| Structured accessibility | `accessibility` is a free string | Add `adaptation_profile` with tags and notes |
| Game metadata | Games are described only as `unit_type=game` or `activity` | Add `game_profile` with structure, mechanic, scoring policy, players, end condition |
| Approval state | All extended units must remain `needs_review`; no approved extended unit can be released | Add unit-level `approval_state`; keep `review_state` for evidence maturity |
| BIOGLOW alignment | Semantic units cannot carry session/outcome links; `aligned` is not a value | Keep units source-only; add a separate crosswalk register |
| Rights storage | Copyrighted PDFs must not be committed as source files | Add `storage`/`redistribution`/`adaptation` fields; metadata-only/private cache |
| Release | `release_content_batch` handles content units but not extended units | Add a release adapter or extended-unit release path |
| T-041 | Household/printed/device units must not enter child game suggestions | Add explicit exclusion reason codes and tests |
| Determinism | Web retrieval timestamps are non-deterministic | Keep timestamps in a separate snapshot manifest; canonical register stays deterministic |

---

## 4. Recommended source-family and snapshot model (register 1.1)

The recommended model keeps the existing local-file `sources` collection **unchanged** and adds a parallel `source_families` + `snapshots` model for external sources, all in the same schema version 1.1. Existing 1.0 register instances remain loadable.

### 4.1 Why a family + snapshot model

A source family is the publisher/collection (e.g. “Rainforest Alliance Environmental Curriculum”). A snapshot is one reviewed page or PDF at a point in time (e.g. “Ages 5–8, Lesson 1” page). A unit is one meaningful activity/section within a snapshot. This prevents:

- treating a whole website as one source;
- losing the exact page/PDF that supported a unit;
- inheriting old approval when a page changes;
- forcing a multi-page site into one `path`/`sha256` pair.

### 4.2 Source family record (recommended)

```json
{
  "source_id": "XLR-001",
  "title": "Rainforest Alliance Environmental Curriculum",
  "publisher": "Rainforest Alliance",
  "canonical_url": "https://www.rainforest-alliance.org/environmental-curriculum",
  "source_type": "web",
  "register_id": "complementary-learning-resources",
  "authority_role": "supplemental",
  "source_kind": "link",
  "rights_state": "pending",
  "rights_basis": "free_access",
  "license_id": "RA-curriculum-terms",
  "attribution": "Rainforest Alliance Environmental Curriculum",
  "redistribution": "not_allowed",
  "adaptation": "permission_required",
  "approval_state": "candidate",
  "audience": {
    "declared": null,
    "inferred": "mixed",
    "confidence": "medium",
    "review_state": "inferred_needs_owner_review"
  },
  "review_state": "needs_review",
  "scope": ["ages 5-8", "ages 8-11"],
  "related_sources": ["XLR-002"],
  "snapshot_ids": ["XLR-001-S001", "XLR-001-S002"]
}
```

### 4.3 Snapshot record (recommended)

```json
{
  "snapshot_id": "XLR-001-S001",
  "source_id": "XLR-001",
  "url": "https://www.rainforest-alliance.org/resource-item/what-animals-live-in-the-rainforest-lesson/",
  "retrieved_at": "2026-12-05T00:00:00Z",
  "http_status": 200,
  "media_type": "text/html",
  "content_hash": "<sha256 of the reviewed response body or PDF>",
  "storage": "metadata_only",
  "rights_state": "pending",
  "approval_state": "candidate",
  "review_state": "needs_review",
  "locator": {"page": null, "section": "lesson page"}
}
```

### 4.4 ID scheme recommendation

Use a new prefix for the complementary batch:

- Source family: `XLR-001` … `XLR-006`
- Snapshot: `XLR-001-S001`
- Unit: `XLR-001-U001`
- Crosswalk: `XLR-001-U001->S01` or `XW-001`

Do **not** continue `ELR-058+`. The 57-source ELR corpus is a closed, rights-approved set; a new prefix signals a different corpus, rights basis, and storage model. Keep `ELR-*` as the alias/related-source value where a unit is derived from the existing corpus.

### 4.5 One register instance or two?

Recommendation: **one schema, two register instances**.

- Keep `extended-learning-resources` (57 local files) as the closed, approved-for-processing instance.
- Add `complementary-learning-resources` (six web families) as a second instance validated by the same loader 1.1.
- Do not mix web snapshots into the 57-file register; that would change its scope and complicate the existing approval evidence.

This is an extension of the pattern, not a fork: same schema, same loader, same review states, same deterministic writer.

---

## 5. Recommended semantic-unit model (register 1.1)

The existing unit record already has the right core: `unit_id`, `source_id`, `unit_type`, `title`, `source_locator`, `audience`, `source_intent`, `inference`, `what`, `how`, `sequence_role`, `learner_action`, `coach_action`, `controlled_intent_values`, `assistant_intents`, `evidence`, `bioglow_alignment`, `proposed_application`, `review_state`, `visual_review_status`, `disposition`, `extraction_method`, `materials`, `time`, `age`, `safety`, `accessibility`.

The spec should **add structured profiles** while keeping the old string fields for backward compatibility (or deprecate them in a later version).

### 5.1 Recommended unit record

```json
{
  "unit_id": "XLR-001-U001",
  "source_id": "XLR-001",
  "snapshot_id": "XLR-001-S001",
  "unit_type": "lesson",
  "title": "Ages 5-8, Lesson 1: What Animals Live in the Rainforest?",
  "source_locator": "lesson page; PDF pp.1-9",
  "audience": {
    "controlled_value": "learner",
    "inferred_audience": "learner",
    "confidence": "high",
    "review_state": "inferred_needs_owner_review"
  },
  "source_intent": "Introduce rainforest animals and the four layers through videos, matching, and art.",
  "inference": "Candidate subject content for Session 1 or 2; no BIOGLOW outcome link established.",
  "what": "Rainforest animals and the four layers.",
  "how": "Video, matching worksheet, quiz, word search, coloring, math, mural.",
  "sequence_role": "Standalone lesson in the publisher's ages 5-8 sequence.",
  "learner_action": "Watch, match, color, count, discuss.",
  "coach_action": "Prepare printables; guide discussion; check food/paint constraints.",
  "action_evidence": "source_stated",
  "controlled_intent_values": ["define_explain", "orient_recall", "practice_apply", "design_create"],
  "controlled_intent_review_state": "candidate_needs_review",
  "assistant_intents": ["explain", "locate"],
  "evidence": {
    "text_or_paraphrase": "Lesson overview lists the animals, layers, worksheet, quiz, and art tie-in.",
    "exact_locator": "lesson page; PDF pp.1-9",
    "review_state": "needs_owner_review"
  },
  "bioglow_alignment": "not_established",
  "proposed_application": "Course subject candidate for Session 1/2; not a child game input.",
  "review_state": "needs_review",
  "approval_state": "candidate",
  "visual_review_status": "not_visually_reviewed",
  "disposition": "course_candidate",
  "extraction_method": "native_pdf_text",
  "material_profile": {
    "material_class": ["printed_paper", "household_consumable"],
    "items": ["worksheets", "paint", "paper", "video"],
    "substitutions": [],
    "availability": "common",
    "cost": "low",
    "prep": "print"
  },
  "time_profile": {
    "source_stated_minutes": null,
    "estimate_minutes": 45,
    "time_band": "40_plus"
  },
  "age_profile": {
    "source_stated": "5-8",
    "reviewed": null
  },
  "safety_profile": {
    "hazards": ["food_allergen", "paint"],
    "supervision": "coach_nearby",
    "mitigations": "Check allergens; use washable paint; clean surfaces.",
    "review_state": "needs_review"
  },
  "adaptation_profile": {
    "tags": ["visual", "language", "motor"],
    "notes": "Offer picture cards, oral response, and a no-paint alternative."
  },
  "game_profile": {
    "structure": "matching",
    "mechanic": "matching",
    "scoring_policy": "no_score",
    "players": "small_group",
    "end_condition": "cooperative",
    "reflection_prompt": "Which animal surprised you, and why?"
  },
  "source_use": ["curriculum_subject", "optional_learner_activity"],
  "delivery_lane": ["course", "coach_challenge"]
}
```

### 5.2 Field rules

| Field | Rule |
|---|---|
| `snapshot_id` | Required for external sources; must resolve to the source family’s snapshot. |
| `unit_type` | Additive enum; see §6.2. |
| `material_profile.material_class` | Controlled set; see §6.3. |
| `time_profile.source_stated_minutes` | Only when the source states it; otherwise `null`. |
| `time_profile.estimate_minutes` | Editorial estimate; must be labelled as such in the record. |
| `time_profile.time_band` | Derived from source-stated or estimate; `NS` when unknown. |
| `age_profile.source_stated` | Exact source wording; `null` if not stated. |
| `safety_profile` | Required for any household/outdoor/food/electrical unit; `needs_review` until coach review. |
| `adaptation_profile` | Tags plus notes; no claim that the activity is fully accessible. |
| `game_profile` | Required only for `game`/`challenge` units; optional for lessons. |
| `bioglow_alignment` | Keep `not_established` until a separate crosswalk is reviewed. |
| `review_state` | Evidence maturity: `source_stated`, `extracted`, `reviewed`, `needs_review`, `unresolved`, `unknown`. |
| `approval_state` | Authorization: `candidate`, `approved`, `retired`. Do not use `review_state=reviewed` as approval. |
| `disposition` | Why the unit is in its current state; controlled values recommended in §6.4. |

---

## 6. Content ontology 1.3 delta

The spec should add fields and values **additively**. Existing 1.0–1.2 documents must load unchanged, and existing `SESSION 5`/`BOOK 1`/`BOOK 2` records must not be rewritten.

### 6.1 Source additions

| Field | Type | Purpose |
|---|---|---|
| `source_type` | `local_file`, `web`, `api` | Distinguishes file sources from web families. |
| `snapshot_id` | string? | Optional on sources; required on units from web sources. |
| `rights_basis` | `open_license`, `free_access`, `official_program`, `api_terms`, `permission`, `unknown` | Explains why the rights state is what it is. |
| `license_id` | string? | Stable licence/terms identifier. |
| `attribution` | string? | Required attribution text. |
| `redistribution` | `allowed`, `allowed_with_conditions`, `not_allowed`, `unknown` | Whether source files may be stored/redistributed. |
| `adaptation` | `allowed`, `allowed_with_conditions`, `permission_required`, `unknown` | Whether units may be adapted. |
| `storage` | `metadata_only`, `private_cache`, `tracked` | How the snapshot is stored. |

### 6.2 Unit type additions

Add to `UNIT_TYPES`:

- `lesson`
- `activity`
- `game`
- `challenge`
- `practice`
- `story`
- `template`
- `reference`
- `family_prompt`
- `link_section` (existing)

Keep existing types unchanged. A `lesson` may contain child units; an `activity` may be a standalone unit; a `game` may have `game_profile`.

### 6.3 Material classes

Recommended controlled values:

- `team_inventory`
- `household_reusable`
- `household_consumable`
- `natural_found`
- `printed_paper`
- `digital`
- `purchased_kit`
- `dangerous_tool`

Source-level default plus unit override, matching the audience pattern in `0015`.

### 6.4 Source use and delivery lane

`source_use`:

- `curriculum_subject`
- `coach_practice`
- `optional_learner_activity`
- `family_engagement`
- `game_inspiration`
- `part_ontology_reference`
- `visual_support`
- `reference_only`

`delivery_lane`:

- `course`
- `coach_challenge`
- `family`
- `game_design`
- `reference`

Do **not** add `t041` as a lane. T-041 eligibility is a consumer decision, not a source-use label.

### 6.5 Game profile

Recommended fields:

| Field | Values |
|---|---|
| `structure` | `cooperative_mission`, `solo_challenge`, `turn_based`, `free_play`, `story_game`, `puzzle`, `build_challenge`, `matching`, `sorting`, `relay` |
| `mechanic` | `build_to_constraint`, `memory`, `matching`, `sorting`, `sequencing`, `balancing`, `hide_and_find`, `describe_and_build`, `storytelling`, `role_play`, `pattern_making`, `cause_and_effect`, `mystery_identification`, `relay` |
| `scoring_policy` | `no_score`, `source_scored_reference_only` |
| `players` | `solo`, `pair`, `small_group`, `whole_team`, `family` |
| `end_condition` | `cooperative`, `time_end`, `stop_when`, `source_defined` |
| `reflection_prompt` | string? |

The `source_scored_reference_only` value is important: Rainforest Alliance’s crop relay awards a point; the source can be recorded without importing scoring.

### 6.6 Approval and review states

**Owner-confirmed 2026-12-05:** separate the two concepts.

- `review_state`: evidence maturity (`source_stated`, `extracted`, `reviewed`, `needs_review`, `unresolved`, `unknown`).
- `approval_state`: authorization (`candidate`, `approved`, `retired`).

A unit is eligible for release only when:

- source `approval_state=approved`;
- source `rights_state=approved` or `rights_basis=open_license`;
- unit `approval_state=approved`;
- unit `review_state in {source_stated, reviewed}`;
- audience is allowed for the consumer;
- `source_use`/`delivery_lane` is allowed for the consumer.

This prevents “reviewed” from silently meaning “approved.”

### 6.7 Release consumer additions

Current `CONSUMER_USES` is `{course_authoring, child_game_suggestion}`.

**Owner-confirmed 2026-12-05:** add `family_engagement` as a third consumer because `0016` makes family first-class and optional. The alternative — releasing family units through `course_authoring` with `source_use=family_engagement` — is less explicit and easier to misuse.

### 6.8 Reason codes

Add explicit suppression reasons:

- `lane_not_eligible`
- `source_use_not_allowed`
- `rights_not_cleared`
- `approval_missing`
- `material_not_inventory`
- `safety_not_reviewed`
- `scoring_not_allowed`
- `snapshot_unavailable`
- `crosswalk_not_approved`

Keep existing codes: `source_not_approved`, `audience_unknown`, `audience_disallowed`, `claim_not_approved`, `endpoint_not_eligible`.

---

## 7. Rights and storage model for the six sources

| Source family | Rights basis | Redistribution | Adaptation | Storage recommendation |
|---|---|---|---|---|
| Rainforest Alliance | Free access; copyrighted; terms review | `not_allowed` | `permission_required` | Metadata + short paraphrase; no committed PDFs |
| WWF Wild Classroom | Free access; some sign-in; copyrighted | `not_allowed` | `permission_required` | Metadata + short paraphrase; manual review |
| PBS Kids Design Squad | Free access; WGBH/Intel; reproducible challenge sheets | `allowed_with_conditions` | `allowed_with_conditions` | Metadata + short excerpts; verify terms |
| Exploratorium Science Snacks | CC BY-NC-SA 4.0 | `allowed_with_conditions` | `allowed_with_conditions` | Extracted text/units may be stored with attribution/share-alike |
| Exploratorium Tinkering Studio | Free educational use; per-guide terms | `allowed_with_conditions` | `permission_required` | Metadata + short excerpts; verify per guide |
| LEGO Build the Change | Free access; LEGO terms | `not_allowed` | `permission_required` | Metadata + short paraphrase; no committed packs |
| Institute of Play | CC BY-NC-SA 4.0 | `allowed_with_conditions` | `allowed_with_conditions` | Extracted text/units may be stored with attribution/share-alike |

**Storage rule (owner-confirmed 2026-12-05):** `docs/source/` remains immutable evidence for approved local sources. External copyrighted PDFs must **not** be committed there. Use `metadata_only` or a git-ignored private cache; store URL, retrieval time, hash, HTTP status, and locator in the snapshot manifest. Only open-licence sources may have extracted text/units stored; free-access copyrighted sources are metadata + short excerpts only.

**Determinism rule:** retrieval timestamps belong in a separate `snapshot_manifest` and must not affect the deterministic unit/register output. A changed snapshot gets a new `snapshot_id`; old citations remain attached to the old snapshot.

---

## 8. Release and consumer contract

### 8.1 Course authoring

May receive approved units with:

- audience `coach`, `learner`, or `mixed`;
- `source_use` in `curriculum_subject`, `coach_practice`, `optional_learner_activity`, `game_inspiration`;
- `delivery_lane` in `course`, `coach_challenge`, `game_design`;
- source approval, rights, review, and evidence gates satisfied.

Supplemental units remain labelled `supplemental`; they cannot be described as Guide-aligned without a reviewed crosswalk.

### 8.2 Family engagement

May receive approved units with:

- audience `caregiver`;
- `source_use=family_engagement`;
- `delivery_lane=family`;
- optional framing and no required participation;
- source/rights/review gates satisfied.

If the spec does not add a third consumer, family units must carry `source_use=family_engagement` and be released under `course_authoring` with a visible label.

### 8.3 Child game suggestion (T-041)

Default: **no unit from the six sources is eligible**.

Why:

- Rainforest Alliance, WWF, PBS, Exploratorium, and Build the Change use printed, household, water, food, electrical, or device materials.
- Institute of Play is a design framework, not a child game content unit.
- T-041 requires team inventory only, no score, ≤20 minutes, age-adjusted, one session objective/Core Value, and child choice.

The release seam must exclude these units with `lane_not_eligible`, `material_not_inventory`, `source_use_not_allowed`, or `scoring_not_allowed`. A future T-041 scope change is a separate spec/ADR; `0017` must not change it.

### 8.4 Suggested release algorithm

1. Resolve source family and snapshot.
2. Check source existence and snapshot status.
3. Check source approval, rights basis, redistribution/adaptation, and audience.
4. Check unit approval, review state, and evidence.
5. Check `source_use` and `delivery_lane` against the consumer.
6. Check material class, scoring policy, safety, and time for child game.
7. Return eligible records or explicit exclusion reasons.
8. Preserve source/snapshot locator and claim IDs.

---

## 9. Crosswalk policy

The existing semantic-unit loader forbids `session_ids` and `outcome_ids` on units. Keep that rule.

Add a separate crosswalk register:

```json
{
  "crosswalk_id": "XW-001",
  "unit_id": "XLR-001-U001",
  "session_id": "S01",
  "outcome_ids": ["OUT-..."],
  "claim_type": "reviewed",
  "review_state": "needs_review",
  "approval_state": "candidate",
  "evidence": {
    "source_id": "XLR-001",
    "snapshot_id": "XLR-001-S001",
    "locator": "lesson page; PDF pp.1-9",
    "quote_or_paraphrase": "..."
  }
}
```

Rules:

- A crosswalk is evidence-bearing; no keyword or proximity inference.
- A unit may have zero or many crosswalks.
- A crosswalk may be `candidate` while the unit is `candidate`.
- A crosswalk cannot be `approved` unless the unit is approved and the Guide/slide evidence is reviewed.
- `no_direct_outcome` is an explicit crosswalk state, not a silent absence.

This is how the spec keeps units source-only while still supporting course creation.

---

## 10. Determinism and rebuild

- Canonical register/unit JSON must be deterministic: sorted IDs, sorted keys, no retrieval timestamps, no volatile HTTP headers.
- Snapshot retrieval time, HTTP status, and content hash live in a separate `snapshot_manifest` (or a `retrieved_at` field explicitly excluded from deterministic comparison).
- Rebuilding from unchanged snapshots produces identical unit/register output.
- A changed snapshot creates a new `snapshot_id`; old units remain attached to the old snapshot and old citations.
- No source file, image, slide, or PDF is modified.
- No network call at load time. Retrieval is an ingestion-time operation.

---

## 11. Test plan

The spec author should require tests at the public seams, not private helpers.

| Test | Expected behavior |
|---|---|
| Load existing 1.0 source register | Unchanged; 57 sources; no new required fields |
| Load existing 1.0 semantic registers | Unchanged; all units remain loadable |
| Load content ontology 1.2 | Unchanged; 1.0–1.2 loadable |
| Load new source family 1.1 | Validates URL, snapshot, rights, approval, audience |
| Reject unsafe path/URL | Rejects `..`, absolute paths, non-http(s) URLs, missing hash |
| Reject unapproved rights | Rejects unit release when rights are pending |
| Reject missing snapshot | Rejects unit with dangling `snapshot_id` |
| Reject invalid material/time/safety | Rejects unknown enum values and missing safety for household units |
| Reject approved unit without evidence | Rejects `approval_state=approved` with no evidence/locator |
| Release course batch | Approved coach/mixed units eligible; supplemental labelled |
| Release family batch | Caregiver units eligible only with optional framing |
| Release child game batch | All six source units excluded with explicit reason codes |
| Crosswalk validation | Dangling unit/session/outcome refs rejected; unsupported alignment remains absent |
| Deterministic rebuild | Same output from unchanged inputs; timestamps excluded |
| No source mutation | Source files/hashes unchanged |
| No network at load | Loader makes no HTTP calls |

---

## 12. Requirements and acceptance criteria (recommended)

Use a new prefix `CMP-*` (complementary) and add it to `docs/spec/README.md`.

| ID | Requirement / acceptance |
|---|---|
| CMP-01 | A source-family register accounts for all six sources with stable ID, publisher, canonical URL, source type, authority role, rights basis, licence/terms, attribution, redistribution, adaptation, approval state, audience, scope, and snapshot IDs. |
| CMP-02 | A snapshot model records URL, retrieval time, HTTP status, media type, content hash, storage mode, rights/approval state, and locator without forcing web sources into local-file fields. |
| CMP-03 | Existing 1.0 source register and semantic-unit registers remain loadable; the new schema is additive. |
| CMP-04 | A semantic-unit register 1.1 records source/snapshot/unit IDs, unit type, audience, intents, evidence, material/time/age/safety/accessibility/game profiles, source use, lane, review state, and approval state. |
| CMP-05 | Content ontology 1.3 additively supports the new unit types, material classes, source-use/lane values, and game profile; 1.0–1.2 remain loadable. |
| CMP-06 | Review state and approval state are distinct; a unit is not eligible merely because it is `reviewed`. |
| CMP-07 | Web snapshots respect rights: copyrighted sources are metadata-only/private-cache; open-licence sources retain attribution and share-alike. |
| CMP-08 | A separate crosswalk register links units to sessions/outcomes only with evidence; no forced alignment. |
| CMP-09 | The release seam supports `course_authoring` and `family_engagement` and excludes all six sources from `child_game_suggestion` by default. |
| CMP-10 | Exclusion reasons are stable and include lane, source use, rights, approval, material, safety, scoring, snapshot, and crosswalk. |
| CMP-11 | Rebuilds are deterministic; retrieval timestamps do not affect canonical output; source files are never mutated. |
| CMP-12 | Tests cover valid/invalid source families, snapshots, units, audience/rights/approval, material/safety, course/family release, T-041 exclusion, crosswalks, and deterministic rebuild. |
| CMP-13 | The spec does not change T-013 ranking/filtering, T-041 mechanics, source documents, or existing approved specs. |
| CMP-14 | The spec identifies every open owner decision and does not treat a candidate unit as approved. |

---

## 13. Recommended ticket decomposition

The spec author can adjust, but this split matches the existing T-062–T-069 pattern:

| Ticket | Workstream | Depends on |
|---|---|---|
| T-070 | Source-family/snapshot register 1.1 and loader | Spec 0017 |
| T-071 | Semantic-unit register 1.1 with structured profiles | T-070 |
| T-072 | Content ontology 1.3 schema/loader additive fields | T-070, T-071 |
| T-073 | Crosswalk register and validation | T-071 |
| T-074 | Release seam extension: course/family/T-041 exclusion | T-072, T-073 |
| T-075 | Populate the six source families and 63 candidate units | T-070–T-073 |
| T-076 | Coverage/reporting, deterministic rebuild, tests | T-074, T-075 |

**ID note:** T-069 / #75 is already used for “Reviewed visual descriptions for text-missing extracted page layers.” Do not reuse it. Start this spec’s tickets at T-070 or the next free number at publication time.

Do not create implementation tickets until the owner approves the spec and the rights/storage posture.

---

## 14. Process and document alignment

The spec author should follow the existing pattern:

1. **Research input:** this file plus the first-batch review.
2. **Spec:** `docs/spec/0017-first-batch-complementary-source-integration.md` (or the owner’s chosen title).
3. **Spec index:** add a row to `docs/spec/README.md`; add `CMP-*` to the requirement prefix table.
4. **Tickets:** `docs/tickets/T-070...` onward, with GitHub issue numbers; parent under T-062/#68 or a new parent if the owner prefers. T-069/#75 is already taken.
5. **Data:** `data/ontology/complementary-learning-source-register.json`, `complementary-semantic-units.json`, `complementary-crosswalks.json`.
6. **Evidence:** keep unit-level evidence in the research dossier and the register; do not duplicate full copyrighted pages.
7. **Glossary:** add only agreed terms; candidates are listed in §15.
8. **ADR:** only if the owner makes a hard-to-reverse choice (e.g. one source model vs two, or metadata-only storage). A spec is usually enough.

### 14.1 Spec structure to reuse

Follow `0016`:

- Problem
- Goal and boundaries
- User stories
- Implementation decisions
- Requirements and acceptance
- Testing decisions
- Ticket mapping
- Open items
- Out of scope
- Further notes

### 14.2 Definition of spec-complete

From `docs/spec/README.md`: every requirement has an ID and acceptance test; inputs/outputs/failure modes named; design decisions referenced; no unimplemented TBD outside Open Items; ticketable without further product decisions.

---

## 15. Decision record and remaining grilling

The owner has confirmed **A / A / A**:
- spec target = first-batch complementary-source integration;
- baseline = local `content-ontology-spec` HEAD;
- register shape = extend existing registers, not fork.

The owner also confirmed the three consequential decisions below on 2026-12-05.

| ID | Decision | Confirmed value |
|---|---|---|
| G3 | Unit-level approval state | Add `approval_state` to units (`candidate`, `approved`, `retired`); keep `review_state` for evidence maturity. |
| G4 | Add `family_engagement` consumer | Add it as a third release consumer; family content stays optional and is never a child-game input. |
| G5 | Store copyrighted snapshots | No; metadata-only or git-ignored private cache. Only open-licence sources may have extracted text/units stored. |

These are now spec inputs, not open questions. The spec author must implement them explicitly.

The remaining decisions have recommended defaults. The spec author may proceed with these unless the owner overrides them.

| ID | Decision | Recommendation | Status |
|---|---|---|---|
| G1 | ID prefix for the new corpus | `XLR-*` for source families, `XLR-*-S*` for snapshots, `XLR-*-U*` for units. Do not continue `ELR-058+`. | Open |
| G2 | One register instance or two | Two instances, one schema: keep the 57-file ELR register closed; add `complementary-learning-resources`. | Open |
| G6 | Add `game_profile` now | Yes, minimal fields; it is needed to distinguish a game from an activity and to record `no_score`/`source_scored_reference_only`. | Open |
| G7 | Put BIOGLOW alignment on units | No; keep units source-only and use a separate crosswalk register. | Open |
| G8 | Include all six sources now | Yes, all six as source families and candidate units; only open-licence sources are eligible for text ingestion. | Open |
| G9 | `material_class` at source or unit | Unit-level with source default, matching audience semantics. | Open |
| G10 | `locale_availability` now | Defer or add a minimal `global|local|unknown` value; do not build a local-availability database yet. | Open |
| G11 | `time_band` values | Use the existing proposed bands: `under_5`, `5_10`, `10_20`, `20_40`, `40_plus`, `NS`. | Open |
| G12 | Source family vs one source per page | Family + snapshot; do not treat a whole website as one source. | Open |

If the owner does not answer the remaining items, the spec author should use these defaults and record them explicitly in the spec’s “Implementation decisions.”

---

## 16. Handoff checklist for the spec author

- [ ] Create a worktree from the current local `content-ontology-spec` HEAD (recorded here as `4eda394`; re-check before starting); do not work in the current checkout.
- [ ] Read `0015`, `0016`, T-062–T-069 (including T-069/#75), `source_register.py`, `content_ontology.py`, and both semantic-unit registers.
- [ ] Read the first-batch review for the six source/unit tables.
- [ ] Apply confirmed G3–G5; decide G1/G2/G6–G12 or adopt the recommendations.
- [ ] Write the spec with `CMP-*` requirements and acceptance tests.
- [ ] Add the spec to `docs/spec/README.md`.
- [ ] Create tickets only after owner approval; do not create implementation tickets in the spec PR.
- [ ] Do not modify `docs/source/`, `data/manifest.json`, T-013 ranking, T-041 mechanics, or existing approved specs.
- [ ] Do not commit copyrighted PDFs or full page text.
- [ ] Record every candidate unit as `candidate`/`needs_review`; no auto-approval.

---

## Appendix A — Six source-family records (recommended)

| ID | Family | Publisher | Primary use | Rights basis | Units (first pass) | Lane |
|---|---|---|---|---|---:|---|
| XLR-001 | Rainforest Alliance Environmental Curriculum | Rainforest Alliance | Rainforest subject content | Free access; terms review | 6 lessons | Course / coach |
| XLR-002 | WWF Wild Classroom Biodiversity Toolkit | WWF | Biodiversity, adaptation, role-play, audit | Free access; some sign-in | 17 activities/resources | Course / coach |
| XLR-003 | PBS Kids Design Squad | PBS/WGBH | Household engineering challenges | Free access; WGBH terms | 10 detailed/named challenges | Coach challenge |
| XLR-004 | Exploratorium Tinkering Studio + Science Snacks | Exploratorium | Mechanisms, cardboard creatures, shadow, phenomena | CC BY-NC-SA (Science Snacks); free educational use (Tinkering) | 12 projects/snacks | Coach / family |
| XLR-005 | LEGO Build the Change | LEGO Group | Child voice, sustainability challenge, showcase | Free access; LEGO terms | 7 packs | Course / coach / family |
| XLR-006 | Institute of Play — Games and Learning | Institute of Play / CLA | Game design process and tools | CC BY-NC-SA 4.0 | 11 sections/tools | Game design |

## Appendix B — Mapping from the first-batch review to semantic-unit 1.1

| First-batch review field | Register 1.1 field |
|---|---|
| Unit ID (`RA-58-01`, `WWF-08`, etc.) | Temporary review ID; replace with `XLR-*-U*` |
| Title and locator | `title`, `source_locator`, `snapshot_id` |
| Audience | `audience.controlled_value` + `inferred_audience` + `confidence` |
| Time | `time_profile.source_stated_minutes` / `estimate_minutes` / `time_band` |
| Grouping | `game_profile.players` or `grouping` |
| Materials | `material_profile.material_class` + `items` |
| Intent | `controlled_intent_values` |
| Structure | `game_profile.structure` |
| T-041 column | `delivery_lane` + `source_use`; not a release flag |
| Safety notes | `safety_profile` |
| Rights notes | Source family `rights_basis`/`license_id`/`redistribution`/`adaptation` |
| Review state | `review_state=needs_review`, `approval_state=candidate` |

## Appendix C — What the spec must not do

- Do not baseline on `main`.
- Do not create a parallel register schema.
- Do not force web pages into local-file `path`/`sha256`/`size`.
- Do not commit copyrighted PDFs or full page text.
- Do not treat `review_state=reviewed` as approval.
- Do not put `session_ids`/`outcome_ids` on semantic units.
- Do not add household/printed/device units to T-041.
- Do not change T-013 ranking/filtering or T-041 mechanics.
- Do not infer session/outcome alignment from keywords.
- Do not mark any of the six sources or their units approved without owner/content review.
- Do not create implementation tickets before spec approval.

---

**Bottom line for the spec author:** extend the existing pattern to 1.1/1.3, add a web source-family/snapshot model, add structured unit profiles, separate review from approval, keep crosswalks separate, and make the T-041 exclusion explicit. That is the smallest spec that uses the first-batch research without weakening the existing governance.
