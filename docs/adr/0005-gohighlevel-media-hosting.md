# ADR-0005: GoHighLevel as project-video host

- **Status:** Accepted with residual risk
- **Date:** 2026-11-28

## Context

Children record short project videos that should play inside the app and become searchable project memory. The owner already has a GoHighLevel media library and wants direct in-app embedding. GHL media typically resolves to shareable CDN URLs rather than per-child access control.

## Decision

- Upload project clips to the GoHighLevel media library.
- Embed the returned URL in the app UI, gated by an active team session.
- Keep a local working copy for transcription, keyframe extraction, and captioning.
- Require coach approval before a clip appears in the gallery.
- Do not expose a public gallery or index clips for search engines.
- Delete clips on request and apply short retention.
- Store no GHL URLs in the repository.

## Consequences

- Direct embedding is simple and avoids building a media pipeline.
- The residual risk is accepted: anyone who obtains a CDN URL may be able to view the clip.
- Child video is processed by a third-party marketing platform; this must be disclosed to guardians.
- A future migration to private object storage with signed URLs remains possible because media access is isolated behind a storage interface.
