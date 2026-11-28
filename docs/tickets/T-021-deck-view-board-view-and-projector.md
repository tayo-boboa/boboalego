# T-021 - Deck view, Board view, and projector

- **Milestone:** M4
- **Status:** Todo
- **GitHub issue:** [#21](https://github.com/tayo-boboa/boboalego/issues/21)
- **Depends on:** T-020, T-018
- **Spec:** 0005 §5; 0003 §8.1; ADR-0009; UX-15..UX-16
- **Estimate:** 1.5 days

## Goal

Render the session guide as fixed-template slides.

## Scope

- Slide types: title, objective, vocabulary, activity, challenge, share, clean-up, coach note.
- Board/Deck toggle; tap to jump.
- Projector mode; timer; read-aloud.
- No auto-advance; 8-14 slides.

## Deliverables

- `web/src/screens/Today.tsx`
- `web/src/components/Slide.tsx`
- `web/src/screens/Projector.tsx`

## Acceptance

- [ ] Every phase renders as slides.
- [ ] No model-generated layout or HTML is used.
- [ ] Projector is readable at 3 m.
- [ ] Offline deck renders from the pack.
