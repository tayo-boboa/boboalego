# A-Maze-Ing BuildPlan prototype

**Throwaway. Not production. Do not merge into `src/` or `data/`.**

This prototype answers the #96 question: *does one real game produce a usable
`BuildPlan` across curriculum, supplement, and household tiers?* It is a
hand-authored sample built from the real A-Maze-Ing page, part, availability,
substitution, and crop artifacts.

## Open it

Double-click `index.html`. It is self-contained: the step crops are embedded,
there is no server, and there is nothing to install.

## Try it

1. **Short base plates** — drop the white 16 × 16 stock and watch the shortage
   line appear. The direct part stays the default.
2. **Swap the base** — choose the two 8 × 16 plates. The allocation moves to
   “2 plates from the club + 2 plates from set 45345”.
3. **Use a bottle cap** — change the token from the red ball to the household
   recipe. It renders as text only, with a quantity hint and a `Cleared` badge.
4. **Coach view** — see every offered candidate, tier, allocation, edge hash,
   page locator, review badge, and the household record.
5. **Plan schema** — the full sample JSON and the proposed edge shape.
6. **Findings** — the verdict, the gap, and the location recommendation.

## What the sample covers

| Need | Sample |
|---|---|
| Main-inventory match | 91405 white 16 × 16 plate — 2 from the club |
| Set 45345 match | 3702 dark azure 1 × 8 beam — 4 from set 45345 |
| Set 45401 match | 3703 bright green 1 × 16 beam — 2 from set 45401 |
| Supplement substitute | 91405 → 92438 (two 8 × 16 plates) and → 41539 (four 8 × 8 plates) |
| Household recipe | `hh-bottle-cap` as the rolling token, text only |
| Shortage | base plates drop to one in the short scenario |
| Placement | kit steps `null`; the two primitive markers carry exact grid descriptors |
| Diagnostic | “the cap stops at the middle seam” → loose seam → press and check |
| Views | separate child and coach views; the child view has no locator or badge |

## The finding

The schema holds the plan. One gap remains: substitution piece counts live in
prose. `to_label` says “two 92438 8 × 16 plates”, but the edge only carries
`to_part_id`. The prototype adds a **proposed** `to_quantity` and
`quantity_unit` so the draw can be computed. It also proposes
`review.resolutions[].chosen_by` / `chosen_from` and a `quantity_unit` on every
candidate.

The real fix belongs in the implementation ticket, before #101 asserts
substitution arithmetic. Do not edit the ontology here.

## Files

| File | Purpose |
|---|---|
| `index.html` | The self-contained prototype. |
| `plan.json` | The same sample plan, for inspection or reuse as a hand-authored fixture. |
| `template.html` | The HTML/CSS/JS template with the plan and image placeholders. |
| `build.py` | Regenerates `index.html` and `plan.json` from the real artifacts. |

Regenerate from the repo root:

```sh
.venv/Scripts/python.exe prototype/t041-a-maze-ing-buildplan/build.py
```

## Location

Throwaway branch `prototype/t041-a-maze-ing-buildplan`, directory
`prototype/t041-a-maze-ing-buildplan/`. The branch is the primary source; link it
from #96. Nothing here changes `data/`, `src/`, or the design plan.
