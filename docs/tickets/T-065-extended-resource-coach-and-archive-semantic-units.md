# T-065 — Annotate coach practices and archived FIRST comparisons

- **Milestone:** M3
- **Status:** Done
- **GitHub issue:** [#71](https://github.com/tayo-boboa/boboalego/issues/71)
- **Parent:** T-062 / #68
- **Depends on:** T-063 / #70; T-064 / #69
- **Spec:** 0016; ELR-03..ELR-07

## Goal

Make source-located coach/mentor practices available for course-design review
and preserve archived FIRST session/mission intent for comparison without
promoting either into BIOGLOW curriculum.

## Scope

- Annotate meaningful units from mentor interaction tips and volunteer-role
  resources.
- Capture relevant coach-facing Six Bricks adult-role guidance where it is
  distinct from learner activities.
- Annotate meaningful session/activity units from archived Team Meeting
  Guides and Engineering Notebooks; annotate Robot Game missions as
  source-specific comparative units.
- Reuse 0014 semantic distinctions and controlled intent values where they
  fit; retain source audience, locator, extraction method, and review state.
- Keep Guide crosswalks absent unless direct evidence and coach/content-owner
  review support a specific link.

## Acceptance criteria

- [x] Every in-scope source file receives coverage and disposition.
- [x] Each meaningful practice/session/mission unit has a stable ID and exact
  source locator or an explicit residual gap.
- [x] Source-stated intent, skill claims, candidate interpretation, and
  proposed BIOGLOW application are distinct.
- [x] Coach-facing practices are not released as child-facing content.
- [x] Archived sessions/missions retain original season/division and are
  `comparative_only`; no BIOGLOW outcome/session mapping is inferred.
- [x] Visual review is recorded separately from text extraction.
- [x] Rights and approval remain pending until owner/content-owner review.

## Closeout evidence

- `data/ontology/coach-archive-semantic-units.json` covers 17 sources and 246 meaningful units: 16 mentor practices, 66 archived coach sessions, 56 archived learner sessions, 30 robot-game missions, and the related facilitation/reference units.
- 220 archived units are `comparative_only`; 26 coach/reference units are `not_established`. None is `reviewed` or approved.
- Every unit retains source ID/path/hash, exact locator, source intent, inference, what/how/sequence/action, controlled intent candidates, evidence, visual-review state, disposition, and proposed application.
- `src/bioglow/coach_archive_annotations.py` provides deterministic build/load/write seams and validates source registration, locators, hashes, audiences, intent values, archive alignment, coverage, and pending review state.
- `scripts/build_coach_archive_annotations.py` deterministically rebuilds the artifact from the T-063 register and research units.
- `tests/test_coach_archive_annotations.py` — 12 tests covering batch coverage, archive boundaries, coach-only audience, locators/hashes, pending rights, invalid/duplicate units, intent validation, alignment leaks, deterministic rebuild, and deterministic writes.
- Full suite, Ruff, and strict mypy pass. No source approval, manifest change, child-facing release, T-013 ranking change, or T-041 constraint change.

## Blocked by

- T-063 and T-064.
- Owner/content-owner review before any course use or Guide crosswalk.
