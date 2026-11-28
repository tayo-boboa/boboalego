# T-002 - Python 3.12 environment and dependencies

- **Milestone:** M0
- **Status:** In Progress
- **GitHub issue:** [#2](https://github.com/tayo-boboa/boboalego/issues/2)
- **Depends on:** T-001
- **Spec:** 0001 §11, M0.4; 0009 §2
- **Estimate:** 0.25 day

## Goal

Create a reproducible Python 3.12 environment with all runtime and dev dependencies.

## Scope

- Install Python 3.12 in user scope (uv or winget).
- Create .venv and install the project in editable mode.
- Verify imports: fastapi, pydantic, chromadb, fastembed, fitz, pptx, openpyxl, openai.
- Record the resolution in a lock file.
- Smoke-test uvicorn and pytest.

## Deliverables

- `.venv/ (ignored)`
- `uv.lock or requirements.lock`
- `scripts/setup.ps1`

## Acceptance

- [ ] python --version reports 3.12.x inside the venv.
- [ ] All runtime imports succeed.
- [ ] pytest collects without import errors.
- [ ] Setup is documented as one command.

## Notes

Blocks every code ticket.
