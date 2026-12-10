# T-041 Build Lab surface and engine boundary

- **Status:** Accepted surface contract. No code, data, or release state changed.
- **Date:** 2026-12-08
- **Ticket:** [#95 Define the Build Lab surface and engine boundary](https://github.com/tayo-boboa/boboalego/issues/95)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Engine decision:** [ADR-0016](../adr/0016-build-lab-surface.md)
- **Object contract:** [ADR-0015](../adr/0015-buildplan-object.md)
- **Depends on:** [activity patterns](t041-activity-patterns.md), [age bands](t041-age-bands.md), [kits and placement](t041-build-kits-placement.md), [household catalogue](t041-household-catalogue.md), [evidence and provenance](t041-evidence-provenance.md), [materials resolver](t041-materials-resolver.md)

## 1. Scope

This document defines the single Build Lab interaction contract:

- what the engine receives and returns;
- the session state machine and its transitions;
- the turn rules and preview timing;
- the draft value and resume behaviour;
- the action split between the engine and T-024;
- the public module, type, and function names;
- the child and coach view models;
- the T-024 boundary and non-jobs.

It defines no HTTP route, database table, UI component, or voice pipeline.

## 2. What is already fixed

| Contract | Fixed by |
|---|---|
| One immutable, versioned `BuildPlan`; `purpose` is a value | ADR-0015 |
| Eight game patterns, authored seeds, four-turn arc | #142 |
| Kits, primitives, placement, backtracking | #143 |
| Household record and tier 5 | #144 |
| Sprout/Builder/Innovator reading, choices, turns, tools, audio | #145 |
| Evidence classes, surfacing, child/coach labels, suppression | #93 |
| Resolver inputs, allocations, colour, reason codes | #94 |

This ticket adds the shell around them.

## 3. One surface, one plan type

The child's mental model is one place: “make a game.” The engine has one plan
object and one renderer family. `purpose` is `game` or `experiment`:

- a game has `rules[]` and a null `observation`;
- an experiment has a null `rules[]` and an `observation` object;
- both share requirements, candidates, steps, placement, verification,
  diagnostics, safety, provenance, and save.

A separate lab surface would duplicate the choice arc, material resolution,
evidence review, save path, and tests. A separate plan type would fork the schema
and force every consumer to branch. Experiments therefore join later as a
`purpose` value plus experiment patterns, not as a second surface.

## 4. Inputs

### 4.1 `BuildLabRequest`

```json
{
  "session_id": "ses-01-ada",
  "session_number": 1,
  "purpose": "game",
  "learner": {
    "kind": "child",
    "age_band": "builder",
    "allergens": []
  },
  "content": { "pack_id": "t041-build-lab", "version": "1.0.0" },
  "inventory": {
    "schema_version": "1.0",
    "snapshot_id": "curriculum-baseline-2026-12-07",
    "source": "curriculum_baseline",
    "tiers": {
      "main_inventory": {},
      "set_45345": {},
      "set_45401": {},
      "set_45833": {}
    }
  },
  "prior_draft": null
}
```

| Field | Type | Rules |
|---|---|---|
| `session_id` | string | Opaque; assigned by T-024. The engine copies it. |
| `session_number` | integer | 1–10. Required. |
| `purpose` | `game` \| `experiment` | Defaults to `game`. No experiment pattern exists yet. |
| `learner` | `LearnerProfile` | Child or team; see 4.2. |
| `content` | `ContentPackRef` | `pack_id` and `version`; the version enters `plan_id`. |
| `inventory` | `InventorySnapshot` | #94's shape. The snapshot is retained under its ID. |
| `prior_draft` | `BuildDraft` \| null | Resume when present. |

`seed_id` and free text are not request fields. Choosing a suggestion and
describing a game are actions, so both paths share one entry and one state
machine.

### 4.2 `LearnerProfile`

```json
{ "kind": "child", "age_band": "builder", "allergens": [] }
```

```json
{ "kind": "team", "age_bands": ["sprout", "builder"], "allergens": ["latex"] }
```

The engine normalizes to an **effective** band and allergen list:

| Kind | Effective `age_band` | Effective `allergens` |
|---|---|---|
| `child` | Its `age_band`. | Its `allergens`. |
| `team` | The youngest band in `age_bands`. | The union of `allergens`. |

The plan records the effective band, so its turn count, choice count, tool rules,
and default audio follow it. `render_child(plan, band)` can still render any band
for an individual child because the body is canonical. No `mixed` band is added.

Names, avatars, and profile persistence belong to T-024; the engine receives no
personal data beyond band and allergens.

### 4.3 `ContentPackRef`

`pack_id` names the pattern, seed, fragment, and prompt collection. `version` is
a string and is one of the `plan_id` hash inputs, so a content change creates a
new plan rather than a silent revision.

### 4.4 `InventorySnapshot`

#94's shape, unchanged. The engine reads it and never writes it. A club snapshot
may replace the curriculum baseline. Household stock is not in the snapshot.

## 5. Session state machine

### 5.1 `BuildLabSession`

```json
{
  "session_id": "ses-01-ada",
  "state": "shaping",
  "turn_index": 2,
  "turn_total": 4,
  "preview_after_turn": 2,
  "suggestions": [],
  "question": {
    "turn_index": 2,
    "slot": "choose_approach",
    "prompt": { "text": "Pick a path.", "speech": "Pick a path." },
    "choices": [
      { "id": "approach:loop", "label": { "text": "A loop", "speech": "A loop" } },
      { "id": "approach:zigzag", "label": { "text": "A zigzag", "speech": "A zigzag" } },
      { "id": "approach:spiral", "label": { "text": "A spiral", "speech": "A spiral" } }
    ],
    "open_slot": false
  },
  "choice_path": ["theme:rainforest"],
  "material_choices": [],
  "describe": null,
  "draft": { "draft_id": "draft-01", "plan_id": null, "plan_version": 0 },
  "plan": null,
  "diagnostics": []
}
```

| Field | Meaning |
|---|---|
| `state` | `suggesting`, `shaping`, `coach_needed`, or `ready`. |
| `turn_index` | 1-based current turn; 0 before the first question. |
| `turn_total` | Sprout 3, Builder 4, Innovator 5. |
| `preview_after_turn` | Content-pack value; default 2. |
| `suggestions` | Three seed suggestions; only in `suggesting`. |
| `question` | Exactly one question, or null. |
| `choice_path` | Ordered authored choice IDs. |
| `material_choices` | `requirement_id`, `candidate_id`, `part_id`. |
| `describe` | The last free-text result, for coach resolution. |
| `draft` | The serializable draft value; see §7. |
| `plan` | The current preview or final plan, or null. |
| `diagnostics` | Composition and resolver diagnostics. |

The session is frozen. Every transition returns a new value.

### 5.2 States

| State | Meaning | `plan` |
|---|---|---|
| `suggesting` | Three seeds are offered, plus “describe your own”. | null |
| `shaping` | One turn question at a time. | null until the preview turn, then a preview |
| `coach_needed` | Free text was ambiguous; the coach must pick. | null |
| `ready` | All turns are answered; the final plan exists. | final |

There is no `saved` state in the engine. Save is T-024's.

### 5.3 Transitions

| From | Action | To | Effect |
|---|---|---|---|
| `suggesting` | `ChooseSuggestion` | `shaping` | Seed selected; ask turn 1. |
| `suggesting` | `DescribeGame` → `matched` | `shaping` | Pattern and seed selected; ask turn 1. |
| `suggesting` | `DescribeGame` → `ambiguous` | `coach_needed` | Store candidate patterns; ask the coach. |
| `suggesting` | `DescribeGame` → `novel` | `shaping` | Nearest pattern as frame; child text becomes `Extra`; ask turn 1. |
| `coach_needed` | `ChooseSuggestion` | `shaping` | Coach picks a seed or pattern; ask turn 1. |
| `coach_needed` | `DescribeGame` | `coach_needed` or `shaping` | Retry with new text. |
| `shaping` | `AnswerTurn` | `shaping` or `ready` | Advance one turn; compose when the preview or final turn is reached. |
| `shaping` / `ready` | `SwapMaterial` | same | Recompose; no turn consumed; `plan_version + 1`. |
| `shaping` / `ready` | `ReviseTurn` | `shaping` | Truncate at that turn; recompose if past the preview turn. |
| `ready` | `AnswerTurn` | `invalid_action` | No turns remain. |
| `suggesting` / `coach_needed` | `SwapMaterial` or `ReviseTurn` | `invalid_action` | No plan exists. |
| any | `explain` (query) | same | No state change. |

### 5.4 Turn rules

| Band | Turns | Choices per turn |
|---|---|---|
| Sprout | 3 | 2 |
| Builder | 4 | 3 |
| Innovator | 5 | 3 authored + 1 open slot |

- One question per transition. The engine never returns two questions.
- The engine reads the pattern's `turn_slots[]` and the band's counts. A pack
  whose slots cannot supply the band's turn count, or whose choice set is outside
  the count, fails with `content_invalid` at load.
- The authored-choice count stays two or three at every band. The Innovator open
  slot is not an authored choice; it routes to `Extra`.
- A turn answer must be a choice ID from the current question, or open-slot text
  where the band allows it. Anything else is `invalid_action`.
- A material swap is not a turn. It composes again but leaves `turn_index` alone.
- The engine does not ask more than `turn_total`. The final answer sets `ready`
  and always returns the final plan.

The four-turn arc is #142's: notice, choose, make it yours, test/share. The
content pack maps the band's slot list: a three-turn band may drop or merge the
notice turn, but the **test/share turn is present at every band**. Builder uses
four slots; Innovator uses five. The fifth slot and the exact slot content are
authored in the content pack; this ticket adds no turn.

### 5.5 Preview timing

`preview_after_turn` is a content-pack value per pattern, default 2.

- Before that turn, `plan` is null.
- At and after it, `plan` is a preview. Every later answer recomposes it.
- The last answer always returns the final plan.
- A swap is valid only when `plan` is non-null.
- `preview_after_turn` must be at least 1 and less than `turn_total` at every
  band that can reach the pattern. Otherwise the pack fails `content_invalid`.

The default puts the preview before the “make it yours” turn, so the child can
see and change materials before the final test.

### 5.6 Free-text mapping

`DescribeGame(text)` runs a local weighted mapper. It makes no model call and no
embedding lookup. Words are normalised and singularised, a multi-word phrase
outweighs a single word, and a pattern scores from both its `synonyms` and the
`keywords` of its compositions. The top pattern's `score` is its share of the
positive evidence, so a weak or tied match cannot win by one generic word.

```json
{
  "status": "matched",
  "pattern_id": "balance_tower",
  "seed_id": "seed-rescue-lift-session-5",
  "score": 0.8,
  "matches": [
    {
      "pattern_id": "balance_tower",
      "title": "Rescue Lift",
      "score": 8.0,
      "matched": ["broken", "car", "object", "lift"]
    },
    {
      "pattern_id": "target_aim",
      "title": "Crane Lever",
      "score": 2.0,
      "matched": ["lift"]
    }
  ],
  "coach_question": null,
  "nearest_pattern_id": "balance_tower"
}
```

| Status | Behaviour |
|---|---|
| `matched` | Use `pattern_id` and `seed_id`; start turn 1. |
| `ambiguous` | Enter `coach_needed`; the coach picks from `matches[]` using `coach_question`. |
| `novel` | Use `nearest_pattern_id` as the frame; record the child text as a `child_extra` `ExtendIdea`. |

For `novel`, the engine also consults the corpus index in `capabilities.py`.
The index covers every authored supplement build and gives each build one
reviewed capability profile drawn from a finite function vocabulary (`lift`,
`hold`, `route`, `spin`, `ride`, `roll`, `aim`, `launch`, `pass`, `support`,
`gear`, `pulley`, `sense`). Ranking is capability first, then availability, then
text overlap. The closest build that maps to an existing composition becomes the
frame; `describe` adds `nearest_build_id`, `nearest_build_title`, and
`nearest_build_score` for the coach. A build needs capability evidence or
meaningful text overlap before it is used. It also needs its part rows and at
least half of those parts available after substitutions; an incomplete build is
skipped in favour of the next eligible build. A named build that is short of
parts falls back to a similar build, and the child's wording is kept as an
extra. The substitute check sums every inventory tier, so Book 2 stock counts
both for a direct design and for a substitute, and a substitute is measured in
whole sets against the required quantity. In the plan, a requirement takes the
original part's counted stock first, tops up from counted substitutes (Book 2
stock first), then a household recipe, and only then reports a shortage and asks
the coach. A small set of reviewed build phrases — for example `spot who` for
Detecting Motion — also counts as evidence. These are build-level aliases, not a
general synonym table.

