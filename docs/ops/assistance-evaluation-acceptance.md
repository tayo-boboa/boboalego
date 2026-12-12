# Assistance evaluation acceptance record

- **Status:** template — awaiting implementation. Filled by [#212](https://github.com/tayo-boboa/boboalego/issues/212) before the club-laptop release gate.
- **Plan:** [ADR-0026](../adr/0026-evaluation-acceptance-and-rollout.md)
- **Map:** [#195](https://github.com/tayo-boboa/boboalego/issues/195)
- **Record date:** _not yet run_
- **Commit:** _not yet run_
- **Tester / initials:** _not yet run_

A blank cell is a failure. Do not paste partial evidence; rerun the command.

## Commands

Record the exact commands and their final result. There is no CI; this record is the proof.

| Command | Result | Notes |
|---|---|---|
| `pytest` | _pending_ | Covers AC-1–AC-5, AC-8, AC-9, replay smoke |
| `pytest -m eval` | _pending_ | Covers AC-6 and the full replay suite |
| `ruff check .` | _pending_ | Strict configuration |
| `mypy src/bioglow` | _pending_ | Strict configuration |

## Release acceptance

| ID | Criterion | Evidence (test or manual step) | Result |
|---|---|---|---|
| AC-1 | Coverage | All nine harness phases emit a trace with id, phase, version | _pending_ |
| AC-2 | Thumbs | Every `request_id` payload accepts, changes, clears; ownership enforced; off returns 409 | _pending_ |
| AC-3 | Off | No trace writes, no identifiers, no thumbs, no trace DB, no writer thread | _pending_ |
| AC-4 | Content | Default `none`; `redacted` opt-in; refusals store no text; raw rejected | _pending_ |
| AC-5 | Privacy | Automated scan plus human export review | _pending_ |
| AC-6 | Overhead | p95 ≤ 10 ms, p99 ≤ 25 ms; zero model calls on the capture path | _pending_ |
| AC-7 | Export/replay | Sample export verifies, replays deterministically, fails on tampering | _pending_ |
| AC-8 | Inspector | Queue, review, delete, retention work; kid sessions get 403 | _pending_ |
| AC-9 | Retention | Startup sweep removes old rows and cascades content, feedback, reviews | _pending_ |
| AC-10 | Offline | Capture, thumbs, inspector, export, replay with network disabled | _pending_ |

## Manual evidence

| Check | Tester | Date | Result |
|---|---|---|---|
| PII review of one export (record count, `contains_content`, file hash) | _pending_ | _pending_ | _pending_ |
| Startup with capture off (no DB file, no writer thread) | _pending_ | _pending_ | _pending_ |
| One real offline session (not a mocked socket) | _pending_ | _pending_ | _pending_ |
| Rollback drill: toggle off, then corrupt-store recovery | _pending_ | _pending_ | _pending_ |
| Coach usability: enable, review one item, export in one sitting | _pending_ | _pending_ | _pending_ |

## Pilot (separate, soft)

Two weeks on the eval laptop. Recorded after release acceptance passes.

| Measure | Target | Result |
|---|---|---|
| Unique fingerprints reviewed | ≥ 20 | _pending_ |
| Queue reviewed at least weekly | no unchecked growth | _pending_ |
| Export → replay cycle | verified hashes, readable report | _pending_ |
| PII incidents | 0 | _pending_ |
| Capture-attributed failures or slowdowns | none | _pending_ |
| Coach verdict | usable enough to continue | _pending_ |

## Stop conditions

If any of these occur, stop capture immediately and rerun the relevant AC after a fix.

- [ ] PII appears in a trace or export.
- [ ] Capture changes or blocks an assistance response.
- [ ] The writer circuit opens repeatedly, or the disk fills.
- [ ] The coach cannot turn capture off.

## Sign-off

- Engineer: _pending_
- Coach: _pending_
