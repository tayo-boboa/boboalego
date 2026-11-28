# T-019 - Web scaffold

- **Milestone:** M4
- **Status:** Todo
- **GitHub issue:** [#19](https://github.com/tayo-boboa/boboalego/issues/19)
- **Depends on:** T-002
- **Spec:** 0005; 0006 §5; 0009 §2
- **Estimate:** 0.5 day

## Goal

Create the React/Vite/TypeScript app served by FastAPI.

## Scope

- Vite + React + TypeScript.
- Dev proxy to FastAPI; production static build.
- Lint and typecheck.
- Health check integration.

## Deliverables

- `web/`
- `src/bioglow/api/main.py`
- `scripts/dev.ps1`

## Acceptance

- [ ] One command starts API and web.
- [ ] Production build is served by FastAPI.
- [ ] Lint and typecheck pass.
- [ ] Health endpoint responds.
