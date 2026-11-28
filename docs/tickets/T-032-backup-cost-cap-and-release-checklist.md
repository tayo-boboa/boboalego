# T-032 - Backup, cost cap, and release checklist

- **Milestone:** M6
- **Status:** Todo
- **GitHub issue:** [#32](https://github.com/tayo-boboa/boboalego/issues/32)
- **Depends on:** T-030, T-031
- **Spec:** 0009 §7-§12; OPS-01..OPS-12
- **Estimate:** 1 day

## Goal

Make the system recoverable and releasable.

## Scope

- SQLite backup plus Chroma, media, packs.
- Restore drill.
- Monthly cost cap and 80% alert.
- Health endpoint.
- Release checklist.

## Deliverables

- `scripts/backup.ps1`
- `scripts/restore.ps1`
- `docs/RELEASE.md`

## Acceptance

- [ ] Backup and restore reproduce a working instance.
- [ ] Cost cap stops generation at the threshold.
- [ ] Health endpoint reports DB, Chroma, packs.
- [ ] Release checklist is complete.
