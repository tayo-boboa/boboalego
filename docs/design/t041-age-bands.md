# T-041 age bands

- **Status:** Accepted content contract. No code, data, or release state changed.
- **Date:** 2026-12-07
- **Ticket:** [#145 Define the age-band rules for ages 5 to 15](https://github.com/tayo-boboa/boboalego/issues/145)
- **Map:** [T-041 co-creation engine map](https://github.com/tayo-boboa/boboalego/issues/92)
- **Object contract:** [ADR-0015](https://github.com/tayo-boboa/boboalego/blob/main/docs/adr/0015-buildplan-object.md)
- **Depends on:** [activity patterns](t041-activity-patterns.md), [kits and placement](t041-build-kits-placement.md)

## 1. Scope

This document defines what Sprout, Builder, and Innovator change in one
`BuildPlan`: reading load, choices, turns, detail, tools, safety display, and
audio. It defines no new content type and no new plan field.

## 2. The problem

A plan is authored once and must serve a five-year-old and a fifteen-year-old
without becoming three content packs. The rule is:

> **One canonical body. Three render passes. No forked copy.**

The body is written band-neutral. `render(band)` applies a fixed set of
transforms. Any sentence that a transform cannot shorten without losing meaning
is a content lint failure, not a silent truncation.

## 3. Bands

| Band | Ages | Identity |
|---|---|---|
| `sprout` | 5–7 | Short text, audio on by default, one action at a time. |
| `builder` | 8–12 | Full steps, vocabulary support, three actions at a time. |
| `innovator` | 13–15 | Full detail, design rationale, supervised simple tools. |

Age band is a property of the child's profile, not of the plan's content. A plan
records the band it was generated for so choices and wording stay reproducible.

## 4. The band table

| Dimension | Sprout 5–7 | Builder 8–12 | Innovator 13–15 |
|---|---|---|---|
| Sentence length | ≤ 8 words, one clause | ≤ 14 words, two clauses | Full detail |
| Reading | Short text + audio on by default | Text + vocabulary list + audio | Text + rationale + audio |
| Choices per turn | 2 | 3 | 3 authored + 1 open slot |
| Turns | 3 | 4 | 5 |
| Steps delivered | All | All | All (UI agent paces) |
| Tools | None; coach pre-cuts | Scissors, tape, glue stick | + low-temp glue gun, supervised |
| Placement shown | Hidden | Relative prose | Full grid values |
| Safety display | Icon + coach line + spoken | Text + icon | Text + mitigation |
| Links | None | Allowed | Allowed |

### 4.1 Choices and the turn limit

[#142](https://github.com/tayo-boboa/boboalego/issues/142) fixes two or three
authored choices per turn. Innovator's fourth option is not an authored choice;
it is one **open slot**, "or change it yourself", which routes to the `Extra`
path. The authored-choice count therefore stays at two or three at every band,
and the turn count stays inside three to five.

## 5. Render transforms

`render(band)` runs these transforms in order. Each is deterministic and none
calls a model.

1. **Sentence segmentation.** Split on coordinated clauses. Sprout keeps one
   clause per sentence; Builder allows two.
2. **Cap enforcement.** If a sentence still exceeds the band cap, keep it whole
   and raise a content lint error. Never drop a qualifier to fit.
3. **Vocabulary.** Sprout explains one new term per session in a single sentence
   and a picture card. Builder shows a three-to-five term list before the steps.
   Innovator gets the term in place, with a one-line reason.
4. **Choice pruning.** Keep the first *n* authored choices by authored order.
   The pruned IDs are recorded in `choice_path`, so the plan replays.
5. **Step delivery.** Every band receives the full step list. Pacing and
   progressive disclosure belong to the interactive UI agent, not the engine, so
   `render_child` never drops a step.
6. **Tool substitution.** A step that needs a tool above the band floor is
   replaced by its pre-cut or coach-assisted variant, or hidden with a
   diagnostic. It is never shown as "ask an adult to do this for you" at Sprout
   unless the coach step is the intended path.
7. **Safety expansion.** One `SafetyProfile` renders three ways, below.
8. **Placement formatting.** Hidden at Sprout, relative prose at Builder, raw
   grid at Innovator.

### 5.1 Placement formatting

[#143](https://github.com/tayo-boboa/boboalego/issues/143) leaves kit steps with
`placement: null`. The format transform only fires on primitive steps that have
one:

| Band | Output |
|---|---|
| Sprout | Nothing beyond the instruction. |
| Builder | "Two studs in from the left edge." |
| Innovator | `x=2, y=0, layer=1, 1×8, 90°, stud`. |

## 6. Audio

Audio is an **access feature available at every band**, not a Sprout feature.
Sprout simply turns it on by default.

- Every child-facing string has a spoken form. There is no audio-only content,
  so a child in a noisy room or without sound loses nothing.
- The spoken text is the **rendered** string, so sentence splitting and
  vocabulary rules apply to speech too.
- Numbers, colors, and design IDs are spoken as words: "sixteen by sixteen
  plate", not "91405".
- One utterance per child action. No autoplay chains. A stop control is always
  visible.
- Audio state is per child profile, not per plan.
- Icons always carry a text label, so an icon never depends on sound or color.

## 7. Tools and supervision

| Band | Allowed | Never |
|---|---|---|
| Sprout | Nothing sharp, hot, or small. Coach pre-cuts. | Scissors, blades, heat, small parts. |
| Builder | Scissors, tape, glue stick, rubber bands. | Blades, heat, power tools. |
| Innovator | Low-temp glue gun, hand tools, supervised. | Blades, high heat, mains electricity. |

A candidate whose tools exceed the band floor is **hidden**, not greyed out. The
plan records a diagnostic naming the blocked candidate so the coach can see why
a child was not offered it.

## 8. Household material floor

This depends on [#144](https://github.com/tayo-boboa/boboalego/issues/144):

| Band | Household materials |
|---|---|
| Sprout | No tools, nothing under ~3 cm, nothing that needs cutting. |
| Builder | Small parts allowed; scissors and glue stick allowed. |
| Innovator | Everything above, plus supervised low-temp glue gun. |

Choking size is a candidate-level gate, not a sentence in the copy.

## 9. Safety display

One `SafetyProfile` with `hazards[]`, `supervision`, `mitigations[]`, `tools[]`,
`allergens[]`, and `age_floor`. Each band renders it differently:

| Band | Render |
|---|---|
| Sprout | One icon, one short coach sentence, spoken. |
| Builder | The hazard in one sentence, plus the icon. |
| Innovator | The hazard, the mitigation, and why it matters. |

`supervision` is never softened by a band. A `one_to_one` profile renders as
`one_to_one` at every band.

## 10. What does not change

- No score, rank, streak, or progress judgement, at any band.
- Three to five turns, at most twenty minutes, one question at a time.
- A material swap needs no coach confirmation, at any band.
- All eight activity patterns are available at all bands.
- The mechanical signal alarm is a core pattern at all bands. The SPIKE sensor
  variant is opt-in at all bands and always needs a coach.
- Plans are immutable and versioned; the band does not change that.
- No runtime vision, and no model call during render.

## 11. Content lint

A content pack is rejected when any of these fails:

1. A canonical sentence cannot be split under the Sprout cap without losing
   meaning.
2. A step has no Sprout-safe tool variant and no coach-pre-cut path.
3. A choice set has fewer than two authored options.
4. A required vocabulary term has no one-sentence Sprout explanation.
5. A primitive or household candidate exceeds the band floor of every band that
   can reach it.
6. A rendered string has no spoken form.

## 12. What this does not decide

- No new UI layout. The shell renders the transform output.
- No per-band copy authoring; the body stays canonical.
- No change to pattern eligibility or to the seed catalogue.
- No household catalogue contents; that is [#144](https://github.com/tayo-boboa/boboalego/issues/144).
