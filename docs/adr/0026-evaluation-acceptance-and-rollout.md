# ADR-0026: Success criteria, rollout, and acceptance

- **Status:** Accepted
- **Date:** 2026-12-12
- **Map:** #195 — Assistance evaluation, feedback, and trace map
- **Builds on:** ADR-0018 through ADR-0025

## Context

The evaluation design is complete enough to build, but “done” needs an objective bar. The club laptop is a production surface used by children; evaluation must not become the reason an answer fails, a name leaks, or a coach is stranded without a kill switch.

The project has `pytest` with an `eval` marker, strict `ruff` and `mypy` settings, a PowerShell deployment, and no CI. The map is plan-only, so this decision defines both the release gate and the handoff that closes it.

## Decision

### Two tiers

- **Release acceptance** — hard, objective, and required before capture runs on the club laptop.
- **Pilot success** — soft, measured after two weeks on the eval laptop and used to decide whether to continue and expand content capture.

They are not the same bar. A clean release does not prove adoption, and adoption cannot substitute for privacy and correctness.

### Release acceptance criteria

| ID | Criterion | Pass condition |
|---|---|---|
| AC-1 | Coverage | All nine harness phases emit a trace when capture is on, with the registry id, phase, and version |
| AC-2 | Thumbs | Every payload with `request_id` accepts, changes, and clears a vote; ownership is enforced; off returns 409 |
| AC-3 | Off | No trace writes, no `request_id`/`conversation_id`, no thumbs, no trace DB, no writer thread |
| AC-4 | Content | Default `none`; `redacted` opt-in; refusals store no text; raw mode rejected |
| AC-5 | Privacy | Automated scan and manual export review find no PII, keys, salt, or provider payloads |
| AC-6 | Overhead | p95 ≤ 10 ms and p99 ≤ 25 ms added route time; zero model calls on the capture path |
| AC-7 | Export/replay | A sample export verifies, replays deterministically, and fails on tampering |
| AC-8 | Inspector | Queue, review, delete, and retention work; every coach route returns 403 for a kid session |
| AC-9 | Retention | Startup sweep removes old rows and cascades content, feedback, and reviews |
| AC-10 | Offline | Capture, thumbs, inspector, export, and replay work with the network disabled |

Every criterion maps to a named test or a recorded manual step. “Tested somewhere” is not acceptance.

### Commands

```
pytest
pytest -m eval
ruff check .
mypy src/bioglow
```

- The default suite covers AC-1 through AC-5, AC-8, AC-9, and the replay smoke, with no network and no provider key.
- `pytest -m eval` covers AC-6 and the full replay suite.
- Lint and type checks use the existing strict configuration.
- There is no CI workflow; the acceptance record stores the local command output and the commit hash.

### Manual evidence

Some checks cannot be proven automatically:

- **AC-5** — automated scan plus a human review of one export, recording date, initials, record count, `contains_content`, and file hash.
- **AC-3 at startup** — confirm no trace database file and no writer thread exist while off.
- **AC-10** — one real session with the network disabled, not only a mocked socket.
- **Rollback drill** — one toggle-off and one corrupt-store recovery.
- **Coach usability** — enable capture, review one item, and export in a single sitting.

Manual results name the tester and date. A blank manual row is a failure.

### Pilot success

Two weeks on the eval laptop:

- at least **20 unique fingerprints** reviewed, so the n ≥ 20 reporting floor is meaningful;
- the queue reviewed at least once per session week, without unchecked growth;
- one **export → replay** cycle with verified hashes and a readable report;
- zero PII incidents in reviewed exports;
- no assistance failure or slowdown the coach attributes to capture;
- the coach says the workflow is usable enough to continue, with one free note.

Missing a threshold extends the pilot; it does not fail release. A PII incident is not a pilot miss; it is a stop condition.

### Stop conditions

Stop capture immediately and resume only after a fix and a re-run of the relevant AC:

- PII appears in a trace or export.
- Capture changes or blocks an assistance response.
- The writer circuit opens repeatedly, or the disk fills.
- The coach cannot turn capture off.

