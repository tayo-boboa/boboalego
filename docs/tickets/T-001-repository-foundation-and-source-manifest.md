# T-001 - Repository foundation and source manifest

- **Milestone:** M0
- **Status:** In Progress
- **GitHub issue:** [#1](https://github.com/tayo-boboa/boboalego/issues/1)
- **Depends on:** none
- **Spec:** 0001 M0; 0002 §2-§3; ADR-0008
- **Estimate:** done

## Goal

Create the repository scaffold, configuration, source manifest, and baseline tests.

## Scope

- Repository layout, README, .gitignore, pyproject, .env.example.
- SHA-256 manifest with type classification and duplicate groups.
- Environment-driven settings with a stdlib .env loader.
- Unit tests for manifest behavior.

## Deliverables

- `src/bioglow/config.py`
- `src/bioglow/manifest.py`
- `scripts/manifest.py`
- `tests/test_manifest.py`
- `data/manifest.json`

## Acceptance

- [x] Manifest lists 32 files and one duplicate group.
- [x] Six unit tests pass.
- [x] Manifest is committed and reproducible.
- [x] No source file is modified.

## Notes

Committed in 1c0d485.
