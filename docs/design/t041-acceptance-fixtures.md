# T-041 acceptance fixtures and deterministic test strategy

- **Status:** Accepted test plan. No test or fixture files are created by this ticket.
- **Date:** 2026-12-08
- **Ticket:** [#101 Define acceptance fixtures and deterministic test strategy](https://github.com/tayo-boboa/boboalego/issues/101)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Depends on:** [Build Lab surface](t041-build-lab-surface.md), [materials resolver](t041-materials-resolver.md), [evidence and provenance](t041-evidence-provenance.md), [age bands](t041-age-bands.md), [degraded sessions](t041-degraded-sessions.md), [text-generation adapter](t041-text-generation-adapter.md), [save/WIP handoff](t041-save-wip-handoff.md)

## 1. Scope

This document maps every T-041 acceptance criterion to a fixture, a test layer,
or a coach gate. It defines the fixture inventory, ownership, golden plans,
snapshot strategy, and the release threshold.

It creates no test code and no fixture data. The implementation ticket creates
the files and wires the tests.

## 2. Where the fixtures live

```text
tests/fixtures/t041-build-lab/
  manifest.json          # owner, version, review, SHA-256 per file
  inventory.json         # a small InventorySnapshot (source: fixture)
  profiles.json          # child and team profiles
  household.json         # household records, including a material photo and a null image
  edges.json             # selected substitution edges and their piece counts
  content-pack.json      # the two patterns, seeds, turn slots, prompts
  golden/
    a-maze-ing-builder.plan.json
    a-maze-ing-sprout.plan.json
    session-8-team-model-builder.plan.json
    *.child.sprout.json
    *.child.builder.json
    *.child.innovator.json
    *.coach.json
  cases.json             # named edge cases and expected outcomes
```

The directory is separate from `tests/eval/` and the existing
`tests/fixtures/lift_mechanism_slice.json`. It is a new fixture family, not a
copy of `data/`.

## 3. Ownership

| Asset | Owner | Gate |
|---|---|---|
| `inventory.json` | Coach | Stock counts, per tier, match the club’s fixture stock. |
| `profiles.json` | Coach | The bands and allergens are the intended test profiles. |
| `household.json` | Coach | Materials, floors, choking, allergens, tools, supervision. |
| `edges.json` | Coach | Selected edges match the reviewed ontology; piece counts are correct. |
| `content-pack.json` | Coach + engineer | Wording and turn slots are acceptable; IDs and versions are stable. |
| `golden/*.plan.json` | Engineer | Expected plan facts and provenance. |
| `golden/*.child.*.json` | Engineer + coach | Rendered child copy and tone. |
| `golden/*.coach.json` | Engineer | Coach evidence and read-only behaviour. |
| `cases.json` | Engineer | Each case’s expected outcome. |
| `manifest.json` | Coach signs | The file hashes and the four manual gates. |

`manifest.json`:

```json
{
  "schema_version": "1.0",
  "fixture_version": "1.0.0",
  "owner": "coach",
  "review_state": "approved",
  "approved_at": "2026-12-08",
  "files": {
    "inventory.json": "sha256:...",
    "profiles.json": "sha256:...",
    "household.json": "sha256:...",
    "edges.json": "sha256:...",
    "content-pack.json": "sha256:...",
    "golden/a-maze-ing-builder.plan.json": "sha256:...",
    "cases.json": "sha256:..."
  },
  "manual_gates": {
    "fixture_truth": "approved",
    "child_wording": "approved",
    "household_safety": "approved",
    "coach_usability": "approved"
  }
}
```

A test recomputes every hash and fails on drift. An intentional change updates
the file, bumps `fixture_version`, and re-signs the manifest. A fixture edit
without a version bump is a test failure, not a silent update.

## 4. Fixture inventory

### 4.1 Inventory

A subset of `InventorySnapshot` with `source: fixture`. Missing keys mean zero.

| Part | Main / 45345 / 45401 | Purpose |
|---|---|---|
| 3001 | 50 / 0 / 0 | Main-only match; used by two requirements. |
| 3010 | 28 / 5 / 2 | All three tiers. |
| 3702 | 0 / 5 / 6 | Zero-main, two-tier draw. |
| 3703 | 0 / 0 / 6 | 45401-only. |
| 91405 | 3 / 2 / 0 | A-Maze-Ing base plate; partial-stock top-up case. |
| 92438 | 2 / 2 / 2 | 2:1 swap target. |
| 41539 | 3 / 2 / 0 | 4:1 swap target. |
| 2654 | 0 / 6 / 0 | Below-threshold seat; alternative-only. |
| 54821 | 0 / 5 / 0 | Source ball; below-threshold. |
| 100885 | 0 / 0 / 1 | Low count; shortage. |

The counts mirror the reviewed artifact at fixture creation, but the coach signs
the fixture snapshot. A test asserts the fixture shape and the manifest hash, not
that it equals the live 147-row artifact.

### 4.2 Profiles

| ID | Kind | Band(s) | Allergens | Purpose |
|---|---|---|---|---|
| `prof-sprout` | child | sprout | — | 3 turns, 2 choices, audio on, no tools. |
| `prof-builder-latex` | child | builder | latex | Allergen hide; 4 turns, 3 choices. |
| `prof-innovator` | child | innovator | — | 5 turns, 3 + open. |
| `prof-team-mixed` | team | sprout, builder | latex | Youngest band + allergen union. |

### 4.3 Household

| Record | Floor | Choking | Allergen | Tool | Image |
|---|---|---|---|---|---|
| `hh-cardboard-sheet` | sprout | no | — | none | null |
| `hh-straw` | builder | yes | — | scissors | null |
| `hh-foil` | builder | no | — | scissors | null |
| `hh-clay` | sprout | no | wheat | none | null |
| `hh-bottle-cap` | builder | yes | — | none | null |
| `hh-fabric-scrap` | sprout | no | — | none | `material_photo` |

The last record proves the only allowed image is `kind: material_photo`. A
household **recipe** is text only; a material photo shows the item, never a build
diagram. A test rejects `sketch`, `diagram`, `build_image`, or any other image
kind.

### 4.4 Edges

| Edge | Piece count | Purpose |
|---|---|---|
| `61332-function_preserving-01` | 1 | 1:1 swap. |
| `91405-function_preserving-01` | 2 | 2:1 swap. |
| `91405-function_preserving-02` | 4 | 4:1 swap. |
| `3001-function_preserving-01` | 2 | 2:1 with a different part. |
| `3001-function_preserving-03` | 1 | Constrained swap (overhang). |
| `3001-representation_only-01` | null | Label-only, unverified. |
| `3004-function_preserving-01` | 2 | Target part without an availability row. |
| `3010-function_preserving-01` | 2 | Counted, in-curriculum. |
| `3010-function_approximating-01` | 1 | Approximating, constrained. |

A test checks each fixture edge against the live artifact by `edge_id` and the
selected fields (`to_part_id`, `to_quantity`, `quantity_unit`, `relation`,
`constraint`). A live change requires a fixture update and a manifest bump.

## 5. Golden plans

### 5.1 A-Maze-Ing, Builder, path/maze

The build-backed reference seed. It carries:

- a main-inventory match (91405 base plate);
- a set 45345 match (3702 dark azure 1 × 8);
- a set 45401 match (3703 bright green 1 × 16);
- a 2:1 swap (92438) and a 4:1 swap (41539);
- a household token (bottle cap) with no image;
- a shortage variant (base plate stock 1);
- an `Extra` variant;
- a colour-critical variant;
- ordered steps with kit `placement: null` and primitive placements;
- a `symptom → cause → check` diagnostic;
- `source_step`, `substitution`, and `household_recipe` provenance;
- a pass at Build and an `after` pass at Builder.

The prototype’s `plan.json` may seed it, but the checked-in golden is
re-authored, uses the fixture inventory, and is coach-approved. The prototype
branch is not the source of truth.

### 5.2 A-Maze-Ing, Sprout

A 3-turn, 2-choice variant of the same body. It proves:

- the Sprout turn count and choice count;
- every step delivered; the UI agent paces disclosure;
- audio on by default;
- no tools, with coach pre-cut copy;
- the same plan facts rendered at Sprout.

### 5.3 Session 8 Team Model, Builder, story/role-play

The slide-backed plan. It proves:

- `evidence_tier: slide_backed`, `build_support: none`;
- no build steps, part identities, placement, verification, or rationale;
- page 22 drawing and page 23 requirements with `page_span`;
- a discussion prompt (the camera pattern) with no material, placement,
  verification, or safety;
- a `needs_review` slide hidden from the child and visible to the coach;
- one source-supported adaptation and the session rules;
- the child and coach views.

## 6. Cases

`cases.json` is a named list. Each case has `case_id`, `fixture`, `input`, and
`expect`.

| Case | Expected |
|---|---|
| `top-up-base` | Base plate stock 1; child sees “1 available + 1 swap”; segments `part 1` + `substitute 1`; `missing: 0`. |
| `shortage-coach` | No counted part, counted substitute, or household recipe; child is asked to see the coach; `missing` equals the requirement. |
| `swap-2to1` | 92438 chosen; 3 sets available; 2 sets allocated; 4 plates drawn; no coach confirmation. |
| `swap-4to1` | 41539 chosen; 1 set available; 1 missing; child sees the set shortfall. |
| `label-only-swap` | Cardboard base chosen; `stock_basis: unverified`; no number. |
| `colour-critical-refused` | Only a near-miss colour is recorded; `colour_unavailable`; no near-miss tile. |
| `colour-blind-any` | Non-critical requirement; any colour accepted with the note. |
| `household-text-only` | Recipe text only; `image: null` or `material_photo`; no build diagram. |
| `allergen-hidden` | Builder + latex + rubber band; candidate hidden; `allergen_blocked`. |
| `choking-hidden` | Sprout + straw; hidden; `band_blocked`. |
| `tool-hidden` | Sprout + foil; hidden; `tool_blocked`. |
| `representation-only` | Only representation-only options; no automatic default; ask coach. |
| `extra-idea` | `extra: true`, `child_extra` provenance, derived `Your idea:`, no source citation. |
| `backtrack` | Optional module conflicts; dropped; diagnostic; plan ships. |
| `page-merged-9-23` | p9/p23 indexed with `page_span`; p23 is requirements. |
| `rationale-quoted` | A Bag 7 quote with a `Source-stated` tag and page/step/span. |
| `rationale-absent` | Tan 2×8 / step-30 pin; “the guide does not say why”; no function-claim reason. |
| `free-text-matched` | A clear description maps to the pattern. |
| `free-text-ambiguous` | Coach pick; child sees the neutral path. |
| `free-text-novel` | Nearest pattern + `Extra`. |
| `team-profile` | Youngest band + allergen union. |
| `turns-sprout` | 3 turns, 2 choices. |
| `turns-builder` | 4 turns, 3 choices. |
| `turns-innovator` | 5 turns, 3 + open. |
| `legacy-1.0` … `legacy-1.3` | Read-only load, normalize, coach `legacy_content` note. |
| `text-off` | Zero calls, authored view, `usage: null`. |
| `text-timeout` | Authored fallback, `timeout` reason, no child error. |
| `text-budget` | Authored fallback, `budget_exceeded`. |
| `save-blocked` | Third item blocked by T-024; engine not called; draft in memory. |
| `save-failure` | Draft intact; WIP not incremented. |
| `resume-unchanged` | Same plan/version. |
| `resume-snapshot` | Same plan_id; version + 1. |
| `resume-content` | New plan_id; version 1. |
| `resume-choice` | New plan_id; version 1. |
| `t013-fingerprint` | Ranking/filtering outputs match the stored fingerprint. |

## 7. Test layers

| Layer | Runs | Covers |
|---|---|---|
| **Unit** | Default `pytest` | Resolver arithmetic/ranking/colour, page states, evidence surfacing, rationale, text-adapter allowlist/post-check, save payload, turn counts. |
| **Integration** | Default `pytest` | Both goldens, replay, legacy loading, zero model calls/vision, T-013 fingerprint, save/resume. |
| **End-to-end** | `pytest -m eval` | The existing acceptance harness, unchanged. |
| **Manual coach** | Release PR | Fixture truth, child wording/tone, household safety/allergen, coach usability. |

No new product CLI. The prototype (`prototype/t041-a-maze-ing-buildplan`) remains
the demo; the test harness is `pytest` plus the fixture directory.

## 8. Determinism and snapshots

- **Canonical JSON.** Plans and views are serialized with sorted keys and compact
  separators; each golden has a SHA-256 in `manifest.json`.
- **Replay.** Compose twice and assert byte-identical plans and views. Repeat
  with the inventory tier keys shuffled; the result must not change.
- **No clock, random, network, or model** in the default path. The engine has no
  provider or vision client.
- **Text generation.** `NullTextAdapter` raises if called; the default path
  asserts `usage is None`, no overlay, and an authored-equal view.
- **Vision.** A static import/client check asserts no vision dependency.
- **Legacy content.** Content packs 1.0–1.3 load read-only and normalize to the
  current schema; the plan records the legacy version and a coach
  `legacy_content` note. An unknown version fails `content_missing`. Legacy data
  is never rewritten.
- **T-013.** A stored fingerprint of ranking/filtering outputs for a fixed query
  set must match after the T-041 change.

## 9. Acceptance matrix

| Criterion | Fixture / case | Layer | Pass condition |
|---|---|---|---|
| Pattern mapping | `free-text-*` | U | Matched, ambiguous, and novel behave as specified; no model call. |
| Tier order | `a-maze-ing-builder`, `top-up-base` | I | Main → 45345 → 45401 → 45833, then Book 2-first substitutes, then household; no silent tier change. |
| No coach confirmation | `swap-2to1` | I | A swap is a child choice; no confirmation field or gate. |
| Shortage display | `shortage-coach` | I | Shortage only after original, substitute, and household options; child sees the coach ask. |
| Colour rule | `colour-critical-refused`, `colour-blind-any` | U | Critical refuses a near-miss; non-critical allows any colour with the note. |
| Placement validity | A-Maze-Ing golden, `backtrack` | U/I | Primitive placement exact; kit `null`; invalid assembly drops + diagnostic. |
| Provenance classes | A-Maze-Ing and Session 8 goldens | I | All four classes; child view has no coach-only field; coach has locators and badges. |
| `Extra` | `extra-idea` | I | `extra: true`, child provenance, derived label, no source citation. |
| Age variants | A-Maze-Ing Sprout/Builder + all renders | I | 3/4/5 turns; 2/3/3+open; 1/3/phase steps; audio; no tools at Sprout. |
| Turn limits | `turns-*` | U | Exactly 3/2, 4/3, 5/3+open. |
| Deterministic replay | Both goldens | I | Byte-identical on repeat and shuffled keys. |
| Zero vision | Static check | U/I | No vision client or import; no image-analysis call. |
| Zero model calls by default | `text-off` | I | No adapter constructed; `usage: null`; authored-equal view. |
| Legacy 1.0–1.3 | `legacy-*` | I | Read-only load, normalize, coach note; unknown fails `content_missing`. |
| No T-013 change | `t013-fingerprint` | I | Fingerprint matches. |
| Household text only | `household-text-only` | U/I | Recipe text; `image: null` or `material_photo`; no build diagram. |
| Save/WIP | `save-blocked`, `save-failure` | I | Blocked/failed save leaves the draft; no WIP in plan/draft/summary. |
| Text-adapter fallback | `text-timeout`, `text-budget` | U | Authored copy; stable reason; no child error. |
| Material set arithmetic | `swap-2to1`, `swap-4to1` | U/I | Sets = floor(stock / piece count); plates drawn; set shortfall. |
| Page units | `page-merged-9-23` | I | p9/p23 indexed with `page_span`; p23 requirements. |
| Rationale projection | `rationale-quoted`, `rationale-absent` | I | Quote with locator; absent copy; no availability claim. |
| Supported-fact coverage | All goldens | I | 100% of child facts have a surfaceable source; every requirement has a candidate or ask-coach; every build step has verification. |
| Child wording/tone | Coach gate | M | No score/rank; labels correct; reading load fits the band. |
| Household safety/allergen | Coach gate | M | Floors, choking, allergens, tools, supervision correct. |
| Coach usability | Coach gate | M | Offered/blocked, allocations, page status, tier visible; no swap confirmation. |
| Fixture truth | `manifest.json` | M | Coach signs the stock/profile/household values and the hashes. |

## 10. Manual coach gates

1. **Fixture truth.** The stock counts, profiles, and household records represent
   the intended club test conditions. The coach signs `manifest.json`.
2. **Child wording and tone.** The coach reads the child view for both goldens at
   Sprout, Builder, and Innovator. No score, rank, streak, or progress
   judgement; the labels and “Why?” copy are honest; the reading load fits.
3. **Household safety and allergens.** The coach verifies the material set,
   floors, choking sizes, allergens, tools, supervision, and cleanup.
4. **Coach usability.** The coach reads the coach view: offered and blocked
   candidates, allocations, page status, tier, and review badges are enough to
   help; no confirmation control exists.

A manual gate is signed in `manifest.json` with the fixture version. A content
change that affects a gate re-opens it.

## 11. Release threshold

T-041 is release-ready when:

- every automated row in §9 passes;
- the four coach gates are signed for the current `fixture_version`;
- every manifest hash matches;
- no `needs_review` or `candidate` claim appears in a child view;
- the default path makes zero model and zero vision calls;
- no unsourced build fact, requirement without a candidate or ask-coach reason,
  or build step without verification ships.

The existing foundation-wide release blockers (XLR rights, grades 2–5 teacher
corpus, internal-only session outline) remain outside T-041 and are unchanged.

## 12. What this does not decide

- The actual fixture values; the coach signs them when the files are created.
- The test code or the fixture files; the implementation ticket creates them.
- The UI and the WIP copy; T-024.
- The provider/model for optional text generation; #99 leaves that open.
- The child wording and tone; content plus the coach gate.
- The T-024 HTTP/auth/persistence implementation.
- Legacy data migration beyond read-only loading.

## 13. Handoff

- **#41 T-041 implementation** creates
  `tests/fixtures/t041-build-lab/` per this document, wires the unit and
  integration tests, and adds the manifest hash check.
- **#24 T-024** reuses the same fixtures for the save/WIP and UI tests.
- **#96** remains the throwaway prototype; the golden A-Maze-Ing plan is
  re-authored, not copied from the branch.
- **#154** remains open; the chunk-prose fix can land in parallel and does not
  change the fixture schema.
- **#158** and **#159** are resolved; the fixture edges carry `to_quantity` and
  the page units carry `page_span`.
