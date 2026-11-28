# ADR-0001: Local-first single-laptop deployment with tunnel access

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

The club has four children and one shared Windows laptop. The owner wants the experience available whenever the laptop is online, including from other laptops and tablets in the room. A cloud deployment was deferred to keep cost and operational burden low while the product is validated.

## Decision

Run the entire application on the club laptop:

- FastAPI serves the built React app.
- SQLite stores application state.
- Chroma stores vectors persistently on local disk.
- Kiosk mode is the default.
- An opt-in LAN mode binds the server to the local network for tablets and phones.
- A tunnel (ngrok now, stable tunnel later) exposes the app when remote access is needed.

## Consequences

- No hosting bill and no cloud credentials for the core experience.
- Availability is bounded by the laptop being powered, awake, and online; "anytime" is not guaranteed.
- LAN mode depends on the venue's Wi-Fi and client isolation settings.
- The public tunnel turns the app into an internet-facing service; team code, coach PIN, HTTPS, and rate limiting are mandatory.
- Chroma's single-process model is acceptable for four users but blocks horizontal scaling.
- Migrating to hosted infrastructure later requires separating media storage and moving Chroma to a server deployment.
