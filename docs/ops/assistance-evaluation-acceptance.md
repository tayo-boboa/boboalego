# Assistance evaluation acceptance record

- **Status:** automated gate run; manual evidence and pilot pending operator.
- **Plan:** [ADR-0026](../adr/0026-evaluation-acceptance-and-rollout.md)
- **Map:** [#195](https://github.com/tayo-boboa/boboalego/issues/195)
- **Record date:** 2026-12-12
- **Commit:** `50624cb` (automated run); feature work landed in `88ae98f`, `4ffb684`, `5483bd7`, `1c0bbd0`, `85dae5f`, `02ec508`, `50624cb`
- **Tester / initials:** automated run, local Windows laptop, Python 3.12

A blank cell is a failure. Do not paste partial evidence; rerun the command.

## Commands

Record the exact commands and their final result. There is no CI; this record is the proof.

| Command | Result | Notes |
|---|---|---|
| `pytest` | ✅ `1445 passed, 1 skipped, 162 subtests passed` in 425 s | Covers AC-1–AC-5, AC-8, AC-9, replay smoke. The one skip is pre-existing and unrelated. |
| `pytest -m eval` | ✅ `16 passed, 1430 deselected` in 36 s | AC-6 overhead gate, the checked-in replay fixture, and the no-network proof |
| `ruff check .` | ✅ `All checks passed!` | Strict configuration |
| `mypy src/bioglow` | ❌ `40 errors in 13 files` | All 40 are pre-existing in unrelated ingest/ontology/supplement modules. Every module touched by this work is clean under `mypy`. Open item, see below. |
| `npm run lint && npm run typecheck && npm run build` | ✅ clean | Coach workspace and thumbs UI |

## Release acceptance

| ID | Criterion | Evidence (test or manual step) | Result |
|---|---|---|---|
| AC-1 | Coverage | `test_assistance_registry.py` (nine keys, routes exist); `test_assistance_trace.py::test_all_nine_harness_keys_are_captured`, `test_registry_routes_exist_on_the_app` | ✅ Pass |
| AC-2 | Thumbs | `test_assistance_feedback.py` (9): 409 when off, 404 unknown/foreign, 422 invalid, up→down→clear, idempotent delete, last-write-wins, 503 storage failure, cascade, response path unaffected | ✅ Pass |
| AC-3 | Off | `test_assistance_trace.py::test_capture_off_has_no_identifiers_and_no_store`; `test_assistance_switch.py::test_off_stops_the_writer_thread`, `test_delete_restores_environment_defaults`, `test_off_keeps_existing_traces` | ✅ Pass |
| AC-4 | Content | `test_assistance_trace.py::test_default_content_mode_stores_no_text`, `test_redacted_mode_stores_only_redacted_text`, `test_refusals_store_no_text_even_when_redacted`, `test_redaction_removes_links_names_and_places`; `test_assistance_switch.py::test_raw_content_mode_is_rejected`; feedback notes are short, redacted at write and again at export (ADR-0027, `test_assistance_feedback.py`, `test_assistance_export.py`) | ✅ Pass |
| AC-5 | Privacy | Automated: `test_assistance_export.py::test_export_contains_no_forbidden_fields`, redaction cases above. Human export review still owed. | ⚠️ Automated pass; manual owed |
| AC-6 | Overhead | `test_assistance_overhead.py`: worst key 0.63 ms p95 / 1.23 ms p99 (median of five batches of 40) against the 10 ms / 25 ms gate, both content modes; `test_capture_never_calls_a_model` proves no network client on the capture path | ✅ Pass |
| AC-7 | Export/replay | `test_assistance_export.py` (13): dedup + aggregation, manifest/verify, redacted content, tamper detection, reorder detection, deterministic replay, version drift, regression-case match, list/prune, coach-only endpoint, filters. `test_assistance_replay_smoke.py` (3) replays the checked-in synthetic fixture across slide, Ask, and Game Lab, deterministically, and fails on a flipped byte. CLI smoke on a throwaway store: export exit 0 (2 records, `contains_content=redacted`), `--list` exit 0, replay exit 0 (0 fail, 2 needs_review, report written), `--prune` without `--confirm` exit 2. | ✅ Pass |
| AC-8 | Inspector | `test_coach_traces.py` (16): 403 for kid/no cookie, empty state, severity ordering, newest-first + summary, filters, cursor paging, detail, review save, skip needs reason, invalid values, 409 gone, delete cascade, filtered/all delete, retention window, delete with capture off | ✅ Pass |
| AC-9 | Retention | `test_assistance_trace.py::test_retention_sweep_cascades`, `test_additive_review_table_is_recreated_for_existing_stores`; `test_coach_traces.py::test_retention_hides_old_rows_in_the_query` | ✅ Pass |
| AC-10 | Offline | Manual: one real offline session with capture, thumbs, inspector, export, replay and the network disabled. | ⏳ Owed |

## Manual evidence

| Check | Tester | Date | Result |
|---|---|---|---|
| PII review of one export (record count, `contains_content`, file hash, notes) | _pending_ | _pending_ | _pending_ |
| Startup with capture off (no DB file, no writer thread) | _pending_ | _pending_ | _pending_ |
| One real offline session (not a mocked socket) | _pending_ | _pending_ | _pending_ |
| Rollback drill: toggle off, then corrupt-store recovery | _pending_ | _pending_ | _pending_ |
| Coach usability: enable, review one item, export in one sitting | _pending_ | _pending_ | _pending_ |

## Open items before the release gate

1. **Repo-wide `mypy src/bioglow` is not clean.** 40 errors exist in 13 modules
   that predate this work (`ingest/xlsx.py`, `supplement_index.py`,
   `build_guide_semantics.py`, `book2_inventory.py`, `supplement_eval.py`,
   `acceptance.py`, and others). AC-1–AC-10 code is clean. Either fix the
   backlog or amend ADR-0026 to scope the command; do not record a false pass.
2. **AC-5 and AC-10 rely on the manual rows above.** The automated halves pass.
3. **Pilot is a separate soft gate.** It starts only after this record is signed.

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

- Engineer: _pending_ (automated rows complete; manual rows and the mypy backlog outstanding)
- Coach: _pending_
