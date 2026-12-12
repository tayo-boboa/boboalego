# ADR-0027: Short feedback notes with voice dictation

- **Status:** Accepted
- **Date:** 2026-12-12
- **Map:** #195 — Assistance evaluation, feedback, and trace map
- **Amends:** ADR-0022 (thumbs semantics), ADR-0023 (no free text in v1)

## Context

The binary thumb answers “did this help?” but not “why”. Coaches reviewing the
queue needed the child's own words, and the coach needed somewhere to record
what should change. ADR-0022 kept the child interface to one question and
ADR-0023 banned free text to avoid turning evaluation into a PII collection
surface.

Both can be preserved with a narrow, redacted note. Children already use
push-to-talk in Ask, so dictating a note is familiar on the club laptop and
requires no new hardware.

## Decision

### Child note

- Optional, offered only **after** a thumb is chosen. No note without a vote.
- Maximum **140 characters**; a live counter is shown.
- Can be typed or dictated with the existing push-to-talk control, which
  appends the browser transcript to the note.
- Stored in `assistance_feedback.note` (additive column) alongside the vote.
- **Redacted at write** with the same redactor used for trace content, then
  redacted again at export. Raw text is never stored.
- Identity stays as it already was: avatar nickname, coach, or visitor. The UI
  never asks for a name, school, or address, and the help text tells the child
  not to type them.
- Requires evaluation capture to be on, because thumbs already do. Turning
  capture off hides the whole control.
- Changing the thumb keeps the note; clearing the thumb deletes vote and note.

### Coach note

- Optional, maximum **2000 characters**, stored in `run_reviews.note`.
- Available on save and on skip; typed or dictated.
- Stored locally as written so the coach can re-read it; **redacted at export**
  so a dataset never carries a child's name typed by mistake.

### Export

- Each record gains `notes: {child, coach}` with the newest non-empty values,
  both redacted.
- `contains_content` becomes `redacted` when any note is present, even if trace
  content mode is `none`.
- The manual PII review in the release gate covers notes as well as content.

## Consequences

- Redaction is best-effort. A determined child can still describe themselves
  without triggering a pattern; this is why notes are short, why the helper
  text warns, and why the coach can delete a run.
- Notes are text, so “content mode none means no text” becomes “no prompt or
  answer text; feedback notes are opt-in, short, and redacted”. The runbook and
  the privacy statement say exactly this.
- Voice dictation depends on the browser's speech recognition; if it is
  unavailable the note remains typable. No audio is recorded or stored.

## Alternatives rejected

- A free-text box with no redaction or length limit: unacceptable PII surface.
- A coach-only note: useful, but loses the child's reason for a down vote.
- A structured tag menu only: cheap and safe, but does not carry the specific
  detail a coach needs to fix an answer.
