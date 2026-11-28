# ADR-0004: Kid-facing safety boundary

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

The primary users are children aged roughly 5–12, including pre-readers, using voice input. The product must be useful without exposing them to open web content, personal-data collection, or unapproved third-party material.

## Decision

- Identity is a shared team code plus a coach-managed avatar; no email, no required real name, no per-child progress tracking.
- Voice input is push-to-talk only; audio is processed and discarded, and only transcript text is retained.
- Answers are restricted to an allowlist of topics: BIOGLOW, rainforest and biodiversity, LEGO building, SPIKE/coding, Core Values, science careers, and event preparation.
- Off-topic requests are redirected to the coach and logged.
- Personal data in prompts is detected and refused.
- External links and citations are hidden in the kid view and shown only in the coach view.
- No open web search occurs at answer time.
- Every kid-facing answer passes output moderation.
- Chat logs are retained for 30 days by default and are coach-visible.
- External sources require coach approval before entering the kid-visible index.

## Consequences

- The assistant will sometimes refuse a reasonable-sounding request; the coach log makes the gap visible.
- Pre-readers need a tap-to-choose fallback when speech recognition fails.
- The allowlist must be editable by the coach as the season evolves.
- Safety behavior is testable and is part of the acceptance criteria.
