# T-061 — Use approved link sections in course suggestions

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#67](https://github.com/tayo-boboa/boboalego/issues/67)
- **Parent:** Spec 0015 / #60
- **Blocked by:** #53 — content ontology 1.1 and batch eligibility seam; T-057 — canonical link candidates
- **Spec:** 0015; CORP-05..CORP-06, CORP-15..CORP-20, CORP-23

## What to build

Let course authors use approved linked sections as supplemental material.
Preserve source identity and do not claim a session or outcome connection
unless the evidence supports it.

## Acceptance criteria

- [ ] Only source-approved sections with permitted rights and reviewed
  relevance reach course-authoring suggestions.
- [ ] Approved, unlinked sections remain labelled supplemental and are not
  presented as curriculum-aligned.
- [ ] Child game suggestions exclude unapproved sections and apply the source,
  claim, review, and audience gates.
- [ ] Every suggestion retains the canonical source, snapshot hash, section
  locator, and approval state.
- [ ] Changed source snapshots do not inherit approval or crosswalks without
  review.
- [ ] Tests use a reviewed approved-section fixture and verify that an
  unapproved candidate stays suppressed.
- [ ] T-013 ranking and T-041 game constraints do not change.
