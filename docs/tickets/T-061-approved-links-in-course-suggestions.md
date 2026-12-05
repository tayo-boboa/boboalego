# T-061 — Use approved link sections in course suggestions

- **Milestone:** M3
- **Status:** Done — approved link sections released through a consumer seam; unapproved and changed sections stay suppressed
- **GitHub issue:** [#67](https://github.com/tayo-boboa/boboalego/issues/67)
- **Parent:** Spec 0015 / #60
- **Blocked by:** #53 — content ontology 1.1 and batch eligibility seam; T-057 — canonical link candidates
- **Spec:** 0015; CORP-05..CORP-06, CORP-15..CORP-20, CORP-23

## What to build

Let course authors use approved linked sections as supplemental material.
Preserve source identity and do not claim a session or outcome connection
unless the evidence supports it.

## Acceptance criteria

- [x] Only source-approved sections with permitted rights and reviewed
  relevance reach course-authoring suggestions.
- [x] Approved, unlinked sections remain labelled supplemental and are not
  presented as curriculum-aligned.
- [x] Child game suggestions exclude unapproved sections and apply the source,
  claim, review, and audience gates.
- [x] Every suggestion retains the canonical source, snapshot hash, section
  locator, and approval state.
- [x] Changed source snapshots do not inherit approval or crosswalks without
  review.
- [x] Tests use a reviewed approved-section fixture and verify that an
  unapproved candidate stays suppressed.
- [x] T-013 ranking and T-041 game constraints do not change.

## Progress

- Added `release_link_suggestions(records, sections, *, consumer)` as the public downstream boundary over T-057 sections.
- Released sections retain canonical URL, source hash, section locator, heading, text, rights, audience, and approval state.
- All released sections carry `supplemental=True` and `curriculum_aligned=False`; no section-level crosswalk exists, so no curriculum alignment is claimed.
- Course authoring accepts approved sections with permitted rights. Unapproved, changed-snapshot, unavailable-source, and disallowed-rights sections are excluded with stable reason codes.
- Child game suggestions additionally reject unknown or coach-only audiences.
- `LinkSection` now carries an explicit `audience` defaulting to `unknown`; old section files remain loadable.
- `tests/test_link_suggestions.py` covers approved/unapproved behavior, child audience gating, changed snapshots, unavailable sources, rights, and link-level approval.
