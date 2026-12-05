# T-057 — Recover and section canonical link candidates

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#61](https://github.com/tayo-boboa/boboalego/issues/61)
- **Parent:** Spec 0015 / #60
- **Blocked by:** None (can start immediately)
- **Reuse:** #10 — Link snapshot and approval queue
- **Spec:** 0015; CORP-01..CORP-02, CORP-15..CORP-16, CORP-19, CORP-22

## What to build

Let a coach review every canonical linked source as traceable supplemental
candidate content. Reuse the current snapshot and approval process. Do not send
unapproved sections to course or game suggestions.

## Acceptance criteria

- [ ] Re-inventory every canonical URL and attempt a fetch; keep failures with
  a reason.
- [ ] Preserve canonical URL, retrieval time, source hash, rights state,
  approval state, and aliases.
- [ ] Split fetched pages into meaningful `link_section` units with stable
  source locators where possible.
- [ ] Send candidate sections through the existing approval process; do not
  approve them automatically.
- [ ] Deduplicate equivalent URLs/content without losing citation history.
- [ ] Keep unapproved sections ineligible for downstream use.
- [ ] Report covered, unavailable, and needs-review sections; do not claim all
  links are usable.