`describe` also returns a `ranking` list from the same grounded segment finder.
Each entry carries the build ID and title, its effective score (including family
boost), the grounded page window, the capabilities that build actually offers,
and the grounded steps with their stable step IDs. The top entry normally
matches the chosen seed; the rest are component context for the UI reasoning
agent, so it can see how another build would use the request rather than
inventing a plan.

```json
{
  "ranking": [
    {
      "build_id": "levers",
      "title": "Crane Lever",
      "score": 0.779,
      "pages": [6, 7, 8, 9, 10],
      "matched_capabilities": ["lift"],
      "steps": [
        {
          "step_id": "levers#p006-step",
          "instruction": "Turn each short Technic beam ...",
          "verification": "Both uprights are parallel ..."
        }
      ]
    }
  ]
}
```

When the text names a build that has no authored composition, the engine uses
that build's own **build case**: the `build_case` pattern wraps the source pages
and part rows in the normal four-turn shape and uses the final source
verification as the test. This is how a named build such as **Classic Carousel**
becomes playable without a hand-written composition. If no build is close, the
generic frame fallback remains.

A guide can also have prose piece lists but no reviewed part rows. That
extraction is staged in `data/ontology/supplement-build-parts-provisional.json`.
Its rows are now `review_state=reviewed` and `approval_state=approved` after the
owner sign-off, while the original confidence bands remain visible. The Build Lab
loader merges those rows so the build case can play, but they never enter the
reviewed parts artifact or the publication manifest. **Animal Alarm** is the
first build in this lane: 23 requirements, all satisfied by stock.

