# T-041 save and WIP handoff

- **Status:** Accepted handoff contract. Persistence remains T-024's.
- **Date:** 2026-12-08
- **Ticket:** [#100 Define the T-024 save/WIP handoff contract](https://github.com/tayo-boboa/boboalego/issues/100)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Engine contract:** [ADR-0016](../adr/0016-build-lab-surface.md)
- **Object contract:** [ADR-0015](../adr/0015-buildplan-object.md)
- **Depends on:** [Build Lab surface](t041-build-lab-surface.md), [text-generation adapter](t041-text-generation-adapter.md), [evidence and provenance](t041-evidence-provenance.md)

## 1. Scope

This document defines what the engine hands to T-024 at save time, what T-024
persists, what is recomputed, the save sequence, the WIP block, resume, and how a
saved `Extra` keeps its label and citations.

It defines no database table, HTTP route, UI, or WIP copy.

## 2. Baseline

- The engine is a pure reducer. It has no `saved` state and no WIP field.
- `BuildPlan` is immutable and versioned.
- `BuildDraft` is an engine-defined, time-free value.
- T-024 owns HTTP, auth, profiles, persistence, WIP, UI, and step progress.
- T-024's existing rule blocks a third saved item.
- The optional text-generation overlay and usage are a sidecar, not part of the
  plan body.

## 3. Save payload

### 3.1 `build_save_payload`

```text
build_save_payload(session) -> SavePayload
```

- Pure. It writes nothing.
- Allowed only when `session.state == ready` and `session.plan` is non-null.
  Otherwise it raises `BuildLabError("invalid_action")`.
- It never checks WIP and never saves.

### 3.2 `SavePayload`

```json
{
  "plan": { "schema_version": "1.0", "plan_id": "sha256:...", "plan_version": 3 },
  "draft": { "draft_id": "draft-01", "choice_path": ["..."], "plan_hash": "sha256:..." },
  "summary": {
    "plan_id": "sha256:...",
    "plan_version": 3,
    "plan_hash": "sha256:...",
    "title": "Rainforest Rescue Maze",
    "purpose": "game",
    "age_band": "builder",
    "session_number": 1,
    "content_version": "1.0.0",
    "inventory_snapshot_id": "curriculum-baseline-2026-12-07",
    "requirement_count": 9,
    "step_count": 13,
    "chosen_material_count": 7,
    "extra_count": 1,
    "shortage_count": 0,
    "ask_coach_count": 0
  },
  "text_generation": null
}
```

| Field | Meaning |
|---|---|
| `plan` | The immutable plan snapshot: title, session, age band, requirements, candidates, steps, provenance, `Extra`, safety, allocations, review. |
| `draft` | The choice/material identity and resume record from #95. |
| `summary` | A derived, list-friendly card. |
| `text_generation` | Optional `{ overlay, usage }` from #99; null when off. |

The ticket's list is split, not duplicated:

| Data | Lives in |
|---|---|
| Title, session, age band, materials, candidates, provenance, `Extra` flags | `plan` |
| Choice path, material choices, `plan_id`, `plan_version`, `plan_hash`, content version, snapshot ID | `draft` |
| List card counts | `summary` |
| Adapted wording and model usage | `text_generation` |

### 3.3 `SaveSummary`

`summary` is derived from the plan and the draft. It is not the source of truth.
T-024 may persist it as a saved-list cache; a test must assert it matches the
plan. It carries no child name, no WIP count, no cost, and no progress.

Counts:

- `requirement_count`: material requirements.
- `chosen_material_count`: requirements with a chosen candidate.
- `step_count`: ordered build/activity steps.
- `extra_count`: `extend[]` entries with `extra: true`.
- `shortage_count`: requirements with `missing > 0`.
- `ask_coach_count`: requirements or steps with an ask-coach reason.

## 4. Persisted vs recomputed

| Data | T-024 persists | Recomputed |
|---|---|---|
| `plan` | Yes, as an immutable snapshot. | The saved plan is the snapshot; it is not silently recomposed on load. |
| `draft` | Yes. | No; it is the choice record. |
| `summary` | Optional list cache. | Yes, from the plan; a test asserts equality. |
| `text_generation` | Yes when generation was on. | No; it records the provider/model/cost history. |
| `ChildView`, `CoachView` | No. | Yes, on every render. |
| Speech strings | No. | Yes, from the rendered text. |
| Session state, question, suggestions | No. | Yes, from the draft via `start_session(prior_draft)`. |
| WIP count | Yes, T-024. | No. |
| Step progress / marked steps | Yes, T-024. | No. |
| Child/profile reference | Yes, T-024. | No. |
| Timestamps, save state, draft ID | Yes, T-024. | No. |

The `BuildDraft` never carries timestamps, names, UI state, save state, or WIP
count.

## 5. Save sequence

1. The child reaches `ready`; the final plan exists.
2. T-024 checks its saved-item count. The existing WIP rule blocks a third item.
3. **If blocked:** T-024 shows the WIP message, does **not** call
   `build_save_payload`, and keeps the in-memory draft. The engine is not
   involved; the plan does not change. The child can finish or remove another
   item, or ask the coach.
4. **If allowed:** T-024 calls `build_save_payload(session)`.
5. T-024 stores the plan, draft, summary, optional text-generation sidecar, and
   its own metadata in one transaction.
6. On commit, T-024 marks the item saved and updates the WIP count.
7. On a storage failure, T-024 rolls back, keeps the draft, does not increment
   WIP, and lets the child retry. The plan and draft are unchanged.

The engine never sees `saved`, a WIP count, or a storage error. It has no save
action and no WIP error code.

## 6. Resume and change after save

T-024 loads the saved plan and draft and calls:

```text
start_session(request with prior_draft=draft, inventory=current)
```

#95's drift rules apply:

| Change since save | Result |
|---|---|
| Nothing | Same `plan_id` and `plan_version`; the stored plan can be reused. |
| Inventory snapshot changed | Same `plan_id`; `plan_version + 1`; `inventory_changed`. |
| Content version changed | New `plan_id`; version 1; `content_changed`. |
| Choice path changed | New `plan_id`; version 1. |
| Snapshot missing | `inventory_missing`; no plan. |

- A saved item is never overwritten silently.
- T-024 decides whether a changed plan is a **new saved item** or a **new
  version of the existing item**, subject to WIP.
- WIP counts items, not versions. T-024 may keep old versions as history.
- The engine returns a new `SavePayload`; T-024 persists it. The old plan is
  unchanged.

## 7. `Extra` label and citations

A saved `Extra` is an `ExtendIdea` in `plan.extend[]`:

```json
{
  "extra": true,
  "provenance": [
    {
      "class": "child_extra",
      "plan_id": "sha256:...",
      "draft_id": "draft-01",
      "created_by": "child"
    }
  ],
  "applies_to_step_id": "step-3",
  "replaces": false,
  "text": "Add a tunnel."
}
```

- The `Your idea:` label is derived from `extra: true`; no label string is
  stored.
- The Extra has no source citation. It is a child idea, not a source fact.
- The source step it modifies keeps its own `source_step` provenance and
  citations.
- If the Extra needs a material, it adds a requirement and candidate with
  `child_extra` provenance; the sourced requirement and step stay.
- The coach sees `Extra` plus the modified step; the child sees `Your idea:`.
- `SaveSummary.extra_count` counts `extra: true`.

## 8. Why there is no separate lab draft

One `BuildPlan` and one `BuildDraft` serve games and experiments. `purpose` is a
value, not a type:

- one save path;
- one WIP rule;
- one resume path;
- one provenance and resolver contract;
- one test surface.

A separate lab draft would duplicate the schema, resolver, evidence, save, WIP,
and tests, and would force T-024 to branch every list and every route for no
child-visible gain. Experiments join as a `purpose` value with no migration.

## 9. Invariants

1. Save is T-024's; the engine has no save action, saved state, or WIP field.
2. `build_save_payload` is pure and allowed only at `ready`.
3. The plan is persisted as an immutable snapshot; the draft is the resume
   identity.
4. Views, speech, and session state are recomputed, not persisted.
5. WIP count and progress are T-024's; they never enter the plan, draft, or
   summary.
6. A blocked third item leaves the draft in memory; no save, no plan change.
7. A resume follows #95's drift rules; a saved item is not overwritten silently.
8. An `Extra` label is derived; the Extra has no source citation; the modified
   source step keeps its provenance.
9. One plan and one draft type; `purpose` is a value.
10. A save failure leaves the draft intact and does not increment WIP.

## 10. What this does not decide

- The storage schema, database, or migration.
- The HTTP route, auth, or child/team profile storage.
- The WIP copy and UI.
- The exact transaction implementation.
- The text-generation provider or model.
- The acceptance fixtures ([#101](https://github.com/tayo-boboa/boboalego/issues/101)).
- The A-Maze-Ing sample ([#96](https://github.com/tayo-boboa/boboalego/issues/96)).

## 11. Acceptance implications

#101 must assert at least:

- `build_save_payload` returns plan, draft, summary, and the optional
  text-generation sidecar on a ready session;
- a non-ready session raises `invalid_action`;
- the summary matches the plan;
- a blocked third item leaves the draft in memory and does not call the engine;
- a save failure leaves the draft intact and does not increment WIP;
- an unchanged resume reuses the plan and version;
- a snapshot change bumps the version; a content or choice change creates a new
  plan;
- a saved item is not overwritten silently;
- an `Extra` keeps `extra: true`, its `child_extra` provenance, and the
  `applies_to_step_id`; the label is derived and the source step keeps its
  citation;
- no WIP count or progress appears in the plan, draft, or summary;
- one plan and one draft type serve game and experiment.
