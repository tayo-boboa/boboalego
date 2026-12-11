# T-026 - Project memory and recall

- **Milestone:** M5
- **Status:** Done (local-only slice; GHL deletion deferred)
- **GitHub issue:** [#26](https://github.com/tayo-boboa/boboalego/issues/26)
- **Depends on:** T-013. T-025 upload/GHL is deferred; local media only.
- **Spec:** 0007 §5-§7; MED-04..MED-08
- **Estimate:** 1 day

## Goal

Make approved projects retrievable as team memory.

## Scope

- Local project records with transcript timestamps.
- Keyframes and captions.
- Redact names before indexing.
- Index chunks with project metadata.
- Delete removes the SQLite row, chunks, and local media.
- GHL upload and GHL deletion are deferred until T-025 is enabled.

## Deliverables

- `src/bioglow/media/memory.py`
- `tests/test_project_memory.py`

## Acceptance

- [x] Recall question returns the project summary.
- [x] No project chunk contains a child's name.
- [x] Only approved projects are retrievable.
- [x] Deletion removes all local copies.
- [x] Media lifecycle eval covers import → approve → recall → delete.

## Closeout evidence

- `src/bioglow/media/memory.py` adds a local `ProjectStore` backed by
  `data/projects.sqlite3` and `data/media/projects/`.
- Project text is redacted before storage and chunking, including the team's
  known member nicknames. Chunks never contain a child's name.
- Recall uses approved project chunks and returns the most recent approved
  project for generic questions such as “What did we build last time?”.
- `project_summary()` returns a short Sprout or Builder summary.
- `/api/projects` lists approved projects for members; project detail is
  approved-only.
- Coach approval, rejection, and deletion are protected by the coach cookie.
- `/api/voice/ask` now answers `project_recall` from approved project memory
  before falling back to curriculum answers. Visitors do not get project
  memory.
- `scripts/import_project.py` imports a local JSON manifest and optional local
  video, copying the video into the local media folder.
- `tests/test_project_memory.py` covers redaction, approval gating, recall,
  session filtering, local video deletion, manifest import, the project API,
  Ask recall, pending-project isolation, and the full import → approve →
  recall → delete lifecycle.
- `docs/project-memory.md` documents the local manifest format and CLI.
- The GHL asset deletion path remains future work when T-025 is enabled.
