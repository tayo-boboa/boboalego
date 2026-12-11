# 0005 — User Experience Specification

- **Status:** Complete — ready for tickets
- **Version:** 1.1
- **Date:** 2026-12-03
- **Depends on:** design §4, §10, ADR-0004, ADR-0010; spec 0011
- **Umbrella requirements:** FR-01–FR-05, FR-09–FR-10, FR-14, FR-20, NFR-07

## 1. Principles

1. **One task per screen.** A child should never wonder what to tap next.
2. **Audio is a first-class path.** Every answer and step can be read aloud.
3. **No dead ends.** Every error, block, or offline state offers a next action.
4. **Big and calm.** Large targets, generous spacing, no decorative motion.
5. **The coach is always reachable.** "Ask your coach" is a valid outcome, not a failure.

## 2. Breakpoints

| Surface | Viewport | Layout |
|---|---|---|
| Kiosk laptop | 1280×800+ | Two-column where useful; projector toggle |
| 13" laptop (optimal) | 1280–1440×800–900 | Two-column session/build board |
| iPad 10–11" (minimum) | 820–1180×820–1180 | Single column; stack build image and steps |
| Phone | 360–430 | Single column, sticky mic |

Touch targets ≥ 44 px. Body text ≥ 18 px on tablet/laptop, ≥ 16 px on phone.
The app must not require horizontal scrolling at 820 px wide.

## 3. Entry

**Purpose:** identify the team and the child without accounts.

- Team code field (large, numeric or short phrase).
- On success: avatar grid, 4 default, up to 12, each with icon, nickname, age band.
- **Visitor option:** same team code, no avatar selection. Visitors can open
  session boards, games, and builds; avatars, profiles, and saved projects stay
  private to the team.
- Coach gear icon opens the PIN screen.
- Error: "That code didn't work. Ask your coach."
- Offline: allow entry if a cached pack exists; show an offline badge.

## 4. Home

Four large cards plus the avatar chip:

1. **Today** — current session.
2. **Ask** — voice or text question.
3. **Idea Lab** — project ideas and "Make it mine".
4. **Our Projects** — gallery and upload.

The avatar chip reopens the avatar picker. The coach gear is hidden from the kid layout unless long-pressed.

## 5. Deck view (Today)

Two presentations of the same plan:

- **Deck:** one fixed-template slide at a time; default for sessions and projector.
- **Board:** compact step cards for quick scanning; tapping a card jumps to its slide.

Deck slides are derived deterministically from the plan (`0003` §8.1). Gemini supplies content, never layout.

| Slide | Content |
|---|---|
| Title | Session number, title, mode, total time |
| Objective | "I can…" statements |
| Vocabulary | 2–3 terms with a picture cue |
| Activity | Phase, minutes, up to 4 steps, materials chips |
| Challenge | One prompt, large type |
| Share | 2–3 reflection questions |
| Clean-up | Checklist |
| Coach note | Timing and citations; coach view only |

- Header: session number and title, mode badge, total time, Board/Deck toggle.
- Each slide: "Read to me", timer where relevant, progress dots.
- Navigation: tap arrows or swipe; no auto-advance.
- A phase with more than 4 steps continues on a second slide.
- Footer: "Ask about this slide" and "Projector".
- Empty state: "Your coach hasn't built this session yet."
- Offline: cached deck, banner "Offline — saved plan".

### Projector mode

- Full-screen current slide only.
- Type ≥ 40 px; timer ≥ 72 px.
- No navigation, no avatar, no mic.
- Exit with a corner long-press or Esc.

### Build Mode

- Reached from an activity slide when the session includes a build book.
- Left: original page image, zoomable. Right: source-located step text and extracted part/action/relationship facts; optional reviewed visual observations are distinguished from source text.
- Displays Book/Bag/page markers when detected.
- "Read to me" and "Check with coach" actions.
- Low-confidence steps show: "Check the page image with your coach."
- Build Mode reads stored build records and does not invoke a vision model at runtime; unavailable or unresolved facts remain visibly uncertain.

## 6. Ask

- Large circular mic button, press-and-hold, 15 s maximum.
- Three suggested questions from the current session.
- Live transcript preview before sending; "Send" and "Cancel".
- Answer card: text, optional picture, "Read to me", "Tell me more".
- Tap-to-choose fallback: six question chips, always visible.
- Blocked: refusal card with a next action; no links.
- Offline: "I can only show saved answers right now" plus retrieved excerpts.
- Low confidence: "Ask your coach" card.

## 7. Idea Lab

- Idea cards: title, one-line concept tie, materials chips, minutes, difficulty.
- `extra` ideas show a small "Extra idea" label.
- Actions: "Read it", "Make it mine".
- Materials chips reflect the team inventory; missing materials are never suggested.
- Empty state: "No ideas yet. Try a session topic."

## 8. Co-creation ("Make it mine")

