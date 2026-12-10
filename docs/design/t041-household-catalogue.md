# T-041 household material catalogue

- **Status:** Accepted content contract. No code, data, or release state changed.
- **Date:** 2026-12-07
- **Ticket:** [#144 Define the household-material catalogue](https://github.com/tayo-boboa/boboalego/issues/144)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](https://github.com/tayo-boboa/boboalego/blob/main/docs/adr/0015-buildplan-object.md)
- **Depends on:** [kits and placement](t041-build-kits-placement.md), [age bands](t041-age-bands.md)

## 1. Scope

This document defines the household material: what it is, which materials are
allowed, what each record carries, how safety and rights work, and how the
tiered resolver consumes it.

## 2. Definition

A household material is a **functional stand-in or adjunct** for a part. It is
never claimed to click into LEGO.

The record enforces this. `connection` is always `none`, and a household
candidate's `relation` is one of `function_preserving`,
`function_approximating`, or `representation_only` — never a stud connection.

## 3. Record

| Field | Type | Meaning |
|---|---|---|
| `household_id` | string | Stable identifier, such as `hh-cardboard-tube`. |
| `label` | string | Child-facing name. |
| `substitutes_roles` | string[] | Build roles it can fill, such as `base`, `tower`, `token`. |
| `substitutes_part_ids` | string[] | Design IDs it can stand in for, when known. |
| `relation` | `function_preserving` \| `function_approximating` \| `representation_only` | How close the stand-in is. |
| `quantity_hint` | string | Normal household quantity, such as "one tube" or "a handful". |
| `tools` | string[] | Tools needed. Empty when none. |
| `prep_steps` | string[] | Preparation, such as "ask a coach to cut to 10 cm". |
| `age_floor` | `sprout` \| `builder` \| `innovator` | Youngest band that may use it. |
| `choking_hazard` | boolean | True for anything under roughly 3 cm. |
| `allergens` | string[] | Known allergens, such as `latex` or `wheat`. |
| `safety` | `SafetyProfile` | Hazards, supervision, mitigations. |
| `limits` | string[] | What it cannot do, such as "does not hold under load". |
| `cleanup` | string[] | How to tidy it. |
| `text_recipe` | string | Short text-only description of the stand-in. |
| `image` | object \| null | Optional material photograph, below. |
| `provenance` | `Provenance[]` | Coach authoring record. |

### 3.1 The image field

This is a **narrow reversal** of the earlier "text only" rule, made in this
ticket.

```json
"image": {
  "kind": "material_photo",
  "uri": "media/household/cardboard-tube.jpg",
  "alt_text": "A brown cardboard tube",
  "license": "own-work",
  "attribution": null,
  "clearance_id": "household-recipes-original-v1"
}
```

- `kind` has exactly one allowed value, `material_photo`. A build diagram,
  sketch, or step illustration cannot be stored: the enum has no value for it.
- The photo shows **the material**, not the build. A tube is a tube.
- `image` is nullable. A material with no cleared photo renders as its
  `text_recipe` and `label` only. Nothing is generated to fill the gap.
- `alt_text` is required whenever `image` is present.

So: **material photos yes, build guidance still text only.**

## 4. The allowed set

Twenty materials. Band floor, choking flag, allergens, and tools:

| # | `household_id` | Label | Floor | Choking | Allergens | Tools |
|---|---|---|---|---|---|---|
| 1 | `hh-cardboard-sheet` | Cardboard sheet | sprout | no | — | none |
| 2 | `hh-cardboard-tube` | Cardboard tube | sprout | no | — | none; coach cuts |
| 3 | `hh-shoebox` | Shoebox | sprout | no | — | none |
| 4 | `hh-paper-cup` | Paper cup | sprout | no | — | none |
| 5 | `hh-paper-plate` | Paper plate | sprout | no | — | none |
| 6 | `hh-fabric-scrap` | Fabric scrap | sprout | no | — | none; coach cuts |
| 7 | `hh-sponge` | Sponge | sprout | no | — | none |
| 8 | `hh-wooden-block` | Wooden block | sprout | no | — | none |
| 9 | `hh-plastic-bottle` | Plastic bottle | sprout | no | — | none; coach cuts |
| 10 | `hh-string` | String or yarn | sprout | no | — | none; coach cuts and ties |
| 11 | `hh-clay` | Clay or dough | sprout | no | wheat | none |
| 12 | `hh-masking-tape` | Masking tape | builder | no | — | none |
| 13 | `hh-glue-stick` | Glue stick | builder | no | — | none |
| 14 | `hh-rubber-band` | Rubber band | builder | no | latex | none |
| 15 | `hh-straw` | Straw | builder | yes | — | scissors |
| 16 | `hh-bottle-cap` | Bottle cap | builder | yes | — | none |
| 17 | `hh-paper-clip` | Paper clip | builder | yes | — | none |
| 18 | `hh-popsicle-stick` | Popsicle stick | builder | yes | — | scissors |
| 19 | `hh-foil` | Aluminum foil | builder | no | — | scissors |
| 20 | `hh-balloon` | Balloon | builder | yes | latex | none |

Two additional materials are **Innovator only**: `hh-toothpick` (sharp, choking)
and `hh-low-temp-glue-gun` (heat). They are not part of the twenty household
materials; they are tools listed here so the catalogue has one place to look.

### 4.1 Adhesives at Sprout

The [age-band rules](t041-age-bands.md) give Sprout no tools. Adhesives are
therefore applied **by the coach** at Sprout, not by the child. The material can
still be offered; only the application changes.

## 5. Band gating

| Band | May use |
|---|---|
| Sprout | Non-choking materials with no tools and no cutting. Coach pre-cuts and applies adhesives. |
| Builder | Adds small parts, scissors, tape, glue stick. |
| Innovator | Adds toothpicks and a supervised low-temp glue gun. |

A candidate above the band floor, or flagged for choking size at Sprout, is
**hidden**, not greyed. The plan records a diagnostic naming the blocked
material so a coach can see why it was not offered.

An allergen is shown **before** selection, not after. A material with a declared
allergen that matches a child's profile is hidden for that child.

## 6. Safety rules

1. Nothing under roughly 3 cm at Sprout.
2. No blades at any band. Scissors are the sharpest edge allowed.
3. Heat only at Innovator, supervised, low temperature only.
4. No mains electricity, no batteries, no motors in household recipes.
5. A material that fails its safety check is hidden, never downgraded.
6. `supervision` from the `SafetyProfile` is never softened by a band.

## 7. Rights and clearance

- Every recipe is **coach-authored original text**. Clearance id:
  `household-recipes-original-v1`.
- The human-verify clearance covers the source collection; it does not extend to
  new copy. The household catalogue carries its own clearance record.
- Each `image` needs its own license and attribution. An image without a cleared
  license is not stored; the material falls back to text.
- No make-it.ai text, images, or assets. It stays pipeline inspiration only.

## 8. Resolver behaviour

Household is **tier 5** in the source order: after main inventory, set 45345, set
45401, and supplement substitutes. In the child's view it shares one alternative
group with supplement substitutes, not a separate list. See the amendment below.

- A candidate row renders its `quantity_hint` (“one tube”), not a stock count.
  Counted tiers use the “N available + M from &lt;tier&gt;” shape; a household
  item is never printed as “0 available”.
- Automatic top-up uses only reviewed, counted edges and is shown in the draw
  line. The child can still choose another option, and the coach does not confirm.
- The `requires_coach_confirmation: true` flag on the 127 existing substitution
  edges is **ignored at render time**. It is a legacy field, not a gate.
- A household option is offered only when its tools are inside the child's band
  floor and its allergens do not match the profile.
- **Amended by [#94](https://github.com/tayo-boboa/boboalego/issues/94) and the
  top-up chain:** household records come after counted substitutes, which are
  tried with Book 2 stock first. A household recipe fills only the remaining gap
  and can enter `allocations[]` as a final segment. See
  [the tiered materials resolver](t041-materials-resolver.md).

## 9. Resolver input shape

**Superseded by [#94](https://github.com/tayo-boboa/boboalego/issues/94):** the
resolver now uses a plan-level `InventorySnapshot` plus one chosen candidate per
requirement, and household candidates carry a `quantity_hint` rather than a
count. See [the tiered materials resolver](t041-materials-resolver.md) §3–5. The
shape below records the earlier per-requirement sketch.

```json
{
  "requirement_id": "req-token",
  "candidates": [
    { "tier": "main_inventory", "kind": "part", "label": "Round plate 2 x 2",
      "quantity_available": 4, "quantity_required": 1 },
    { "tier": "supplement", "kind": "substitute", "label": "Round brick 1 x 1",
      "quantity_available": 6, "quantity_required": 1, "relation": "function_approximating" },
    { "tier": "household", "kind": "recipe", "label": "Bottle cap",
      "quantity_available": 1, "quantity_required": 1, "relation": "representation_only",
      "tools": [], "image": { "kind": "material_photo", "uri": "..." } }
  ]
}
```

Order is by relation strength, then stock basis (`counted` before `household`
before `unverified`), then kind, then stable ID. This supersedes the earlier
tier-first ordering; see
[the tiered materials resolver](t041-materials-resolver.md) §5.2.

## 10. What this does not decide

- No UI layout or tile design; grounding is resolved during UI/UX design.
- No image sourcing or photography work.
- No recipes beyond the allowed set.
- No change to supplement substitutes or their confidence bands.
- No change to the placement rules; household items are never placed on the stud
  grid.