The Book 1 tree uses the BIOGLOW set 45833 itself. Its Book 2 inventory lists
element IDs, but stock and part rows are keyed by design ID. The crosswalk at
`data/ontology/book2-element-crosswalk.json` resolves those element IDs against
the public Brickset catalogue (274 of 277; 169 designs). The default curriculum
snapshot folds that roll-up into its `set_45833` tier and nets out the
`main_inventory` overlap, so the same physical set is counted once. Book 1's
prose labels were transcribed against the same crosswalk into reviewed rows. The
tree therefore plays on the default snapshot, and every build's
substitute check can draw on Book 2 stock; `inventory_from_book2()` remains
available for callers that want the set on its own. The crosswalk is approved,
so the snapshot no longer lists `set_45833` in `unreviewed_tiers`.

The fallback order is therefore:

1. an authored composition selected by the synonyms/keywords;
2. a named build case when the text names an authored build with no composition;
3. the closest composition-backed build from the corpus ranker;
4. the generic frame with the child text as an extra.

`mapping_threshold` and the per-pattern `synonyms` are content-pack fields. The
default pack declares `0.6`: the winner must hold at least 60% of the matched
evidence, otherwise the result is `ambiguous` and names the top two games. A
content pack must declare a threshold; the engine applies no hidden default in
production. New compositions contribute their keywords automatically, so the
synonym list only needs the generic words.

