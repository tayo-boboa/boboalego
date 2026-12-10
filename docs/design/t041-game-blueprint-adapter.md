# T-041 grounded game segments and wording adaptation

- **Status:** Draft implementation. The segment finder, resolver, and wording
  adapter are in code; the child-facing policy for adapted wording is still a
  coach decision.
- **Date:** 2026-12-10
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Engine contract:** [ADR-0016](../adr/0016-build-lab-surface.md)
- **Related:** [optional text-generation adapter](t041-text-generation-adapter.md),
  [materials resolver](t041-materials-resolver.md)

## 1. The gap the spot check found

A transport request — “a game that can lift an object from one place to
another” — composed a clean plan: 19 requirements, 12 steps, every material
resolved. The parts-and-steps path works.

The gap was the layer above it. The request was routed by a pattern alias
(`object` belongs to `balance_tower`) to Rescue Lift, a lift-and-hold game. The
capability matcher already knew the closer build (`levers`), but it was never
consulted once the alias matcher reported a match. And the authored set has no
transport game at all.

The fix is not to let a model invent a game. It is to make the build logic cut a
**grounded segment** out of a similar reviewed build — even when that segment
spans several instruction pages — resolve its parts, and only then let an
optional reasoning agent adapt the wording.

## 2. Position

```text
child text
  -> family + build matcher        (reviewed builds, capability + text score)
  -> grounded segment              (focused window or whole build + part rows)
  -> resolver                      (inventory, Book 2 top-up, household, coach)
  -> optional wording adaptation   (same parts, same steps, new wording)
  -> BuildPlan
```

- The build logic owns parts, step order, and provenance.
- The agent may rewrite title, summary, goal, rules, step wording, and the test.
- The agent cannot add, remove, or reorder a step or a part.
- The default path never calls a model.

## 3. Grounded segment

`find_segment(text, inventory)` ranks the 42 reviewed builds with the existing
capability and text scorer. A matching family can name the preferred build
first. A preferred seed also boosts the seed's source build, so grounding picks
the same build the router's authored composition came from. The segment finder
then:

1. scores each instruction page against the request's capabilities and words;
2. chooses the scope. A request that names gameplay beats — stops, passengers,
   a location — grounds the **whole build**, because the game usually needs the
   complete model. A motion or mechanism request grounds a contiguous window of
   up to five pages, bounded by section markers (`C1 —`, `C2 —`) or a
   cover/back-cover page;
3. builds one step per page from the page instruction and verification;
4. uses the page-scoped part rows that name a page in the window; the build's
   summary rows are the fallback only when the guide has no page-scoped rows,
   so a summary row and a page row for the same design are never summed;
5. carries the weakest `confidence_band` from those rows onto the part. A
   `below_threshold` part is never an automatic direct match, so the resolver
   asks the coach instead of claiming stock;
6. attaches each part's role from the build composition and each step's page
   provenance.

`max_pages="auto"` applies the scope rule. `max_pages=5` forces a focused
window; `max_pages=None` forces the whole build.

The result is a `GameBlueprint` with `origin="build_guide"`. It is reviewed and
`build_backed` before any adaptation happens. `ground_game` runs the segment
finder and the resolver together, returning the segment plus the composed plan.
The host passes that pair to the adapter, so the agent sees the real steps, the
real parts, and every draw line and shortage.

For the transport request this grounds **Levers, pages 6–10**: five instruction
steps and fourteen catalog parts. Thirteen draw from counted stock or the
unverified spare-parts path; `4032a` is `below_threshold` and asks the coach.
The car request stays focused on **Race Car, pages 16–18** (chassis and wheels):
three steps and four parts, zero shortages. The bus request names stops and
passengers, so it grounds the whole **Big Bus** build: 43 steps and 22
page-scoped parts, including the passenger and stop-marker pages. `30145` is a
real stock shortage and `2654` is `below_threshold`, so both surface as gaps.

## 4. Blueprint shape

| Field | Type | Meaning |
|---|---|---|
| `blueprint_id` | string | Stable ID; seeds the composition and plan hash. |
| `title`, `summary`, `goal` | string | Child-facing framing. |
| `rules` | string[] | One or more bounded rules. |
| `pattern_id` | string | Activity pattern the game plays. |
| `origin` | `authored` \| `build_guide` | Review posture. |
| `parts` | `BlueprintPart[]` | One row per design and colour. |
| `steps` | `BlueprintStep[]` | Ordered assembly steps, with stable IDs. |
| `source_pages` | int[] | The grounded page window. |
| `adapted_by` | string \| null | Set only after a wording adaptation. |
| `test_instruction`, `test_verification` | string | The final play/check. |

`BlueprintPart` carries `part_id`, `name`, `quantity`, `role`, `color`, and
`color_critical`. `BlueprintStep` carries `instruction`, `verification`,
`requirement_roles`, `step_id`, and provenance.

## 5. Validation

