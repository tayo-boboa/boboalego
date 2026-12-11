# T-018 - Session packs and offline mode

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#18](https://github.com/tayo-boboa/boboalego/issues/18)
- **Depends on:** T-016
- **Spec:** 0003 §8; 0009 §6; RET-10
- **Estimate:** 0.75 day

## Goal

Pre-generate 20 session packs and serve them offline.

## Scope

- 10 sessions x 2 modes.
- Plan JSON plus derived deck JSON.
- Cache key and invalidation rules.
- Offline retrieval-only answers; banner.

## Deliverables

- `scripts/packs.py`
- `data/packs/{session}-{mode}.json`
- `tests/test_packs.py`

## Acceptance

- [x] 20 packs exist and validate against the schema.
- [x] Offline mode serves a pack with no LLM call.
- [x] Invalidation triggers on content or profile change.
- [x] Banner appears within 1 s.

## Related part-image work (spec 0012 / #43)

- Offline packs include `large_512` by default; `xl_1024` is optional and counted against the pack budget (PIA-11).

## Closeout evidence

- `src/bioglow/packs.py` builds deterministic packs from `session_detail()`
  without a model call. Each pack contains the plan, derived deck, suggested
  questions, three ideas, vocabulary card, citations, and part-image assets.
- `scripts/packs.py` writes all 20 `data/packs/{session}-{mode}.json` files and
  supports `--check`, `--sessions`, `--modes`, and `--include-xl`.
- The plan timeline always sums to 75 minutes. The deck follows the required
  title → objective → vocabulary → activities → share → cleanup → coach-note
  order, stays between 8 and 14 slides, and caps steps at 3 (sprout) or 4
  (builder).
- Pack keys use `(session, mode, content_version)`; `content_version` is a hash
  of the session detail plus the pack-builder version. `profile_hash` covers the
  mode and age band. `pack_is_current()` invalidates on either change.
- `large_512` part images are included by default. `xl_1024` is opt-in via
  `--include-xl` and recorded with byte counts and a `within_budget` flag against
  the PIA-11 limits (40 MB / 110 MB).
- `GET /api/packs` lists packs and status; `GET /api/packs/{session}/{mode}`
  serves a cached pack. `GET /api/health` now reports `offline` and pack status.
- `Settings.offline` comes from `BIOGLOW_OFFLINE`. When set, the assistance
  endpoints skip provider generation and return the deterministic guide reply.
- The web app parses the health payload, shows an offline banner within the 1 s
  health timeout, and offers a Retry action.
- `tests/test_packs.py` covers 20-pack generation, schema/deck/timeline rules,
  content and mode invalidation, cached pack serving, offline assistance with a
  generator that would fail if called, health reporting, missing packs, and
  `large_512`/`xl_1024` budgets.
