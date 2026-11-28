# ADR-0009: Deck view rendered from plan templates

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

The session guide should be presentable as a deck in the UI. Gemini is good at producing presentation content, and the existing session videos were generated from Google Slides. The owner does not want to produce editable decks manually; the deck is an in-app presentation of the session plan.

## Decision

- The **plan JSON is the single source** for the session guide.
- The UI renders a **deck of fixed-template slides** by deterministically projecting the plan's phases, vocabulary, and minutes.
- Gemini fills the plan content; it **never emits slide layout, HTML, or CSS**.
- Slide types are fixed: title, objective, vocabulary, activity, challenge, share, clean-up, coach note.
- Sprout and Builder use different templates over the same plan.
- Optional illustrations are generated during pack build and cached; never at session time.
- No Google Slides API or PPTX dependency is required for the in-app view.

## Consequences

- Deck rendering is instant, works offline, and is consistent across sessions.
- Accessibility (type size, contrast, captions) is controlled by templates, not generated markup.
- Visual variety is limited to template variants and optional illustrations.
- Changing a slide layout is a code change, not a prompt change.
- A future export to PPTX or Google Slides remains possible because the plan and deck JSON are separate from the renderer.
- The model's output schema must include enough structure for the deck (phases, steps, vocabulary, minutes, audio script).
