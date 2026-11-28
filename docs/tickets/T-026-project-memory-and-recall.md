# T-026 - Project memory and recall

- **Milestone:** M5
- **Status:** Todo
- **GitHub issue:** [#26](https://github.com/tayo-boboa/boboalego/issues/26)
- **Depends on:** T-025, T-013
- **Spec:** 0007 §5-§7; MED-04..MED-08
- **Estimate:** 1 day

## Goal

Make approved projects retrievable as team memory.

## Scope

- Whisper transcript with timestamps.
- Three keyframes and vision captions.
- Redact names before indexing.
- Index chunks with project metadata.
- Delete removes SQLite, Chroma, and GHL.

## Deliverables

- `src/bioglow/media/memory.py`
- `tests/test_project_memory.py`

## Acceptance

- [ ] Recall question returns the project summary.
- [ ] No project chunk contains a child's name.
- [ ] Only approved projects are retrievable.
- [ ] Deletion removes all copies.
