# T-041 activity patterns

- **Status:** Accepted content contract. No code, data, or release state changed.
- **Date:** 2026-12-07
- **Ticket:** [#142 Define the bounded game-pattern library](https://github.com/tayo-boboa/boboalego/issues/142)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](https://github.com/tayo-boboa/boboalego/blob/main/docs/adr/0015-buildplan-object.md)

## 1. Scope

This document defines the bounded **game** patterns for the Build Lab. Experiment
patterns are a later ticket. The engine composes concrete games from authored
**seeds**; it does not invent a new game shape at runtime.

A pattern says what kind of game is being played. A seed says which concrete
game the child sees, such as "Rainforest Rescue Maze" using A-Maze-Ing.

## 2. Pattern record

| Field | Type | Meaning |
|---|---|---|
| `pattern_id` | string | Stable identifier, such as `path_maze`. |
| `display_name` | string | Child-facing name. |
| `variant` | `core` \| `stretch` | Core patterns run at every band. Stretch patterns are opt-in. |
| `goal_template` | string | The child-facing goal, with theme slots. |
| `players` | object | `min` and `max`, both 1–4. |
| `build_roles` | string[] | What the build must provide, such as `base`, `path_wall`, or `target`. Abstract only; #143 binds kits and primitives. |
| `rules_template` | string[] | Short rules with no score. |
| `end_condition` | string | How the game completes. |
| `turn_slots` | string[] | Pattern-specific prompt slots for the shared four-turn arc. |
| `kit_affinity` | string[] | Kit or primitive roles that fit. Not a binding. |
| `session_fit` | integer[] | Sessions 1–10 that can host the pattern. |
| `core_values` | string[] | Which Core Values the pattern naturally supports. |
| `age_variants` | object | Sprout, Builder, and Innovator notes for reading load, choices, and turns. |

## 3. The eight patterns

### 3.1 `path_maze` — Path Maze

- **Variant:** core.
- **Goal:** Guide a token from a start to a goal through a path.
- **Players:** 1–4.
- **Build roles:** base surface, path walls, start marker, goal marker, token.
- **Rules:** choose a start and a goal; walls form the path; move one token one step per turn; do not cross a wall.
- **End condition:** the token reaches the goal.
- **Turn slots:** choose a theme, choose a path shape, add one twist, test.
- **Kit affinity:** A-Maze-Ing, Crazy Floors, base plates, Technic beams.
- **Session fit:** 1, 2, 7, 8.
- **Core Values:** discovery, fun.
- **Age variants:** Sprout uses two choices and three turns. Builder uses three choices and four turns. Innovator adds one constraint, such as a bridge or a one-way gate.

### 3.2 `target_aim` — Target Aim

- **Variant:** core.
- **Goal:** launch or roll a token so it hits a target.
- **Players:** 1–4.
- **Build roles:** launcher or ramp, target zone, token, backstop.
- **Rules:** stand behind a line; take the stated number of attempts; a hit is a hit, with no ranking.
- **End condition:** the target is hit one to three times.
- **Turn slots:** choose a target distance, choose a launcher, choose a target marker, test.
- **Kit affinity:** Catapult, Free Throw, Winning Goal, Mini Mini-Golf, Bowling Fun, Car Launcher.
- **Session fit:** 3, 5.
- **Core Values:** discovery, impact.
- **Age variants:** Sprout uses a large near target. Builder uses two target zones. Innovator may add a moving target or a height target.

### 3.3 `relay_race` — Relay Race

- **Variant:** core.
- **Goal:** move a token around a circuit or from start to finish.
- **Players:** 1–4.
- **Build roles:** track, vehicle or token, start and finish, obstacle.
- **Rules:** take turns; one push or one move per turn; stay on the track; finishing completes the game.
- **End condition:** the circuit is complete.
- **Turn slots:** choose a vehicle, choose a track shape, choose an obstacle, test.
- **Kit affinity:** Race Car, Gravity Car Derby, The Fast Lane, Bobsled, Go-Cart.
- **Session fit:** 2, 5, 10.
- **Core Values:** inclusion, fun.
- **Age variants:** Sprout uses a short straight track. Builder adds one curve. Innovator adds a hand-off between two vehicles.

### 3.4 `matching_sorting` — Matching Sort

- **Variant:** core.
- **Goal:** match or sort objects by one visible property.
- **Players:** 1–4.
- **Build roles:** sorting zones or trays, tokens, labels, lid.
- **Rules:** choose one property, such as color, shape, or habitat; place each token in one zone; no token may sit in two zones.
- **End condition:** all items are matched.
- **Turn slots:** choose a property, choose the zones, choose labels, test.
- **Kit affinity:** Book 2 creatures, colored bricks, plates.
- **Session fit:** 1, 2, 8.
- **Core Values:** discovery, inclusion.
- **Age variants:** Sprout uses two zones and color. Builder uses three zones and two properties. Innovator uses a rule that hides one property.

### 3.5 `balance_tower` — Balance Tower

- **Variant:** core.
- **Goal:** build a structure that stands or holds a load.
- **Players:** 1–4.
- **Build roles:** base, tower, counterweight, test platform.
- **Rules:** one piece per turn; the structure must stand for three seconds; no adhesive.
- **End condition:** the structure holds for three seconds.
- **Turn slots:** choose a base, choose a tower shape, choose a counterweight, test.
- **Kit affinity:** Levers, Weightlifter, Crazy Floors, Gears.
- **Session fit:** 4, 7.
- **Core Values:** innovation, fun.
- **Age variants:** Sprout uses a wide base. Builder adds a load. Innovator adds a height target.

### 3.6 `build_and_guess` — Build and Guess

- **Variant:** core.
- **Goal:** build a hidden object so another player can guess it.
- **Players:** 2–4.
- **Build roles:** secret model, screen, clue cards.
- **Rules:** the builder sees a prompt; the builder gives one clue per turn; the guesser guesses; players swap.
- **End condition:** the guess is correct.
- **Turn slots:** choose a secret, choose a clue type, build, guess.
- **Kit affinity:** any kit or primitive; Book 2 creatures and Book 1 tree are strong fits.
- **Session fit:** 2, 6, 7, 9, 10.
- **Core Values:** inclusion, fun.
- **Age variants:** Sprout uses a picture prompt and spoken clues. Builder uses a written prompt. Innovator limits clues to shape or function.

### 3.7 `story_roleplay` — Story Scene

- **Variant:** core.
- **Goal:** build and tell a scene with characters and a job.
- **Players:** 1–4.
- **Build roles:** scene base, characters, props, sign.
- **Rules:** choose a scene; each player adds one element; tell the scene in three sentences.
- **End condition:** the scene is told with all roles.
- **Turn slots:** choose a scene, choose a character or job, add a prop, tell.
- **Kit affinity:** Book 1 tree, Book 2 creatures, Treehouse Camp.
- **Session fit:** 1, 2, 4, 7, 8, 9, 10.
- **Core Values:** discovery, inclusion, impact.
- **Age variants:** Sprout tells one sentence per player. Builder tells three sentences. Innovator adds a problem and a solution.

### 3.8 `signal_alarm` — Signal Alarm

- **Variant:** core mechanical; sensor variant is stretch.
- **Goal:** make a signal fire when something happens.
- **Players:** 1–4.
- **Build roles:** trigger, linkage, signal, reset.
- **Rules:** choose a trigger; the signal fires once; reset by hand.
- **End condition:** the trigger fires once.
- **Turn slots:** choose a trigger, choose a signal, choose a reset, test.
- **Kit affinity:** Animal Alarm, Detecting Motion, Levers, Gears.
- **Session fit:** 3, 6.
- **Core Values:** discovery, innovation.
- **Age variants:** Sprout uses a push or tilt trigger and a flag. Builder uses a rolling trigger and a drop signal. Innovator may use the SPIKE sensor variant, which is the stretch path.

## 4. Seed record

A seed is an authored concrete game. The engine fills it deterministically.

| Field | Type | Meaning |
|---|---|---|
| `seed_id` | string | Stable identifier. |
| `pattern_id` | string | The pattern this seed instantiates. |
| `title` | string | Child-facing title. |
| `theme` | string | Rainforest theme or story frame. |
| `kit_id` | string \| null | Source kit, such as `a-maze-ing`. |
| `primitive_ids` | string[] | Primitive build roles when no kit is used. |
| `twist` | string | One bounded variation. |
| `session_fit` | integer[] | Sessions that can host the seed. |
| `age_fit` | string[] | Bands that can use the seed. |
| `core_values` | string[] | Core Values the seed supports. |
| `parameters` | object | Bounded values, such as player count, target distance, or path length. |

### Reference seed

| Field | Value |
|---|---|
| `seed_id` | `seed-path-maze-a-maze-ing` |
| `pattern_id` | `path_maze` |
| `title` | Rainforest Rescue Maze |
| `theme` | Guide a rescuer to the animal |
| `kit_id` | `a-maze-ing` |
| `twist` | Add one bridge or tunnel |
| `session_fit` | 1, 2, 7 |
| `age_fit` | sprout, builder, innovator |
| `core_values` | discovery, fun |
| `parameters` | players 1–4; path length 8–16 studs; one token |

## 5. Suggestion and mapping

### Suggestion

1. Filter seeds by session fit, age fit, and kit availability.
2. Rank by main-inventory coverage, then by `seed_id` for determinism.
3. Show three seeds. The child may ask for three more.
4. The child may describe their own game instead.

### Free text

1. Normalize the child text.
2. Compare it with a small synonym table per pattern and theme.
3. If one pattern wins clearly, use it.
4. If the score is below the threshold or ties, the coach picks.
5. If the child keeps a novel idea, label it `Extra` and use the nearest pattern as the frame.

No embeddings and no model calls by default.

## 6. Shared turn arc

All patterns use the same four turns, and may shorten to three:

1. **Notice** — choose a theme or focus.
2. **Choose** — choose a pattern approach.
3. **Make it yours** — choose materials or one adaptation. A swap needs no coach confirmation.
4. **Test/share** — run the end condition and explain the choice.

One question at a time; two or three choices; three to five turns; at most twenty
minutes. No score, ranking, or progress judgement.

## 7. Session-fit matrix

| Session | Core patterns |
|---|---|
| 1 Canopy | story/role-play, path/maze, matching/sorting |
| 2 Creatures | matching/sorting, build-and-guess, story/role-play |
| 3 Alarm | signal/alarm (mechanical), target/aim |
| 4 Treehouse | story/role-play, balance/tower |
| 5 Lift | target/aim, relay/race |
| 6 Tools | build-and-guess, signal/alarm (mechanical) |
| 7 Dream Treehouse | story/role-play, build-and-guess |
| 8 Team Model | story/role-play, matching/sorting |
| 9 Poster | story/role-play, build-and-guess |
| 10 Event | story/role-play, build-and-guess |

The sensor alarm is a stretch path for Sessions 3 and 6. It never replaces the
mechanical core.

## 8. Non-goals

- No experiment patterns in this ticket.
- No free-form generation of new game shapes.
- No scoring, ranking, or assessment.
- No kit or primitive binding; that is #143.
- No full seed catalogue; A-Maze-Ing is the reference seed and later tickets
  author more.
- No child-facing wording beyond the templates in this document.
