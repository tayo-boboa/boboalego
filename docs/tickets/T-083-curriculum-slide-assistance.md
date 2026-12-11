# T-083 - Curriculum slide assistance

- **Milestone:** M4
- **Status:** In progress
- **Spec:** 0003 §5.3; 0004 §3-§7; 0005 §6, §15
- **Estimate:** 1 day

## Goal

Give every session slide a grounded helper that can guide a child through the
slide or give a coach a facilitation plan, without inventing facts.

## Scope

- Build a per-slide brief from human-authored notes, ontology intent, activity
  tasks, outcomes, notebook references, visual notes, and build evidence.
- Student view: three-step hint ladder, vocabulary, notebook page, build parts,
  check-for-understanding, and specific acknowledgment of a child's own idea.
- Facilitator view: three moves, a listen-for, a stuck-child scaffold, and a
  stretch question.
- Safety screening for links, PII, unsafe content, prompt injection, and
  off-topic requests. Child replies hide citations.
- Deterministic offline guide with optional provider rephrasing and fallback.

## Deliverables

- `src/bioglow/curriculum_assistant.py`
- `src/bioglow/assistant_safety.py`
- `src/bioglow/assistant_generator.py`
- `src/bioglow/api/routes_assistance.py`
- `web/src/components/CurriculumAssistant.tsx`
- `tests/test_curriculum_assistant.py`

## Acceptance

- [x] Every session slide returns a grounded brief.
- [x] Hints never reveal the level-three hint on the first ask.
- [x] A child's idea is acknowledged with a specific follow-up.
- [x] Discussion replies are kid-friendly and encouraging.
- [x] Facilitator replies include moves, a listen-for, and a stretch.
- [x] Child replies contain no links, internal IDs, or citations.
- [x] The helper works with no provider key and falls back on provider error.
- [ ] Build-board assistance (separate follow-up).
