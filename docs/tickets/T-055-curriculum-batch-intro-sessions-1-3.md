# T-055 — Release the intro and Sessions 1–3 content batches

- **Milestone:** M3
- **Status:** Done — intro and Sessions 1–3 batch released with text coverage; transcript, visual, build, and link gaps explicit
- **GitHub issue:** [#62](https://github.com/tayo-boboa/boboalego/issues/62)
- **Parent:** Spec 0015 / #60
- **Blocked by:** #53 — content ontology 1.1 and batch eligibility seam
- **Spec:** 0015; CORP-01..CORP-06, CORP-12, CORP-18..CORP-20, CORP-23

## What to build

Let course authors and eligible child-facing consumers use source-grounded
content from the intro deck and Sessions 1–3. Each releasable session batch
keeps Guide outcomes, source authority, audience, and meaningful visuals clear.

## Acceptance criteria

- [x] Every slide in the intro and Sessions 1–3 has its required pedagogical
  intent and a supported Guide outcome link or explicit no-direct-outcome state.
- [x] Relevant notebook tasks, transcript windows, and Team/coach source units
  are included when the source inventory shows they apply.
- [x] Team/coach units have coach audience; no unit gets learner audience by
  inference.
- [x] Meaningful visual regions have stable locators and reviewed messages;
  decorative visuals have no invented meaning.
- [x] Source conflicts, unsupported mappings, and unavailable sources remain
  explicit.
- [x] Each session batch passes through the public eligibility boundary and
  retains source locators, audience, and suppression reasons.
- [x] Coverage is reported per source and unit; this batch is not labelled
  complete-corpus coverage.
- [x] T-013 ranking and T-041 game constraints do not change.

## Progress

- `data/ontology/intro-sessions-1-3.json` is a 1.1 batch with 12 sources, 3 sessions, 7 Guide outcomes, and 59 units.
- All 52 intro/Session 1–3 slides have reviewed intent, sequence role, learner action, and a Guide outcome or explicit no-direct-outcome rationale. The 14 intro slides are coach-facing and explicitly unmapped.
- Every Session 1–3 source audience is explicit: Slides 1–3 and the Engineering Notebook are `learner`; the intro deck, Guide, and Team planning sources are `coach`.
- Notebook pages 8, 11, 12, 13, and 30 are included with page/chunk locators. Team reviewing-flowchart and scope-sequence pages 1 are included as coach planning references.
- Transcript coverage is `unavailable` because no facilitator-video transcripts were extracted; build coverage is `not_applicable`; link and vision coverage are `needs_review`. No visual region or unapproved link claims were invented.
- The slides coverage reason explicitly says Sessions 4–10 are outside this batch.
- `tests/test_intro_sessions_1_3_ontology.py` verifies loading, audiences, outcomes, slide completeness, coverage gaps, child/course release behavior, and independent per-source release.
- `scripts/build_intro_sessions_1_3_ontology.py` deterministically regenerates the batch from existing chunks and the manifest hashes.