- One question per screen, 2–3 large choice buttons.
- Progress indicator: 3–5 steps.
- The child can go back one step.
- Final screen: game card with rules, materials, win condition, "Save to my projects".
- WIP limit: if the child has two open items, show "Finish or park one first" with the two items listed.

## 9. Our Projects

- Gallery cards: thumbnail, title, session, date, approval badge.
- Only coach-approved clips appear in the kid gallery.
- Empty state: "No projects yet. Build something and record it!"
- Upload button opens the upload flow.

## 10. Upload

1. Record (webcam) or choose a file.
2. Trim to ≤2 minutes.
3. Title, session, skills (chips).
4. Preview.
5. "Send to coach for approval."

Constraints: ≤2 minutes, ≤100 MB, MP4/WebM/MOV. Client-side trim where supported; server-side fallback.

## 11. Editor

- Trim bar with start/end handles.
- Caption list with timestamps; auto-generated, editable.
- Title card: text, colour, icon.
- Preview player.
- "Export" with progress and failure states.
- v1: trim, captions, title card. v1.1: one transition.

## 12. Coach

- PIN entry, 5 attempts then 15-minute lockout.
- Dashboard: ingest status, OCR flags, chunk counts, failed links.
- Sources: pending approvals, approve/reject with reason.
- Members: add/edit/disable avatars, max 12, mode override.
- Team: name, materials inventory, retention, monthly cap.
- Projects: approve/unpublish/delete.
- Logs: blocked events by severity.
- Packs: regenerate session, build offline pack.

## 13. States

Every screen defines: loading, empty, error, offline, blocked, success.

| State | Rule |
|---|---|
| Loading | Skeleton or spinner ≤ 2 s; then progress text |
| Empty | One sentence plus one action |
| Error | Plain-language message, retry, "ask your coach" |
| Offline | Banner, cached content, no generation |
| Blocked | Refusal card, next action, no links |
| Success | Confirmation and the next step |

## 14. Voice rules

- Push-to-talk only; no wake word, no always-on mic.
- Show a recording indicator and a cancel control.
- 15 s maximum; auto-stop.
- Transcript preview before sending; the child can retry.
- No audio stored; transcript text only.
- TTS: warm neutral voice, adjustable speed (0.9×, 1.0×), captions always visible.

## 15. Sprout vs Builder

| Element | Sprout (5–7) | Builder (8–12) |
|---|---|---|
| Answer length | ≤2 sentences | ≤4 sentences + steps |
| Vocabulary | Plain, one idea | Term + short definition |
| Controls | Picture-first, larger | Text-first, denser |
| Ask fallback | 6 picture chips | 6 text chips |
| Steps per card | 1–2 | 2–4 |
| Citations | Hidden | Hidden (coach only) |

## 16. WIP limit UX

- Show two slots: "Working on" and "Also open".
- A third start is blocked with: "You have two things open. Finish one or park one."
- Actions: Finish, Park, Cancel.
- Coach override is available only in coach view.

## 17. Accessibility

- Contrast ≥ 4.5:1 for body text.
- No colour-only meaning; pair with icon or text.
- Visible focus rings; keyboard path for coach screens.
- Captions for all audio.
- Prefers-reduced-motion respected.
- Screen-reader labels on all controls.

## 18. Design tokens

| Token | Value |
|---|---|
| `--bg` | warm off-white |
| `--ink` | near-black |
| `--leaf` | deep green (primary) |
| `--sun` | amber (accent) |
| `--sky` | soft blue (info) |
| `--alert` | warm red (blocked) |
| Radius | 12 px cards, 999 px pills |
| Spacing | 4, 8, 12, 16, 24, 32 |
| Type | 18/22/28/40/72 px scale |

Final palette and typeface are an open item (M4.2).

## 19. Acceptance criteria

| ID | Criterion |
|---|---|
| UX-01 | A child can reach Today, Ask, Idea Lab, and Projects in one tap from Home |
| UX-02 | Every screen has loading, empty, error, offline, and blocked states |
| UX-03 | Projector mode is readable at 3 m and exits without a keyboard |
| UX-04 | Push-to-talk records only while pressed and shows a cancel control |
| UX-05 | Transcript preview appears before sending |
| UX-06 | Sprout answers never exceed two sentences |
| UX-07 | WIP limit blocks the third item with Finish/Park/Cancel |
| UX-08 | Build Mode shows the page image beside the step text |
| UX-09 | Coach can approve a source and a project in ≤3 taps |
| UX-10 | All touch targets ≥44 px; contrast ≥4.5:1 |
| UX-11 | Offline banner and cached plan appear within 1 s |
| UX-12 | No kid screen displays a URL |
| UX-13 | Avatar entry supports 4 defaults and up to 12 |
| UX-14 | Coach PIN lockout works after 5 failures |
| UX-15 | Deck is derived from the plan with no model-generated layout or HTML |
| UX-16 | Deck contains every phase, 8–14 slides, and never auto-advances |
