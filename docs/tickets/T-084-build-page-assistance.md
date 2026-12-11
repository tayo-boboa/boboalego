# T-084 - Build-page assistance

- **Milestone:** M4
- **Status:** In progress
- **Spec:** 0003 §5.3; 0004 §3-§7; 0005 §6, §15; 0011
- **Estimate:** 1 day

## Goal

Give every build page a grounded helper that can guide a child through the
current step or give a coach a page plan, using the human build descriptions
already stored for the page.

## Scope

- Build a per-page brief from the human page record: image orientation,
  landmarks, hidden or rotated details, pieces needed, step instructions,
  assembly check, safety notes, and coach checks.
- Fall back to the human build-step text and parts for Book 2 pages that do not
  have a page description.
- Student view: page hint ladder, pieces on the page, safety callout, assembly
  check, and acknowledgment of a child's own modification idea.
- Facilitator view: page plan, watch-fors, listen-for, differentiation, stretch,
  coach checks, and grounding labels.
- Keep the build board layout: assistance in the sidebar, parts in the bottom
  drawer, illustration tab unchanged.

## Deliverables

- `src/bioglow/build_assistant.py`
- `src/bioglow/api/routes_assistance.py` build endpoints
- `web/src/components/BuildAssistant.tsx`
- `tests/test_build_assistant.py`

## Acceptance

- [x] Every curriculum build page returns a grounded brief.
- [x] Book 1, Animal Alarm, and Treehouse Camp use their human page records.
- [x] Book 2 pages fall back to human step text and parts.
- [x] Safety notes surface on the page where they apply.
- [x] A child's modification idea is acknowledged with a follow-up.
- [x] Facilitator replies include moves, a listen-for, and a stretch.
- [x] Child replies hide citations and internal paths.
- [x] The build helper resets when the page changes.