## 6. Actions

### 6.1 Engine actions

| Action | Payload | Semantics |
|---|---|---|
| `ChooseSuggestion` | `seed_id` or `pattern_id` | Resolve a suggestion or a coach choice. |
| `DescribeGame` | `text` | Map free text; see §5.6. |
| `AnswerTurn` | `choice_id` or `open_text` | Answer the current question. |
| `SwapMaterial` | `requirement_id`, `candidate_id` | Replace a material; no coach confirmation. |
| `ReviseTurn` | `turn_index` | Truncate and re-ask that turn. |

### 6.2 Queries

`explain(plan, subject_id, audience)` is not an action. It reads the plan's
provenance and returns an `Explanation`. It changes no state.

### 6.3 T-024 actions

| Action | Why T-024 owns it |
|---|---|
| Mark a step done | Progress is per child and per attempt, not plan content. |
| Save | Persistence and the WIP limit are T-024's. |
| Resume | T-024 stores the draft and passes it as `prior_draft`. |
| Coach picks after `coach_needed` | T-024 routes the coach choice back as `ChooseSuggestion`. |

`mark_step_done` never mutates the plan. T-024 merges progress into the rendered
step list.

## 7. `BuildDraft`

```json
{
  "draft_id": "draft-01",
  "session_number": 1,
  "purpose": "game",
  "pattern_id": "path_maze",
  "seed_id": "seed-path-maze-a-maze-ing",
  "age_band": "builder",
  "choice_path": ["theme:rainforest", "approach:loop", "materials:default", "test:run"],
  "material_choices": [
    { "requirement_id": "req-token", "candidate_id": "cand-token", "part_id": "2654" }
  ],
  "plan_id": "sha256:...",
  "plan_version": 1,
  "plan_hash": "sha256:...",
  "content_version": "1.0.0",
  "inventory_snapshot_id": "curriculum-baseline-2026-12-07"
}
```

