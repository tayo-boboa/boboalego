# T-021 - Deck view, Board view, and projector

- **Milestone:** M4
- **Status:** In Progress
- **GitHub issue:** [#21](https://github.com/tayo-boboa/boboalego/issues/21)
- **Depends on:** T-020, T-018
- **Spec:** 0005 §2, §5; 0003 §8.1; ADR-0009; UX-15..UX-16
- **Estimate:** 3 days (expanded UI/backend contract)

## Goal

Render the curriculum and Game Lab surfaces as fixed-template boards. The
session board owns the 10 curriculum sessions; the Game Lab build board shares
the visual/parts layout but accepts free-style game text.

## Scope

- Two top-level categories: **Sessions** and **Game Lab**.
- 10 session boards derived from slide decks, session ontology, build maps, and
  the supplemental registry.
- Slide types: title, objective, vocabulary, activity, challenge, share,
  clean-up, coach note, career, legal.
- Board/Deck toggle; tap to jump.
- Projector mode; timer; read-aloud.
- Build board: page reader, build-page navigation, Assistance sidebar, and
  parts in an expandable bottom drawer.
- Animated GIF illustration layer where a session/build has one; page view is
  the fallback when a supplement has no illustration yet.
- Illustration files live in `web/public/media/illustrations-animation/`:
  Animal Alarm (`step-XX.gif`), Book 1/2 (`page-XX.gif`), and Treehouse
  (`step-XX.gif`). The build board maps the current page to its GIF and falls
  back to the PDF page when absent.
- Phase-strip GIFs cycle PREPARE → ASSEMBLE → VERIFY. `scripts/render_assemble_gifs.py`
  re-exports them with only the ASSEMBLE-active frames into
  `web/public/media/illustrations-animation-assemble/`, which the API prefers so
  the animation always plays under the assembly step. GIFs without a tab strip
  are copied unchanged, making the export a complete served set; the original
  phase-strip folders are gitignored and regenerated locally.
- High-resolution on-demand PDF page rendering with zoom/pan, fit-width, and
  full-screen reader.
- Engineering notebook page: page text/image plus a kid-friendly ruled typing
  notepad. It appears when the current session slide references that page.
- Assistance is the right sidebar; the core build link sits inside the slide.
- Four additional fun builds per session are defined in
  `data/ontology/session-supplements.json`.
- An expandable Additional Fun Build drawer sits at the bottom of each session
  board and links directly to the four build boards.
- Supplemental builds do not get notebook pages; notebook pages stay with
  session slides.
- Game Lab: free-style text entry, build list, and the same build-board layout.

## Slide media

- `scripts/render_deck_slides.py` converts each session PPTX through
  LibreOffice to PDF, then renders every slide page to PNG at 150 DPI under
  `data/media/deck-slides/`.
- The session API serves a rendered slide at
  `/api/sessions/{number}/slides/{slide}/image`.
- The deck prefers the full slide render; extracted PPTX media and slide text
  remain the fallback.
- Build buttons are gated by the activity’s build steps, not by guessing from a
  branding image. Slide 2 of Session 1 is discussion only and has no build link.

## Responsive contract

- **Minimum:** iPad 10–11", 820×1180 portrait and 1180×820 landscape.
- **Optimal:** 13" laptop, 1280×800 to 1440×900.
- No horizontal scrolling at 820 px.
- Deck and board are single-column on iPad portrait; build image/steps stack.
- Two-column build board only at ≥1180 px.
- Touch targets ≥44 px; body text ≥18 px; no hover-only controls.

## Deliverables

- `src/bioglow/session_catalog.py`
- `src/bioglow/notebook.py`
- `src/bioglow/api/routes_sessions.py`
- `web/src/screens/Sessions.tsx`
- `web/src/screens/SessionBoard.tsx`
- `web/src/screens/BuildBoard.tsx`
- `web/src/screens/GameLab.tsx`
- `web/src/components/Slide.tsx`
- `web/src/components/Notebook.tsx`
- `web/src/screens/Projector.tsx`

## Acceptance

- [x] Every session renders a board/deck from reviewed source data.
- [x] Every build board loads page visuals and available parts.
- [x] Session GIF illustrations load in the build board when present.
- [x] Phase-strip GIFs are re-exported with ASSEMBLE active.
- [x] PDF page reader supports zoom, pan, fit-width, full-screen, and page nav.
- [x] Notebook pages load beside a ruled typing notepad.
- [x] Each session has exactly four additional fun builds.
- [x] The expandable Additional Fun Build drawer links all four build boards.
- [x] Session and build advice occupies the right sidebar.
- [x] Build parts sit in an expandable bottom drawer.
- [x] Game Lab accepts free-style text and opens the same build board.
- [x] No model-generated layout or HTML is used.
- [x] Projector is readable at 3 m.
- [x] iPad 10–11" portrait/landscape has no horizontal overflow.
- [x] 13" laptop shows the optimal two-column build board.
