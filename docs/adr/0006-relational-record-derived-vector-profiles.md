# ADR-0006: Relational system of record with derived vector profiles

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

The owner wants avatar data represented in the vector store so the assistant can match activities and content to each child. Avatars also carry exact, mutable fields (nickname, icon, age band, mode, interests, active) used for entry, UI, and the two-open-item limit. Storing avatars only in Chroma would lose field fidelity and make constraint enforcement unreliable.

## Decision

- **SQLite `members` is the system of record** for avatars and all mutable application state.
- **Chroma `member_profiles_v1` is a derived index**, one document per avatar, containing a short non-evaluative profile: age band, mode, three interests, and themes of work the child created.
- The profile text is embedded with the same local model (`bge-small-en-v1.5`) and is also used as a query against `bioglow_v1` to personalize retrieval.
- Sync is write-through with deterministic IDs (`member_<id>`); a `make profiles` command rebuilds the collection from SQLite.
- Deletion removes the row and the vector together.
- The content collection `bioglow_v1` remains separate from profiles.

## Consequences

- Exact fields, uniqueness, and the avatar cap stay enforceable in SQLite.
- Personalization gains semantic matching without making the vector store authoritative.
- Two stores must be synchronized; drift is recoverable by rebuilding profiles from SQLite.
- Profile text must stay free of personal data and assessment language, or it becomes a privacy and fairness problem.
- Per-child memory, if added later, belongs in a separate collection and not in the identity record.
