# T-059 — Release Sessions 8–10 content batches

- **Milestone:** M3
- **Status:** Done — Sessions 8–10 text batch released; transcript, visual, and link gaps explicit
- **GitHub issue:** [#64](https://github.com/tayo-boboa/boboalego/issues/64)
- **Parent:** Spec 0015 / #60
- **Blocked by:** #53 — content ontology 1.1 and batch eligibility seam
- **Spec:** 0015; CORP-01..CORP-06, CORP-12, CORP-18..CORP-20, CORP-23

## What to build

Let course authors and eligible child-facing consumers use source-grounded
content from Sessions 8–10. Keep each session as a separately releasable batch
with its own coverage and Guide crosswalk.

## Acceptance criteria

- [x] Every slide has the required pedagogical intent and a supported Guide
  outcome link or explicit no-direct-outcome state.
- [x] Relevant notebook tasks, transcript windows, Team/coach units, and visual
  regions are included when source evidence supports them.
- [x] Source authority and audience are preserved; coach-only material is not
  eligible for child-facing output.
- [x] Conflicts, missing crosswalks, and unavailable sources remain explicit.
- [x] Each session batch passes through the public eligibility boundary and
  retains source locators and suppression reasons.
- [x] Coverage is reported per source and unit; partial batches are not called
  complete-corpus coverage.
- [x] T-013 ranking and T-041 game constraints do not change.

## Progress

- `data/ontology/sessions-8-10.json` is a 1.1 batch with 10 sources, 3 sessions, 7 Guide outcomes, and 40 units.
- All 34 Session 8–10 slides have reviewed intent, sequence role, learner action, and a Guide outcome or explicit no-direct-outcome rationale.
- Slides and notebook pages are `learner`; Guide and Team planning sources are `coach`.
- Notebook pages 22, 25, 26, and 27 are included. Notebook page 23 is absent from the current extraction and is called out in coverage.
- Team reviewing-flowchart and scope-sequence page 1 are included as coach planning references.
- Transcript coverage is `unavailable`; build is `not_applicable`; link and vision coverage are `needs_review`. No transcript, build, visual, or unapproved link claims were invented.
- Slides coverage explicitly says the intro and Sessions 1–7 are outside this batch.
- `tests/test_sessions_8_10_ontology.py` verifies loading, outcomes, slide completeness, audience boundaries, coverage gaps, child/course release, and independent per-session release.
- `scripts/build_sessions_8_10_ontology.py` deterministically regenerates the batch from existing chunks and manifest hashes.
