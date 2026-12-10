# T-041 tiered materials resolver

- **Status:** Accepted resolver contract. No code, registry, ontology, or release state changed.
- **Date:** 2026-12-08
- **Ticket:** [#94 Define the tiered materials resolver](https://github.com/tayo-boboa/boboalego/issues/94)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](https://github.com/tayo-boboa/boboalego/blob/main/docs/adr/0015-buildplan-object.md)
- **Depends on:** [kits and placement](t041-build-kits-placement.md), [household catalogue](t041-household-catalogue.md), [age bands](t041-age-bands.md), [evidence and provenance](t041-evidence-provenance.md)

## 1. Scope

This document defines how one material requirement resolves to a club part, a
set part, a supplement substitute, or a household recipe. It covers:

- the resolver's inputs and output;
- the supply model and the allocation record;
- tier order and the top-up chain;
- eligibility gates, ranking, and the default candidate;
- the colour rule;
- shortage behaviour and the child's labels;
- the child view, the coach view, and what is logged;
- the stable no-match reason codes;
- the fixture policy.

It changes no registry, ontology, page, part, edge, or chunk record. The
requirement and candidate shapes stay ADR-0015's; this ticket adds resolver
fields and semantics.

## 2. Evidence baseline

Measured on the current artifacts:

| Fact | Value |
|---|---|
| Availability rows | 147: 58 main inventory, 74 set 45345, 98 set 45401 |
| Substitute edges | 127: 38 `in_curriculum`, 89 `replacement` |
| Edge relations | 59 `function_preserving`, 38 `function_approximating`, 30 `representation_only` |
| Edges with a `to_part_id` | 82; 45 are label-only |
| Edges with a piece count | 82 (`to_quantity`); 45 label-only have null |
| Edges whose `to_part_id` has an availability row | 38 of 82 |
| Edge confidence | 127 `B`; no A or C edges |
| Edges with a `constraints` string | 41 |
| Build part rows | 1,185, all reviewed and approved; `candidate_colour` is the only colour field |

Four facts drive the design:

1. **Availability is colour-blind.** Rows count design IDs. No artifact stores a
   quantity per colour.
2. **Most substitutes have no count.** 45 edges name only a label. Of the 82
   with a target design ID, only 38 target a part with an availability row.
3. **`supplement` is not a bin.** A substitute edge points at a part that may
   live in the club, in set 45345, in set 45401, or in none of them.
4. **`representation_only` never has a design ID.** All 30 such edges are
   label-only.

## 3. Inputs and output

### 3.1 The resolver function

```text
resolve(requirements, inventory, child_context, choices)
  -> { candidates, allocations, resolutions, diagnostics }
```

| Input | Meaning |
|---|---|
| `requirements` | `Requirement[]` in build order. |
| `inventory` | `InventorySnapshot`: per-tier quantities of design IDs. |
| `child_context` | `{ age_band, allergens[] }`. |
| `choices` | Ordered child choices, one optional chosen candidate per requirement. |

The resolver is **pure**. It does not mutate the snapshot, the requirements, or
the choices, and it makes no model call.

The returned `candidates`, `allocations`, and `resolutions` are copied into the
plan by composition. `diagnostics` join the plan's diagnostic list.

### 3.2 `InventorySnapshot`

```json
{
  "schema_version": "1.0",
  "snapshot_id": "curriculum-baseline-2026-12-07",
  "source": "curriculum_baseline",
  "tiers": {
    "main_inventory": { "3010": 28, "91405": 3 },
    "set_45345": { "3010": 5, "3702": 5 },
    "set_45401": { "3010": 2, "3702": 6 }
  }
}
```

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | string | Snapshot schema. Starts at `1.0`. |
| `snapshot_id` | string | Stable identifier, stored on the plan. |
| `source` | `curriculum_baseline` \| `club_stock` \| `book2_crosswalk` \| `fixture` | Where the counts came from. |
| `tiers` | object | `part_id → integer` maps for `main_inventory`, `set_45345`, `set_45401`, and `set_45833`. |
| `unreviewed_tiers` | array of strings | Tiers whose counts are still `needs_review`. |

Rules:

- Quantities are per design ID, never per colour.
- A missing key means zero.
- The default snapshot is built by a loader from
  `data/ontology/curriculum-part-availability.json`, mapping `main_quantity`,
  `set_45345_quantity`, and `set_45401_quantity`. A test asserts the default
  snapshot matches the artifact rows.
- The default snapshot also folds the BIOGLOW Book 2 crosswalk into
  `set_45833`, netting out `main_inventory` so the same physical set is counted
  once. `set_45833` is the fourth stock tier, consulted last, and its substitute
  targets are available to every build. The tier is listed in
  `unreviewed_tiers` until the crosswalk is human-verified.
- A club snapshot can replace the default without changing the algorithm.
- The snapshot itself is retained by the caller under `snapshot_id`; the plan
  stores only the ID and source, plus the resolved allocations.
- Household stock is **not** in the snapshot. A household recipe is supplied by
  the household, and its availability is its `quantity_hint`.

### 3.3 `ChildContext`

`age_band` is `sprout`, `builder`, or `innovator`. `allergens[]` is the child's
declared allergen list, such as `wheat` or `latex`. A missing list means none
declared; it does not mean "no allergens exist".

### 3.4 Requirements and candidates

The shapes are ADR-0015's. One refinement matters here: `Requirement.role` is
always present, even when `part_id` is set. Role is the stable functional
identity; `part_id` is the current concrete choice.

## 4. Supply model

### 4.1 Original part, then top-up

A default requirement fills in this order:

1. the original design's counted stock, up to the required quantity;
2. counted substitutes for the gap, with targets stocked in `set_45833` first;
3. a household recipe for the remaining gap;
4. otherwise a reported shortage, and the child is asked to see the coach.

- Correct: 13 of the original design from the club + 1 reviewed swap.
- Wrong: inventing a part identity that has no reviewed edge.

Crossing a tier boundary for the same part is not a substitution. Changing the
part is, and the review state still governs it. A child's explicit swap selects
one identity and does not top up.

### 4.2 Allocation

The plan gains a top-level `allocations[]`:

```json
{
  "requirement_id": "req-maze-wall-4",
  "candidate_id": "cand-maze-wall-4-part",
  "required": 4,
  "allocated": 4,
  "missing": 0,
  "unit": "parts",
  "contributions": [
    { "stock_tier": "set_45345", "quantity": 3 },
    { "stock_tier": "set_45833", "quantity": 1 }
  ],
  "segments": [
    {
      "candidate_id": "cand-maze-wall-4-part",
      "kind": "part",
      "allocated": 3,
      "unit": "parts"
    },
    {
      "candidate_id": "cand-maze-wall-4-swap",
      "kind": "substitute",
      "allocated": 1,
      "unit": "sets"
    }
  ]
}
```

- `contributions` are ordered `main_inventory`, `set_45345`, `set_45401`,
  `set_45833`.
- `allocated` is the sum of the contributions.
- `missing` is `required - allocated` and is never negative.
- A candidate's `quantity_available` is its counted remaining stock **before**
  this allocation; `quantity_available` is `null` when the candidate is
  unverified or household. For a substitute set, the count and the allocation
  are in **sets**; see §5.4.
- A candidate's `shortfall` is `{ "available": allocated, "missing": missing }`
  when `missing > 0`, otherwise `null`.

### 4.3 Consumption order

Requirements allocate in **build order**, which is the plan's step order. Within
one requirement, tiers fill `main_inventory`, then `set_45345`, then
`set_45401`, then `set_45833`, in full before the next tier.

Consumption is keyed by **design ID and stock tier**, not by candidate. A direct
1 × 8 requirement and a substitute edge that targets the same 1 × 8 draw from the
same stock. Stock is never spent twice.

The snapshot is not mutated. The resolver keeps a local remaining-count map for
the duration of the call, so the same inputs always produce the same allocation.

### 4.4 Backtracking

When composition drops an optional module or step (#143 §8), the dropped
requirement's allocation is released and the resolver re-runs over the surviving
requirements in build order. The final `allocations[]` never contains a released
requirement.

### 4.5 What “never silently change tier” means

- Moving from the club to set 45345 or `set_45833` for the **same part** is
  allowed, and the contribution is always displayed.
- Moving to a **different part** is automatic only through a reviewed,
  counted substitution edge, and only to fill a gap the original part leaves.
- A substitute target stocked in `set_45833` is tried before a club-only target,
  then relation and set size break the tie.
- Moving to a household item happens only after every counted substitute is
  exhausted.
- A shortage is reported only after the original, substitute, and household
  options are exhausted. The child is then asked to see the coach.
- An explicit child swap still selects one identity and never tops up.

## 5. Tiers and candidate groups

### 5.1 Discovery tier and stock tier

`Candidate.tier` records **how the candidate was found**. `stock_tier` records
**where the pieces are**. They are equal for a direct part and different for a
substitute.

| Candidate | `tier` | `stock_basis` | `stock_tier` |
|---|---|---|---|
| Direct part counted in the club | `main_inventory` | `counted` | First contributing tier |
| Direct part counted only in a set | `set_45345`, `set_45401`, or `set_45833` | `counted` | That set |
| Direct part with no row | `main_inventory` | `unverified` | `null` |
| Substitute with a counted target part | `supplement` | `counted` | First contributing tier |
| Substitute with an uncounted target part | `supplement` | `unverified` | `null` |
| Label-only substitute | `supplement` | `unverified` | `null` |
| Household recipe | `household` | `household` | `null` |

Rules:

- A direct part's `tier` is the first stock tier with a positive count. When no
  tier has a count, it is `main_inventory` with `stock_basis: unverified`.
- A substitute's `tier` is always `supplement`. Its `stock_tier` is where the
  target part is counted, or `null`.
- A household recipe's `tier` is `household` and its stock basis is `household`.
- A label-only edge has `part_id: null`, `stock_basis: unverified`, and its
  label as the swap text.
- A counted substitute's availability is in **sets**; see §5.4.

### 5.4 Substitution piece counts

A designed substitute edge carries:

| Field | Type | Meaning |
|---|---|---|
| `to_quantity` | integer \| null | Target-part pieces per swap. Null for a label-only edge. |
| `quantity_unit` | `parts_per_set` \| null | The unit of `to_quantity`. |
| `to_quantity_basis` | `source_label` \| `not_applicable` | The count is derived from the reviewed source label at artifact-build time. |

The count is derived once, when the edge artifact is generated, and stored. The
renderer never parses `to_label`.

Arithmetic:

- A counted substitute candidate's `quantity_available` is the number of whole
  **sets**: `floor(sum(stock[to_part_id] across tiers) / to_quantity)`.
- A candidate carries `quantity_unit: "sets"` and `parts_per_set: to_quantity`.
- The allocation is in sets; each set draws `to_quantity` plates in tier order.
- The direct-part candidate uses `quantity_unit: "parts"` and
  `parts_per_set: 1`.
- A label-only edge has `to_quantity: null`, no count, and no set arithmetic.
- The child sees “N swaps available”; the coach sees the set count and the plate
  draw.

Examples:

| Edge | `to_quantity` | Meaning |
|---|---|---|
| `91405-function_preserving-01` | 2 | Two 8 × 16 plates replace one 16 × 16 plate. |
| `91405-function_preserving-02` | 4 | Four 8 × 8 plates replace one 16 × 16 plate. |
| `3001-function_preserving-01` | 2 | Two 2 × 2 bricks replace one 2 × 4 brick. |
| `3001-function_preserving-02` | 2 | Two 1 × 4 bricks replace one 2 × 4 brick. |
| `3001-representation_only-01` | null | A label-only block; no structured count. |

A future edge that needs a different **secondary** part (for example, a main
part plus a filler) may add `to_parts[]`; the first tranche uses the primary
`to_part_id` and keeps the full label as the instruction.

### 5.2 Default top-up order

The direct part is listed first as the anchor. A default requirement then fills
any gap from:

1. counted substitutes whose target is stocked in `set_45833`;
2. other counted substitutes;
3. a household recipe;
4. a shortage, with an ask-coach prompt.

Within the substitute groups the order is relation strength, then smallest
`to_quantity`, then stable `edge_id`. Household recipes are ordered by relation,
then `household_id`. `representation_only` candidates are never automatic.

The same candidates remain visible as alternatives, so a child can still choose
a different identity explicitly. The tier label is retained on each candidate
for provenance and shortage copy.

### 5.3 Relation rank

| Rank | Relation | Meaning |
|---|---|---|
| 0 | `function_preserving` | Does the same job. |
| 1 | `function_approximating` | Does most of the job, with a named change. |
| 2 | `representation_only` | Looks like the part; does not do its job. |

Constraints do not demote a candidate. A `constraints` string is promoted to
`Candidate.constraint`, shown to the child as part of the swap, and re-checked by
composition. The resolver never evaluates a constraint.

## 6. Eligibility gates

A candidate is eligible only when it passes every gate. The gates run in this
order, and the first failure is the recorded reason.

| Order | Gate | Failure condition |
|---|---|---|
| 1 | Evidence | The claim is non-surfaceable under the evidence contract. |
| 2 | Band | A household material's `age_floor` is above the child's band. |
| 3 | Allergen | A declared child allergen appears in the material's `allergens[]`. |
| 4 | Tool | A required tool is not allowed at the band. |
| 5 | Colour | The requirement is colour-critical and the candidate is not recorded in that colour. |
| 6 | Identity | The candidate neither carries the required `part_id`, nor derives from it (`edge.from_part_id`), nor matches the required `role`. |

A direct part matches by `part_id`; a substitute edge matches by its
`from_part_id` even when its `to_part_id` is null; a household record matches by
`substitutes_part_ids` or `substitutes_roles`.

A blocked candidate is **hidden** from the child's list, not greyed. The coach
sees it with its reason code in `review.resolutions[].blocked[]`.

Evidence surfacing is the #93 rule: a non-surfaceable claim is omitted, and the
requirement records a `suppressed_claims[]` entry. A material can be blocked by
evidence even when it is physically available.

## 7. Ranking and the default candidate

For one requirement:

1. Filter to eligible candidates.
2. Remove duplicates: an edge whose `to_part_id` equals the requirement's
   `part_id` is dropped, and two candidates with the same material identity keep
   the stronger provenance.
3. The **default** is:
   - the direct part, when one is eligible;
   - otherwise the highest-ranked eligible candidate by §5.2;
   - never an automatic `representation_only` candidate.
4. If the child has chosen a candidate, the choice wins when it is eligible. An
   ineligible choice is ignored, recorded as a diagnostic, and the requirement
   re-resolves; it is never honoured silently.
5. If no eligible candidate exists, the requirement gets an ask-coach reason.
6. If only `representation_only` candidates exist, none is the default. They are
   offered as alternatives, and the requirement gets `no_match` until the child
   chooses one.

A direct part stays the default **even when it is short**. The child sees the
shortfall and the alternatives; the resolver does not quietly promote a swap.

`below_threshold` is a **confidence band**, not a review state. A row in that
band is surfaceable only when its review, approval, and rights pass, and it is
never the default; it renders only when the child opens alternatives. This is
distinct from a review state named `unresolved`, which is non-surfaceable under
the evidence contract.

## 8. Colour rule

### 8.1 Colour is a specification, not a stock axis

Inventory counts are per design ID. No number is claimed per colour. A
colour-critical requirement is satisfied only by a candidate whose record names
the exact colour; the count stays design-level.

### 8.2 The colour index

Composition derives a `part_id → colours` lookup at composition time from:

- `candidate_colour` on the build part rows;
- the `colour` column of
  `data/media/supplement-parts/_image_index.csv`, which covers 45345 and 45401.

The index is a lookup, not a new artifact. It says which colours have been
recorded for a part, not how many pieces are in that colour.

### 8.3 Colour-critical requirements

- `color_critical: true` requires `color` to be non-null. A plan that violates
  this is rejected with a diagnostic; it never silently becomes non-critical.
- The direct part is eligible: the requirement itself records the colour.
- A substitute is eligible only when its target part is recorded in the same
  colour. The coach sees `color_source: part_row` or `element_index`.
- If no candidate is recorded in the colour, the reason is
  `colour_unavailable`. A near-miss colour is never offered.

### 8.4 Non-critical requirements

A non-critical requirement accepts any colour. The child sees the part design
and the note “any colour works”; the guide's colour is shown only when it
resolves under the #143 image rule. The note is mandatory, so a pictured colour
is never read as a requirement.

## 9. Shortage behaviour

### 9.1 The draw line

When a requirement is covered, the child sees the contribution line:

| Situation | Child sees |
|---|---|
| One tier covers it | `3 available` |
| Two tiers cover it | `2 available + 1 from set 45345` |
| Three tiers cover it | `2 available + 1 from set 45345 + 1 from set 45401` |

The tier labels are plain: “the club”, “set 45345”, “set 45401”. No ratio, no
percentage, and no reason code.

### 9.2 Shortages

| Situation | Child sees |
|---|---|
| Partial original, topped up | `1 available + 1 swap` |
| All from a substitute | `4 swaps` |
| Household fills the gap | `one toy car` |
| Explicit unverified swap | `Swap: … — check your spare parts` |
| Nothing counted covers it | `Ask your coach.` |

- A child's explicit swap is never changed by a shortfall.
- A shortfall never borrows stock from another requirement.
- The band render pass shortens the shortfall sentence to the Sprout cap; the
  numbers and tier labels do not change.

### 9.3 Household quantities

A household recipe has a `quantity_hint`, not a count. The child sees the hint
(“one tube”, “a handful”). The resolver never prints “0 available” for a
household item; it prints the hint and lets the child check the house.

## 10. Child view, coach view, and log

### 10.1 Child

The requirement tile shows:

- the part label, quantity, and colour when critical;
- the contribution line or the swap prefix;
- a “Why?” control from the evidence contract.

Source steps stay unlabelled. Only deviations are prefixed: `Swap:`,
`Maker idea:`, `Your idea:`. The child never sees a tier rank, a reason code,
a hash, or a review state.

### 10.2 Coach

The coach sees one read-only row per requirement:

| Column | Content |
|---|---|
| Requirement | role, part, quantity, colour, `color_critical` |
| Colour source | `requirement`, `part_row`, `element_index`, or `null` |
| Chosen | candidate ID, label, tier, kind |
| Allocation | `main 2 / 45345 1`, or the household hint |
| Offered | every eligible candidate with relation, `stock_basis`, `stock_tier`, constraint, edge or household ID |
| Blocked | every hidden candidate with its reason code |
| Result | `reason_code`, or `null` when resolved |

The coach view also shows one plan line: “2 of 14 requirements needed an
alternative; 1 short.” The coach **cannot confirm, approve, or override a swap**.
The view is read-only.

### 10.3 Logged

- `allocations[]` is part of the plan body and is replayable.
- `review.resolutions[]` is coach-only:

```json
{
  "requirement_id": "req-maze-wall-4",
  "chosen_candidate_id": "cand-maze-wall-4-part",
  "offered_candidate_ids": ["cand-maze-wall-4-part", "cand-maze-wall-4-swap"],
  "blocked": [
    { "candidate_id": "cand-maze-wall-4-hh", "reason_code": "allergen_blocked" }
  ],
  "reason_code": null,
  "color_source": "requirement"
}
```

No timestamps. A plan is deterministic; time belongs to T-024’s draft record.

## 11. Stable reason codes

Seven codes, distinct from the evidence codes in #93.

| Code | Meaning | Coach action |
|---|---|---|
| `no_match` | No usable candidate: none eligible, or only `representation_only` options. | Add or review a substitute or household option. |
| `stock_short` | Counted stock is below the requirement and no usable alternative exists. | Restock, or add a stand-in. |
| `colour_unavailable` | Colour-critical, and no candidate is recorded in that colour. | Check the colour record or choose another part. |
| `band_blocked` | Every candidate is above the child's band floor. | Build for an older band or add a younger option. |
| `allergen_blocked` | Every candidate declares a matching allergen. | Find an allergen-free stand-in. |
| `tool_blocked` | Every candidate needs a tool outside the band. | Pre-cut or pre-apply for the child. |
| `role_unprovided` | Composition found no kit or primitive for the role. | Author a provider or drop the role. |

Precedence when several gates fail: `band_blocked` → `allergen_blocked` →
`tool_blocked` → `colour_unavailable` → `stock_short` → `no_match`.

The child never sees a code. A blocked or missing option becomes “Ask your
coach” or a plain shortfall sentence.

## 12. Household role matching

A household record may stand in for a requirement in two ways:

- `substitutes_part_ids` contains the requirement's `part_id`;
- `substitutes_roles` contains the requirement's `role`.

The second match lets “Maker idea: cardboard sheet” appear for a base role even
when the kit's part is a 16 × 16 plate. It is always an **alternative**:

- composition still picks the kit or primitive provider first;
- the household candidate never becomes the default over a counted part;
- a role with no kit or primitive provider is `role_unprovided`, even when a
  household record names the role. The household record is listed for the coach,
  but the child sees “Ask your coach”.

Household candidates still pass the band, allergen, and tool gates, and they
never enter `allocations[]`.

## 13. Determinism

Given the same requirements, snapshot, child context, and choice path, the
resolver produces the same candidate order, allocations, resolutions, and
diagnostics. The plan stores the resolved values and the
`inventory_snapshot.snapshot_id`, so a later run can detect drift instead of
silently changing a child's plan.

## 14. Fixture policy

The fixture lives in `tests/fixtures/t041-materials/`. #101 owns the fixture
inventory and the coach sign-off; this ticket fixes the shape and the required
cases. No fixture file is created by #94, because the map is plan-only.

| File | Contents | Verification |
|---|---|---|
| `inventory.json` | A valid `InventorySnapshot` with `source: fixture`. | Re-derived from the live availability artifact; the test fails on drift. |
| `substitutions.json` | Selected edges: one per relation, one label-only, one constrained, one counted target, one uncounted target, one `in_curriculum`, one `replacement`. | Checked against the live edges by `edge_id` and selected fields. |
| `household.json` | A Sprout-safe material, a choking material, one with a tool, one with an allergen, one with no image. | Authored; no household artifact exists yet. |
| `child-contexts.json` | Sprout with no allergens, Sprout with a latex allergy, Builder, Innovator. | Authored. |
| `cases.json` | Expected chosen candidate, allocation, missing count, reason code, child line, and coach row for each case. | Golden values reviewed by the coach. |

Required coverage in `inventory.json`:

- a main-only part (such as 3001);
- a part in all three tiers (such as 3010: 28 / 5 / 2);
- a zero-main part (such as 3702: 0 / 5 / 6);
- a part used by two requirements, to prove consumption is not double-counted;
- a part with a low count, to force a shortfall.

Required cases in `cases.json`:

- covered from one tier;
- covered across two tiers;
- covered across three tiers;
- short with a usable swap;
- short with no swap (`stock_short`);
- colour-critical with a matching substitute;
- colour-critical with no matching colour (`colour_unavailable`);
- Sprout choking material hidden (`band_blocked`);
- declared allergen hidden (`allergen_blocked`);
- tool above the band hidden (`tool_blocked`);
- label-only swap (`unverified`, no number);
- a 1:1 swap, a 2:1 swap, and a 4:1 swap, with the set arithmetic and a set
  shortfall;
- household alternative (`household`, quantity hint);
- representation-only offered but never default;
- constrained swap with the constraint visible.

## 15. Invariants

1. A requirement fills from the original part's counted stock, then counted
   substitutes (Book 2 stock first), then one household recipe, then a shortage.
2. Inventory counts are per design ID and colour-blind.
3. A colour-critical requirement is satisfied only by a candidate recorded in
   that exact colour.
4. A candidate's allocation never exceeds its counted remaining stock.
5. Stock is consumed once per design ID and stock tier across the plan.
6. A shortfall is reported only after the original, substitute, and household
   options are exhausted.
7. A `representation_only` candidate is never the automatic default.
8. A household recipe may enter `allocations[]` as the final segment that fills a
   gap, and its segment has no tier contributions.
9. Blocked candidates are hidden from the child and visible to the coach with a
   reason code.
10. The resolver is pure and deterministic.
11. The coach cannot confirm or override a swap.
12. A `quantity_available: null` candidate never renders a numeric availability.
13. A counted substitute is measured in whole sets from its stored `to_quantity`;
    the renderer never parses `to_label`.
14. An explicit child swap selects one identity and is never topped up.

## 16. What this does not decide

- The public function names and the Build Lab state machine ([#95](https://github.com/tayo-boboa/boboalego/issues/95)).
- The A-Maze-Ing sample ([#96](https://github.com/tayo-boboa/boboalego/issues/96)).
- The acceptance matrix and the concrete fixture files ([#101](https://github.com/tayo-boboa/boboalego/issues/101)).
- Exact UI layout, tile size, and the “Why?” panel.
- The household record artifact; #144 defines the record, and no artifact exists
  yet.
- Any change to inventory, edges, pages, or household content.
- A per-colour stock count. The current sources cannot support one.

## 17. Acceptance implications

#101 must assert at least:

- a requirement covered from one, two, and three tiers;
- a shortage shows the missing count and never changes the default;
- a swap is never blocked on coach confirmation;
- a colour-critical requirement refuses a near-miss colour;
- a colour-blind requirement accepts any colour with the note;
- a label-only edge renders as unverified with no number;
- a 1:1, 2:1, and 4:1 substitute measures availability in sets, with the plate
  draw and a set shortfall;
- a household recipe renders a quantity hint and never a count or image of a
  build;
- consumption is not double-counted across two requirements;
- blocked candidates are hidden from the child and named for the coach;
- the resolver is pure and replay-stable;
- the default snapshot matches the availability artifact.