### Rollout

1. **Week 1 — eval laptop.** Capture on, content `none`. Run the release gate and one manual PII review; coach starts reviewing the queue.
2. **Week 2 — club laptop, no text.** Capture on, content still `none`. Engineer watches health; coach reviews after the session.
3. **Week 3 — redacted opt-in.** Only after a clean club session and a second PII review. Reversible at any time.
4. **Steady state — monthly.** Export, replay, prune, and read the report.

The engineer owns the gate artifacts. The coach owns the enable/disable decision and the review cadence. No rollout step is automatic, and content capture never leads.

### Documentation

- `README.md` — a short **Assistance evaluation** section: switches, thumbs, coach workspace, export/replay, privacy defaults.
- `docs/ops/assistance-evaluation.md` — runbook: enable, review, export, replay, retention, troubleshoot, rollback.
- `docs/ops/assistance-evaluation-acceptance.md` — the filled acceptance record.
- A one-page coach note: what the thumbs mean, what to review, never type child names, when to switch off.
- ADR links from the map so the record is navigable.

The runbook is the operator source; there is no separate admin manual.

### Required tests

- **Unit:** registry and version computation, record builder, redaction, queue rules, review validation, export canonicalization and hashing, replay comparison.
- **Integration:** all nine routes with `TestClient` and temp databases; on/off; thumbs; review; delete; retention; inspector auth.
- **Fixture:** one checked-in synthetic trace with fixed IDs, timestamps, harness versions, and hashes; no runtime generation and no real child text.
- **Fault:** queue overflow, read-only database, writer exception, shutdown drain, circuit open, runtime toggle.
- **Replay smoke:** three cases spanning slide, Ask, and Game Lab.
- **Tamper:** flip one byte and reorder lines; verification fails for both.

Tests use temp paths, touch no real `data/`, and require no provider key. Replay constructs no provider client and opens no socket.

### Handoff

Five implementation issues mirror the ADRs:

1. **Trace store, registry, and capture seam** — AC-1, AC-3, AC-4, AC-6, AC-9.
2. **Capture switch and coach panel** — AC-3 and the settings API.
3. **Thumbs control and feedback API** — AC-2.
4. **Review queue, inspector, and deletion** — AC-8.
5. **Export/replay, docs, and acceptance** — AC-5, AC-7, AC-10.

Each issue names its ADRs, ACs, tests, and dependencies. Issue 5 owns the acceptance record.

### Closing the map

1. All #195 tickets closed, including the #207 prototype.
2. Five handoff issues created and cross-linked.
3. `docs/ops/assistance-evaluation-acceptance.md` filled and linked from #195.
4. A final map comment lists the ADRs, handoffs, and evidence.
5. Close #195; implementation proceeds outside the map.

No implementation PR is required to close the map. The map promises a complete, testable plan plus handoff.

## Consequences

- “Done” is a checklist, not a feeling, and each item has a named proof.
- Privacy has both automated and human evidence, acknowledging that a scanner cannot prove absence.
- The pilot can extend without weakening the release bar.
- The stop conditions make the coach, not the pipeline, the final authority.
- Content capture is last, so the no-text path proves reliability first.
- Handoff issues carry ACs and ADRs, so implementation cannot silently drop a requirement.
- The absence of CI is acceptable for a laptop project because the record stores exact commands and commit hashes.

## Considered options

- **One combined acceptance and adoption gate.** Rejected: it blocks release on usage and lets privacy depend on adoption.
- **Automated PII proof only.** Rejected: false confidence; a manual review stays.
- **Acceptance by code review alone.** Rejected: the behaviours are runtime and need tests and drills.
- **Skip the pilot.** Rejected: the review workload and usability only appear in use.
- **Enable capture with content from day one.** Rejected: it skips the safest proof step.
- **Add CI for this feature.** Rejected: out of scope; the record plus local commands is proportionate.
- **Require an implementation PR to close the map.** Rejected: the map is plan-only; handoff issues are the deliverable.
- **Automatic rollout.** Rejected: the coach must own when children are captured.