- `draft_id` is assigned by T-024. The engine accepts `null` before the first
  save and copies it through.
- `plan_hash` is the canonical JSON hash of the plan body, using #93's
  canonicalization. It lets a resume detect a body change without storing the
  plan twice.
- Before the first preview, `plan_id` is null, `plan_version` is 0, and
  `plan_hash` is null.
- No timestamps, names, UI state, save state, or WIP count.
- T-024 owns storage and mutation. The engine reads a draft and returns a new
  value.

## 8. Resume and drift

`start_session` with `prior_draft` skips `suggesting` and resumes at the next
unanswered turn, or at `ready` when every turn is answered. It recomposes from the
draft's inputs and then compares. The request's inventory snapshot is
authoritative; a mismatch with the draft's `inventory_snapshot_id` is the
snapshot change.

| Change since save | Result |
|---|---|
| Nothing | Same `plan_id` and `plan_version`; the recomposed `plan_hash` matches. |
| Inventory snapshot changed | Same `plan_id`; `plan_version + 1`; `inventory_changed` diagnostic. |
| Content version changed | New `plan_id` (it is a hash input); `plan_version: 1`; `content_changed` diagnostic. |
| Choice path changed | New `plan_id`; `plan_version: 1`. |
| Snapshot missing | `inventory_missing`; no plan. |
| Pack or seed missing | `stale_draft` or `content_missing`; no plan. |

A missing `plan_hash` on an older draft is treated as a changed body:
recompose and increment.

`plan_id` keeps ADR-0015's hash inputs:
`session_number`, `activity_pattern_id`, `age_band`, `choice_path`, and
`content_version`. The inventory snapshot is not in the hash. A stock change
moves the version, not the plan's identity; a content or choice change creates a
new plan.

The old plan is never mutated. T-024 may keep it in history.

## 9. Public surface

```text
src/bioglow/build_lab/
  __init__.py     # public exports
  types.py        # request, session, draft, actions, errors
  session.py      # start_session, apply_action, revise
  compose.py      # compose_plan
  view.py         # render_child, render_coach
  explain.py      # explain
```

| Public name | Signature |
|---|---|
| `start_session` | `BuildLabRequest -> BuildLabSession` |
| `apply_action` | `(BuildLabSession, BuildLabAction) -> BuildLabSession` |
| `compose_plan` | `BuildLabSession -> BuildPlan` |
| `render_child` | `(BuildPlan, AgeBand) -> ChildView` |
| `render_coach` | `BuildPlan -> CoachView` |
| `explain` | `(BuildPlan, subject_id, audience) -> Explanation` |

Actions are a closed union: `ChooseSuggestion`, `DescribeGame`, `AnswerTurn`,
`SwapMaterial`, `ReviseTurn`.

`BuildLabError` carries `code`, `message`, and an optional `subject_id`.

| Code | Meaning |
|---|---|
| `invalid_action` | The action is not allowed in the current state. |
| `unknown_seed` | The seed is not in the content pack. |
| `unsupported_band` | The band is not in the content pack. |
| `content_missing` | The pack, pattern, or fragment is absent. |
| `content_invalid` | The pack violates turn, choice, or preview rules. |
| `stale_draft` | The draft cannot be resolved against the current pack. |
| `inventory_missing` | The snapshot is absent or unreadable. |

The child never sees a code. T-024 renders a neutral or coach message.

`src/bioglow/co_creation.py` is T-024's adapter. It imports the façade and owns
HTTP, persistence, save, and WIP. It is not the engine.

## 10. Views

### 10.1 `ChildView`

