# T-057 — Recover and section canonical link candidates

- **Milestone:** M3
- **Status:** Done — section snapshotting, section approval, dedupe, and corpus report complete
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

- [x] Re-inventory every canonical URL and attempt a fetch; keep failures with
  a reason.
- [x] Preserve canonical URL, retrieval time, source hash, rights state,
  approval state, and aliases.
- [x] Split fetched pages into meaningful `link_section` units with stable
  source locators where possible.
- [x] Send candidate sections through the existing approval process; do not
  approve them automatically.
- [x] Deduplicate equivalent URLs/content without losing citation history.
- [x] Keep unapproved sections ineligible for downstream use.
- [x] Report covered, unavailable, and needs-review sections; do not claim all
  links are usable.

## Progress

- Extended the existing `LinkStore`/`snapshot_links`/`set_link_approval` seam rather than adding a parallel link pipeline.
- Link records now retain `source_hash`, `rights_status`, URL `aliases`, and `duplicate_of`.
- Fetched pages are split into `link_section` records with stable `link_id#sNN` IDs, page/bbox/heading locators, pending review state, and one retrieval chunk per section.
- Section approval is manual through `set_section_approval` and the `approve-section`/`reject-section` CLI commands; link-level approval approves every section.
- Content duplicates keep their canonical URL and citation link but are marked `duplicate` and point at the first snapshot.
- `build_link_report` and the `report` CLI command separate covered, needs-review, rejected, unavailable, and duplicate records.
- `tests/test_link_sections.py` covers hashes, aliases, section locators, section approval, content dedupe, extraction aliases, and report states.

## Corpus report

Fresh inventory and fetch on 2026-12-05:

- 99 canonical links: 54 pending, 35 skipped, 8 failed, 2 duplicate-content records.
- 56 records carry a source hash and rights state; the 2 duplicates point at their first snapshot (`link-018`, `link-053`).
- 792 `link_section` units were created with page/bbox/heading locators.
- 0 sections are approved; 792 remain `needs_review`. Nothing is claimable by downstream consumers yet.
- 8 fetch failures remain explicit (`HTTP 403`, `robots.txt disallowed`); 35 skipped links retain skip reasons.
- `report` output distinguishes covered (0), needs-review (792), rejected (0), unavailable links (43), and duplicates (2).