`validate_blueprint` rejects a blueprint before composition when:

1. a required text field, rule, part, step, or test is empty;
2. a part ID is not **one** design ID — `3022 or 3023` is a source choice, not a
   part;
3. a part ID is not in the reviewed catalog (`known_design_ids()` unions the
   availability artifact, build part rows, the Book 2 crosswalk, and substitution
   edges);
4. a quantity is not positive;
5. a colour-critical part has no colour;
6. two rows repeat the same design and colour;
7. a step names a role that no part provides;
8. a step has no instruction or verification.

A blueprint can therefore never invent stock or a part identity. If the
build logic cannot resolve a needed part, the honest answer is “ask the coach”,
not a new design ID.

## 6. Wording adaptation

The adapter receives the grounded segment and its resolved plan: the step list,
the part list, and the draw/shortage lines. It returns a `GameAdaptation` with the
new title, summary, goal, rules, one `StepWording` per grounded step, and the
adapted test. `validate_adaptation` rejects it when:

- a field is empty;
- a grounded step has no ID;
- the step count differs;
- the step IDs differ or are reordered;
- a step has no adapted instruction or verification.

`adapt_blueprint` then replaces the wording only. It copies the grounded parts
unchanged, keeps the grounded page provenance on every step, and appends an
`Adapted wording` provenance entry (`child_extra`, `needs_review`). The plan
stays `build_backed` and `reviewed` because the build facts did not change; only
the wording did. The coach sees both provenance entries.

This is deliberately narrower than the text adapter: the adapter receives
allowlisted view text; the wording adaptation receives the grounded step list,
because it must preserve the step IDs and the part list.

## 7. Review posture

| Origin | Plan review | Evidence | Step provenance |
|---|---|---|---|
| `authored` | `reviewed` | `build_backed` | `Reviewed` |
| `build_guide` | `reviewed` | `build_backed` | `Reviewed` |
| adapted | `reviewed` | `build_backed` | `Reviewed` + `Adapted wording` |

Part provenance stays `content_pack`/`build_guide` reviewed: the validator proved
the identity exists in the catalog and the segment came from a reviewed page.
The adaptation marker is unreviewed, so the coach can inspect it, but the plan
does not claim the wording is a reviewed guide.

## 8. Transport and other families

Families live in `data/ontology/game-families.json`. A family supplies phrases,
words, capabilities, preferred builds, and preferred seeds:

| Family | Preferred build | Capabilities | Example phrase |
|---|---|---|---|
| `rescue_lift` | `weightlifter`, `levers` | `lift` | “lift broken cars” |
| `transport` | `levers` | `lift`, `pulley`, `roll`, `route` | “from one place to another” |
| `vehicle` | `race-car`, `go-cart`, `big-bus` | `ride`, `roll` | “build a car that…” |

The loader validates every family before routing:

- `family_id` is unique and non-empty;
- every capability is a known capability from the keyword table;
- every build is an indexed build ID;
- every seed resolves to a composition or build case;
- weights are positive and the table is ordered by `priority`.

A preferred build or seed is a **boost**, not a hard override. The router ranks
the builds with the family's capabilities and adds `build_boost` for a preferred
build and `seed_boost` for a preferred seed. Capability and text evidence can
still beat a preferred build when the request is a stronger match elsewhere. The
weights are data:

```json
{
  "phrase": 1.0,
  "word": 0.6,
  "build_boost": 0.16,
  "seed_boost": 0.25
}
```

Families run before the loose pattern aliases. That is why “build a car that can
move front and backwards” reaches the race-car chassis instead of the `car`
alias for Rescue Lift, and why “lift broken cars” stays a rescue game rather
than becoming a vehicle build. The `vehicle` family declares several builds and
no fixed seed, so the capability matcher chooses the bus for a bus request and
the race car for a car request.

The table is approved and reviewed. Adding a family is a data edit; no Python
change is needed. A family with no reviewed build is the
signal for a new build guide or a coach-authored blueprint, not for a model to
guess parts.

## 9. Zero-model-call proof

1. `find_segment` and `compose_blueprint` import no provider client.
2. `NullAdaptationProvider.adapt` returns `None` and calls nothing.
3. The default session path is unchanged and makes no model call.
4. Adaptation tests pass a literal `GameAdaptation`; no adapter or network is
   built.
5. A rejected blueprint or adaptation raises before a plan is made.

## 10. Invariants

1. Build logic grounds the parts and the step order.
2. The agent may adapt wording only; it cannot add, remove, or reorder a step or
   a part.
3. One part row is one design ID from the reviewed catalog.
4. A grounded segment keeps its page provenance; an adaptation adds an
   `Adapted wording` marker, never replaces the source.
5. The resolver, allocations, top-up, household fallback, and ask-coach path are
   shared with authored plans.
6. A blueprint or adaptation cannot invent stock.
7. A gameplay request may ground the whole build; a motion request grounds a
   focused window.
8. The default path makes no model call.
