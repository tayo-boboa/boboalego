# Specification Index

- **Status:** 0011 approved and tracked by #40/#41; 0012 approved and tracked by #43; 0013 approved and tracked by #44/#45/#57; 0014 approved and tracked by #52; 0015 approved for ticketing under #60; 0016 approved for ticketing under #68; 0017 approved for ticketing under #76; 0017B approved for ticketing under #76
- **Date:** 2026-12-05

## Purpose

This directory is the build contract for BIOGLOW Companion v1. Each spec is narrow enough to generate implementation tickets and testable acceptance criteria. The umbrella spec defines the whole system; the numbered specs define each subsystem.

## Specs

| # | Spec | Covers | Status |
|---|---|---|---|
| 0001 | [V1 implementation](0001-v1-implementation-spec.md) | Requirements, API surface, milestones | Complete |
| 0002 | [Ingestion and knowledge base](0002-ingestion-spec.md) | Extraction, chunking, metadata, QA, rights | Complete |
| 0003 | [Retrieval and generation](0003-retrieval-generation-spec.md) | Intent routing, hybrid retrieval, prompts, grounding | Complete |
| 0004 | [Safety](0004-safety-spec.md) | Allowlist, PII, moderation, refusal, logging | Complete |
| 0005 | [UX](0005-ux-spec.md) | Screens, states, voice, modes, accessibility | Complete |
| 0006 | [Data and API](0006-data-api-spec.md) | SQLite DDL, Chroma, endpoints, auth | Complete |
| 0007 | [Media and video](0007-media-video-spec.md) | Upload, GHL, transcripts, editor, project memory | Complete |
| 0008 | [Evaluation](0008-evaluation-spec.md) | Golden set, OCR QA, safety probes, latency | Complete |
| 0009 | [Operations](0009-operations-spec.md) | Kiosk, LAN, tunnel, offline, backup, cost | Complete |
| 0010 | [Curriculum content](0010-curriculum-content-spec.md) | Session map, plan contract, extensions | Complete |
| 0011 | [Build-step knowledge schema](0011-build-step-knowledge-schema.md) | Source-located part/step relations, targeted vision, vision-free runtime reuse | Approved; issues [#40](https://github.com/tayo-boboa/boboalego/issues/40), [#41](https://github.com/tayo-boboa/boboalego/issues/41) |
| 0012 | [Part image assets and display enrichment](0012-part-image-assets-and-enrichment.md) | Native part crops, variant caps, Q2b large display, provenance, issue merge map | Approved; issue [#43](https://github.com/tayo-boboa/boboalego/issues/43) |
| 0013 | [Part vocabulary and semantic ontology](0013-part-vocabulary-and-semantic-ontology.md) | Intrinsic descriptions, capabilities, function-in-build, part-selection rationales, session-linked build use, idea uses | Approved; issues [#44](https://github.com/tayo-boboa/boboalego/issues/44), [#45](https://github.com/tayo-boboa/boboalego/issues/45), [#57](https://github.com/tayo-boboa/boboalego/issues/57), [#58](https://github.com/tayo-boboa/boboalego/issues/58), [#59](https://github.com/tayo-boboa/boboalego/issues/59) |
| 0014 | [Curriculum content intent ontology](0014-curriculum-content-intent-ontology.md) | Cross-source curriculum ontology, pedagogical intent, outcomes, visual regions, Session 5 pilot | Approved; issue [#52](https://github.com/tayo-boboa/boboalego/issues/52) |
| 0015 | [Corpus-wide content and part ontology rollout](0015-corpus-wide-content-and-part-ontology-rollout.md) | Full curriculum/build/link source coverage, visual context, downstream consumption policy | Approved for ticketing; parent issue [#60](https://github.com/tayo-boboa/boboalego/issues/60), rollout issues #61–#67 |
| 0016 | [Extended learning resources for course and family engagement](0016-extended-learning-resources-for-course-and-family-engagement.md) | Source-grounded facilitator practices, optional learner activities, family engagement, and supplemental resource governance | Approved for ticketing; ontology 1.2 contract via [#69](https://github.com/tayo-boboa/boboalego/issues/69); parent [#68](https://github.com/tayo-boboa/boboalego/issues/68) |
| 0017 | [First-batch complementary-source integration](0017-first-batch-complementary-source-integration.md) | Six external source families, snapshots, semantic units, ontology 1.3, crosswalks, and course/family release with T-041 exclusion | Approved for ticketing; parent [#76](https://github.com/tayo-boboa/boboalego/issues/76), rollout #77–#83 |
| 0017B | [Approved supplemental-unit retrieval and review evidence](0017b-approved-supplemental-unit-retrieval-and-review-evidence.md) | Explicit review evidence, retrieval-only approval, supplemental unit chunks, rights-pending gate, release exclusion | Approved for ticketing; ticket [#90](https://github.com/tayo-boboa/boboalego/issues/90) |

## Reading order

1. `docs/design/0001-bioglow-companion.md` — why.
2. `docs/adr/0001`–`0010` — irreversible choices.
3. `GLOSSARY.md` — vocabulary.
4. `0001` — system contract.
5. `0002`–`0014` — approved subsystem contracts and pilots.
6. `0015` — approved corpus-wide rollout; follow its child-ticket blockers and source-approval rules.
7. `0016` — approved extended-resource rollout; follow its child-ticket blockers, source-approval rules, and #15 amendment.
8. `0017` — approved first-batch complementary-source integration; follow the T-070 parent and T-071–T-077 rollout tickets.
9. `0017B` — approved retrieval-only indexing of reviewed complementary units; rights and release gates remain closed.

## Requirement ID conventions

| Prefix | Area |
|---|---|
| `FR-*`, `NFR-*` | Umbrella functional and non-functional requirements |
| `ING-*` | Ingestion |
| `RET-*`, `GEN-*` | Retrieval and generation |
| `SAF-*` | Safety |
| `UX-*` | User experience |
| `API-*`, `DAT-*` | API and data |
| `MED-*` | Media and video |
| `EVA-*` | Evaluation |
| `OPS-*` | Operations |
| `CUR-*` | Curriculum content |
| `BKS-*` | Build-step knowledge schema and reuse |
| `PIA-*` | Part image assets and display enrichment |
| `SPO-*` | Semantic part ontology and understanding |
| `CIO-*` | Curriculum content intent ontology |
| `CORP-*` | Corpus-wide content and part ontology rollout |
| `ELR-*` | Extended learning resource integration |
| `CMP-*` | First-batch complementary-source integration |

## Traceability

| Umbrella requirement | Detailed spec |
|---|---|
| FR-01–FR-03 | 0005, 0006 |
| FR-04–FR-08 | 0003, 0005 |
| FR-09–FR-10 | 0003, 0005, 0010, 0013; 0011 enables reuse without expanding game scope; 0016 governs reviewed supplemental course resources; 0017 governs the six complementary source families |
| FR-11–FR-13 | 0007 |
| FR-14 | 0005, 0006, 0010; 0016 keeps family participation optional; 0017 adds the family-engagement release consumer |
| FR-15 | 0006, 0009 |
| FR-16–FR-17 | 0002 |
| FR-18–FR-19 | 0003, 0009 |
| FR-20 | 0002, 0005, 0011, 0012, 0013; 0016 governs reviewed supplemental resources; 0017 governs snapshots and structured complementary-source units |
| FR-21 | 0004 |
| FR-22 | 0003, 0009 |
| FR-23 | 0009 |
| FR-24 | 0009 |
| FR-25 | 0008 |
| NFR-01–NFR-02 | 0003, 0008 |
| NFR-03 | 0002 |
| NFR-04 | 0004, 0007 |
| NFR-05 | 0009 |
| NFR-06–NFR-07 | 0005, 0009 |
| NFR-08 | 0004 |
| NFR-09 | 0009 |
| NFR-10 | 0002 |

## Definition of spec-complete

A spec is complete when:

1. Every requirement has an ID and an acceptance test.
2. Inputs, outputs, and failure modes are named.
3. It references the design decision it depends on.
4. It contains no unimplemented "TBD" except in the Open Items table.
5. It can be turned into tickets without further product decisions.

## Open items before implementation

| Item | Needed by | Owner |
|---|---|---|
| Python 3.12 environment and dependencies | M0.4 / M1 | Owner |
| OpenAI and Gemini API keys, monthly cap | M1.5 | Owner |
| GHL location ID and API key | M5.3 | Owner |
| Stable tunnel choice | M6.5 | Owner |
| Final product name and visual identity | M4.2 | Owner |
| Part image display sizes and Q3 policy (defaults in 0012) | Ticket mapping / UI polish | Owner |
| Initial affordance-rule pack approval (0013; rules remain `needs_review` until approved) | Before child-facing semantic explanations | Owner/Coach |
| Optional book files | post-v1 | Owner |

No application code or dependency installation is performed until `to-tickets` completes.
