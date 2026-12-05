# T-050 — Complete Session 5 cross-source pilot records

- **Milestone:** M3
- **Status:** Done — cross-source records and tests complete; annotations coach-signed-off as `reviewed`
- **GitHub issue:** [#55](https://github.com/tayo-boboa/boboalego/issues/55)
- **Parent:** T-047 / #52
- **Depends on:** T-049
- **Spec:** 0014; CIO-02, CIO-11, CIO-12, CIO-16

## What to build

Connect Session 5’s explicitly referenced Engineering Notebook activity, facilitator-video transcript, relevant source-located build records, and approved related links to the Guide-and-slide pilot. Preserve each source’s authority, source-specific locators, approval state, and review status.

## Acceptance criteria

- [x] The referenced Notebook task, Session 5 transcript, relevant build records, and approved related link snapshots are represented when applicable.
- [x] Every unit resolves to its source record and an appropriate page, step, timestamp, or link-section locator.
- [x] Unapproved links are excluded as eligible supplemental content; unavailable or non-applicable source types are explicitly declared.
- [x] Supplemental sources do not silently override Guide authority or become curriculum claims without evidence.
- [x] Unknown, ambiguous, and needs-review information remains explicit.
- [x] The complete cross-source pilot validates through the public ontology loader.

## Closeout evidence

- `data/ontology/session-5.json` contains 27 core content units from T-049/T-050: 12 slides, 2 Engineering Notebook page-16 activity units, 5 Session 5 transcript windows, and 8 Book 2 Bag 7 lift build steps. T-051 adds 9 visual units separately.
- Three new source records with manifest/transcript hashes: `student-engineering-book` (notebook, student task source), `video-5` (transcript, instructional delivery), and `build-text-2` (build, build authority).
- Notebook: `notebook-5#p016#activity-1` and `#activity-2`, page-16 locators, linked to Guide outcomes.
- Transcript: five contiguous windows (`video-5#t01`–`t05`) covering 5.0–269.0 s within the 269 s video, with segment IDs and source-stated durations.
- Build: eight curated Bag 7 lift steps (pages 12–16), each referencing its real `build-text-2` chunk ID and page/step/bag locator.
- Coverage: top-level `coverage` entries for guide, slides, notebook, transcript, build, and link; `link` is `unavailable` because 0 of 99 captured links are approved, so no link units are included.
- Contract extension: `CoverageEntry` (`coverage`) added to the loader, JSON Schema, and contract tests.
- Review status: coach reviewed and signed off the 27 core T-049/T-050 content units; their `review_state` is `reviewed`. T-051 visual interpretations remain `needs_review` until separately signed off. Source-derived text/locators remain traceable to their source records.
- `tests/test_session_5_pilot.py` — 11 tests covering source registration, coverage, unapproved-link exclusion, notebook activities, transcript windows, build-step records, source resolution, locator shape, outcome linkage, reviewed state, and facilitation moves.
- Full suite, Ruff, and strict mypy pass.

## Blocked by

- T-049 — Map Session 5 slides to Guide outcomes and teaching intent. (done)