```json
{
  "summary": {
    "plan_id": "sha256:...",
    "plan_version": 1,
    "title": { "text": "Rainforest Rescue Maze", "speech": "Rainforest Rescue Maze" },
    "summary": { "text": "Guide a rescuer to the animal.", "speech": "Guide a rescuer to the animal." },
    "purpose": "game",
    "age_band": "builder"
  },
  "turn": {
    "index": 3,
    "total": 4,
    "prompt": { "text": "Change one thing.", "speech": "Change one thing." },
    "choices": [
      { "id": "materials:default", "label": { "text": "Keep it", "speech": "Keep it" }, "extra": false }
    ],
    "open_slot": false
  },
  "requirements": [
    {
      "requirement_id": "req-maze-wall",
      "label": { "text": "2× blue 1×8", "speech": "two blue one by eight beams" },
      "quantity": 2,
      "color": "blue",
      "color_critical": false,
      "chosen_candidate_id": "cand-maze-wall",
      "alternatives": [],
      "draw_line": { "text": "2 available", "speech": "two available" },
      "ask_coach": null
    }
  ],
  "steps": [
    {
      "step_id": "step-1",
      "order": 1,
      "phase": "base",
      "instruction": { "text": "Lay the two beams.", "speech": "Lay the two beams." },
      "verification": { "text": "Both sit flush.", "speech": "Both sit flush." },
      "images": ["data/media/..."],
      "placement_text": null,
      "extra": false
    }
  ],
  "step_window": { "shown": 9, "total": 9 },
  "safety": [
    { "icon": "hand", "text": { "text": "Ask a coach to cut.", "speech": "Ask a coach to cut." } }
  ],
  "extras": [],
  "audio": { "default_on": false }
}
```

- Every child-facing string is a `SpokenString` `{text, speech}`. There is no
  audio-only content.
- `turn` is null in `ready`.
- `steps` carries every step for every band. The interactive UI agent decides
  pacing and progressive disclosure; the engine never drops a step.
  `step_window` is retained for compatibility and always equals `total`.
- `audio.default_on` is true only at Sprout. The toggle is per profile and lives
  in T-024.
- `ChildView` has no locator, hash, review state, badge, resolution, suppressed
  claim, or source tension. The type cannot carry them.

### 10.2 `CoachView`

```json
{
  "summary": { "plan_id": "sha256:...", "plan_version": 1, "age_band": "builder" },
  "draft": { "draft_id": "draft-01", "choice_path": ["..."] },
  "requirements": [
    {
      "requirement_id": "req-maze-wall",
      "role": "path_wall",
      "part_id": "3702",
      "part_name": "Technic Brick 1 x 8",
      "quantity": 2,
      "color": "dark_azure",
      "color_critical": false,
      "color_source": "requirement",
      "chosen": { "candidate_id": "cand-maze-wall", "tier": "set_45345", "kind": "part" },
      "allocation": [{ "stock_tier": "set_45345", "quantity": 2 }],
      "offered": [
        { "candidate_id": "cand-maze-wall", "relation": null, "stock_basis": "counted", "stock_tier": "set_45345", "constraint": null }
      ],
      "blocked": [],
      "reason_code": null
    }
  ],
  "steps": [
    {
      "step_id": "step-1",
      "provenance": [],
      "source_pages": [1],
      "placement": null,
      "verification": {},
      "safety": null
    }
  ],
  "review": {
    "resolutions": [],
    "suppressed_claims": [],
    "source_tensions": [],
    "badges": []
  },
  "diagnostics": []
}
```

The coach view is read-only. It has no confirm, approve, or override control; the
map removed the swap gate.

### 10.3 `Explanation`

```json
{
  "subject_id": "step-1",
  "audience": "child",
  "class": "source_step",
  "phrase": "From the Build Guide.",
  "sentence": "This step comes from the maze guide.",
  "reference": "Build guide, page 10."
}
```

The child answer has no locator, hash, or review state. The coach answer adds
`locator` and `badge` (`Reviewed`, `Cleared`, `Coach only`, `Extra`). `explain`
changes no session.

## 11. T-024 boundary

| Concern | Engine | T-024 |
|---|---|---|
| HTTP routes | No | Yes |
| Auth and PIN | No | Yes |
| Learner and team profiles | Reads a value | Stores and edits |
| Draft storage and WIP | Returns a value | Owns store, limit, save |
| Step progress | No | Yes |
| UI and navigation | Returns view models | Renders |
| Audio playback | Returns speech strings | Plays and remembers the toggle |
| Coach resolution after `coach_needed` | Returns the question and candidates | Routes the coach choice back |
| Persistence | No | Yes |
| Text generation adapter | No (separate, optional) | No |
| Model calls in the engine | None | None |

