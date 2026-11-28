# T-022 - Ask, push-to-talk voice, and TTS

- **Milestone:** M4
- **Status:** Todo
- **GitHub issue:** [#22](https://github.com/tayo-boboa/boboalego/issues/22)
- **Depends on:** T-020, T-014
- **Spec:** 0005 §6, §14; 0004 SAF-C10..SAF-C11; NFR-01
- **Estimate:** 1.5 days

## Goal

Let a child ask by voice or text and hear a grounded answer.

## Scope

- Press-and-hold mic, 15 s max, cancel.
- Transcript preview before send.
- Answer card, read-aloud, tell me more.
- Tap-to-choose fallback.
- No audio retention.

## Deliverables

- `web/src/screens/Ask.tsx`
- `src/bioglow/api/routes_voice.py`
- `tests/test_voice.py`

## Acceptance

- [ ] Answer p95 < 5 s online.
- [ ] Audio is never written to disk.
- [ ] Transcript preview appears before sending.
- [ ] No URL appears in the answer.
