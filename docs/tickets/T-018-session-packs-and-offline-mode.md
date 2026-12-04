# T-018 - Session packs and offline mode

- **Milestone:** M3
- **Status:** Todo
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

- [ ] 20 packs exist and validate against the schema.
- [ ] Offline mode serves a pack with no LLM call.
- [ ] Invalidation triggers on content or profile change.
- [ ] Banner appears within 1 s.

## Related part-image work (spec 0012 / #43)

- Offline packs include `large_512` by default; `xl_1024` is optional and counted against the pack budget (PIA-11).
