# T-030 - Source approvals, project moderation, and safety logs

- **Milestone:** M6
- **Status:** Todo
- **GitHub issue:** [#30](https://github.com/tayo-boboa/boboalego/issues/30)
- **Depends on:** T-029, T-010
- **Spec:** 0004 §2, §8; 0007 §9; FR-21
- **Estimate:** 1 day

## Goal

Make the coach the approval gate for external content and clips.

## Scope

- Pending source queue with approve/reject.
- Project approve/unpublish/delete.
- Blocked events by severity.
- Urgent alert path.

## Deliverables

- `web/src/screens/Approvals.tsx`
- `web/src/screens/Logs.tsx`
- `src/bioglow/api/routes_admin.py`

## Acceptance

- [ ] Unapproved sources never reach kids.
- [ ] Approval flips visibility without re-ingest.
- [ ] Urgent events surface immediately.
- [ ] Deletion removes the media asset.