The engine has no clock, random source, network, database, filesystem write, or
model call. A request is reproducible from its inputs and content version.

## 12. Determinism and caching

Given the same request, content version, snapshot, choice path, and material
choices, the engine returns the same session, plan, views, and explanations.

If a cache is used, the key is:

```text
(session_number, effective_age_band, content_version, inventory_snapshot_id,
 pattern_id, seed_id, choice_path, material_choices, preview_or_final)
```

Caching is an implementation option, not part of the contract. A cache hit must
be byte-identical to a fresh composition.

## 13. Worked sequence

Builder, session 1, A-Maze-Ing:

1. `start_session(request)` → `suggesting`, three suggestions.
2. `ChooseSuggestion("seed-path-maze-a-maze-ing")` → `shaping`, turn 1: theme.
3. `AnswerTurn("theme:rainforest")` → turn 2: approach.
4. `AnswerTurn("approach:loop")` → preview plan; turn 3: make it yours.
5. `SwapMaterial("req-token", "cand-token-bottle-cap")` → recompose; still turn
   3; no coach confirmation.
6. `AnswerTurn("materials:default")` → turn 4: test.
7. `AnswerTurn("test:run")` → `ready`, final plan.
8. `render_child(plan, "builder")` and `render_coach(plan)`.

If step 4's preview shows a shortfall, the child sees the shortfall and the
alternatives, and the swap in step 5 is the child's choice.

## 14. Invariants

1. The engine is pure: no I/O, clock, random, model, or vision.
2. `apply_action` never mutates the input session.
3. One question at a time; two or three authored choices; three, four, or five
   turns by band.
4. A material swap consumes no turn and needs no coach confirmation.
5. A revision truncates later choices; a material choice survives only when its
   requirement and part still exist.
6. A preview plan exists before the materials turn, and the final plan exists at
   `ready`.
7. A team uses the youngest band and the union of allergens; no `mixed` band.
8. `ChildView` contains no coach-only field.
9. `explain` changes no state.
10. Resume keeps the plan identity and version when the body is unchanged, bumps
    the version on a snapshot change, and creates a new plan on a content or
    choice change.
11. No progress, save, WIP, or UI state lives in the plan, session, or draft.
12. Free-text mapping makes no model call.
13. Every child-facing string in `ChildView` has a spoken form.
14. The plan is composed from the content pack, the inventory snapshot, the
    learner constraints, the choice path, and the material choices alone.

## 15. What this does not decide

- HTTP routes, auth, profile storage, draft storage, WIP, save, and UI (T-024).
- Voice and TTS playback (T-022).
- The exact prompt wording, theme frame, turn slot content, and seed catalogue
  beyond A-Maze-Ing.
- The `mapping_threshold` value and the synonym keyword set; those are content
  fields with a test fixture at `0.6`.
- The A-Maze-Ing sample ([#96](https://github.com/tayo-boboa/boboalego/issues/96)).
- The acceptance matrix and concrete fixtures ([#101](https://github.com/tayo-boboa/boboalego/issues/101)).
- The optional text-generation adapter ([#99](https://github.com/tayo-boboa/boboalego/issues/99)).
- Experiment patterns; `purpose: experiment` has no pattern yet.
- The cache implementation.

## 16. Acceptance implications

#101 must assert at least:

- every state transition in §5.3, including the invalid ones;
- Sprout 3 turns / 2 choices, Builder 4 / 3, Innovator 5 / 3 + open;
- a preview exists after `preview_after_turn` and the final plan at `ready`;
- a swap does not advance the turn and needs no coach confirmation;
- a revision truncates later choices and keeps only surviving material choices;
- a team resolves to the youngest band and the union of allergens;
- `matched`, `ambiguous`, and `novel` free text;
- `ChildView` and `CoachView` are separate types and the child view leaks no
  coach-only field;
- `explain` returns child and coach variants and changes no state;
- resume does nothing on an unchanged draft, bumps on a snapshot change, and
  creates a new plan on a content or choice change;
- the same inputs replay to the same session, plan, and views;
- no model call, network call, clock, or random source is used;
- no progress or save state appears in the plan or draft.
