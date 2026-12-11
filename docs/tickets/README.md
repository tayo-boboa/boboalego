# Implementation Tickets

- **Status:** Active
- **Source:** `docs/spec/`
- **Rule:** one ticket, one reviewable change; do not start a ticket whose dependencies are open.
- **Approval:** Issues are created only after the owner approves their tickets. T-001–T-003 are represented as open GitHub issues with the `status:in-progress` label. T-047 (#52) is the approved parent for content-ontology work; T-048–T-051 (#53–#56) are its child tickets. T-052 (#57) is the approved part-selection rationale parent; T-053/T-054 (#58/#59) are its child tickets, with T-054 blocking T-013. Spec 0015 is tracked by #60; T-055–T-061 are its rollout tickets. Spec 0016 is approved for ticketing; T-062 (#68) is its parent under #60, with T-063–T-069 (#70, #69, #71, #73, #72, #74, #75). Spec 0017 is approved for ticketing; T-070 (#76) is its parent, with T-071–T-077 (#79, #78, #77, #80, #83, #82, #81). Spec 0017A adds T-078 (#85) for complementary page, text-layer, image, and visual annotations. Spec 0014A adds T-079 (#86), reworking the Session 5 content-ontology pilot with the complementary registry and page/region annotations.

## Status legend

| Status | Meaning |
|---|---|
| Todo | Ready or waiting on dependencies |
| In Progress | Actively being implemented |
| Blocked | Waiting on a decision, credential, or environment |
| Done | Acceptance criteria met and committed |

## Execution waves

Tickets in the same wave can run in parallel. Complete a wave before starting the next unless a ticket has no dependency on it.

**Wave 0:** T-001

**Wave 1:** T-002

**Wave 2:** T-003, T-004, T-008, T-019

**Wave 3:** T-005, T-020, T-031

**Wave 4:** T-006, T-009, T-010, T-011, T-025

**Wave 5:** T-007, T-027, T-043, T-048

**Wave 5.1:** T-049

**Wave 5.2:** T-050, T-051

**Wave 5.3:** T-052 (consumer query layer), T-053

**Wave 5.4:** T-054

**Wave 5.5:** T-013 (starts after T-048, T-050, T-051, and T-054; T-071/T-072/T-073 add supplemental-register and content-ontology compatibility, but do not change RRF ranking)

**Wave 5.6:** T-057 (canonical link candidate recovery; no blockers)

**Wave 5.7:** T-055, T-056, T-058, T-059, T-060 (after the T-048 / #53 contract extension)

**Wave 5.8:** T-061 (after T-057 and T-048)

**Approved 0016 waves:** T-062 (#68) is the parent under #60. T-063 (#70) and
T-064 (#69) can run in parallel; T-065 (#71), T-066 (#73), and T-067 (#72)
follow once both are complete. T-068 (#74) covers OCR/image-layer processing
only after owner rights/source approval. Course-plan integration is amended into
#15/T-015, not a duplicate ticket. T-041/#41 remains unchanged.

**Approved 0017 waves:** T-070 (#76) is the parent. Wave 1: T-071 (#79).
Wave 2: T-072 (#78). Wave 3: T-073 (#77), T-074 (#80). Wave 4: T-075 (#83),
T-076 (#82). Wave 5: T-077 (#81). Wave 6: T-078 (#85), the 0017A complementary
page/text/image/visual annotation layer. Wave 7: T-079 (#86), the 0014A
Session 5 complementary pilot rework. Spec 0015A adds T-080 (#88), shared
supplemental registry references in the curriculum 1.3 batch siblings.
Course-authoring consumption merges into #15/T-015; T-041/#41 and T-013/#13
remain unchanged. T-062/#68 is closed and must not be reopened.

**Wave 6:** T-012, T-014, T-026, T-029, T-044

**Wave 7:** T-015, T-022, T-030, T-045

**Wave 8:** T-016, T-024, T-032

**Wave 9:** T-017, T-018, T-028

**Wave 10:** T-021

**Wave 11:** T-023

## Board

| ID | Issue | Title | Milestone | Depends | Spec | Estimate | Status |
|---|---|---|---|---|---|---|---|
| [T-001](T-001-repository-foundation-and-source-manifest.md) | [#1](https://github.com/tayo-boboa/boboalego/issues/1) | Repository foundation and source manifest | M0 | - | 0001 M0; 0002 §2-§3; ADR-0008 | done | In Progress |
| [T-002](T-002-python-3-12-environment-and-dependencies.md) | [#2](https://github.com/tayo-boboa/boboalego/issues/2) | Python 3.12 environment and dependencies | M0 | T-001 | 0001 §11, M0.4; 0009 §2 | 0.25 day | In Progress |
| [T-003](T-003-pdf-text-extraction.md) | [#3](https://github.com/tayo-boboa/boboalego/issues/3) | PDF text extraction | M1 | T-002 | 0002 §4.1, §5, §6; ING-01..ING-12 | 0.5 day | Done |
| [T-004](T-004-pptx-and-xlsx-extraction.md) | [#4](https://github.com/tayo-boboa/boboalego/issues/4) | PPTX and XLSX extraction | M1 | T-002 | 0002 §4.3, §4.4, §5; 0010 | 0.5 day | Done |
| [T-005](T-005-layout-aware-chunker-and-metadata.md) | [#5](https://github.com/tayo-boboa/boboalego/issues/5) | Layout-aware chunker and metadata | M1 | T-003, T-004 | 0002 §5, §6; ADR-0003 | 1 day | Done |
| [T-006](T-006-embeddings-chroma-and-fts5-index.md) | [#6](https://github.com/tayo-boboa/boboalego/issues/6) | Embeddings, Chroma, and FTS5 index | M1 | T-005 | 0002 §3, §6; 0006 §3; ADR-0002 | 0.75 day | Done |
| [T-007](T-007-ingestion-cli-and-report.md) | [#7](https://github.com/tayo-boboa/boboalego/issues/7) | Ingestion CLI and report | M1 | T-006 | 0002 §3, §7, §8; ING-07..ING-09 | 0.5 day | Done |
| [T-008](T-008-paddleocr-worker.md) | [#8](https://github.com/tayo-boboa/boboalego/issues/8) | PaddleOCR worker | M2 | T-002 | 0002 §4.2; ADR-0003; 0009 §2 | 1 day | Done |
| [T-009](T-009-build-step-records-vision-captions-and-build-mode-assets.md) | [#9](https://github.com/tayo-boboa/boboalego/issues/9) | Schema-first build-step records and Build Mode assets | M2 | T-008, T-005 | 0002 §4.2, §5; 0010 §8; 0011; BKS-*; FR-20 | 1.5 days | Done |
| [T-010](T-010-link-snapshot-and-approval-queue.md) | [#10](https://github.com/tayo-boboa/boboalego/issues/10) | Link snapshot and approval queue | M2 | T-002, T-005 | 0002 §4.6; 0004 §2; FR-21 | 1 day | Done |
| [T-011](T-011-session-video-transcripts.md) | [#11](https://github.com/tayo-boboa/boboalego/issues/11) | Session video transcripts | M2 | T-002, T-005 | 0002 §4.5; 0007 §5; NFR-04 | 0.5 day | Done |
| [T-012](T-012-ingestion-qa-gate-and-publish.md) | [#12](https://github.com/tayo-boboa/boboalego/issues/12) | Ingestion QA gate and publish | M2 | T-007, T-009, T-010, T-011 | 0002 §7; ING-01..ING-12; 0008 §4 | 0.75 day | Done |
| [T-013](T-013-hybrid-retrieval-with-rrf.md) | [#13](https://github.com/tayo-boboa/boboalego/issues/13) | Hybrid retrieval with RRF | M3 | T-006, T-048, T-050, T-051, T-054, T-071, T-072, T-073 | 0003 §4; RET-01..RET-03; 0017 §4.2–4.5, §4.7; CMP-02, CMP-04, CMP-16 | 1 day | Done |
| [T-014](T-014-intent-router-and-context-builder.md) | [#14](https://github.com/tayo-boboa/boboalego/issues/14) | Intent router and context builder | M3 | T-013 | 0003 §2, §3; SAF-06 | 0.5 day | Todo |
| [T-015](T-015-session-plan-generator.md) | [#15](https://github.com/tayo-boboa/boboalego/issues/15) | Session plan generator | M3 | T-014; T-063, T-064, T-065, T-066, T-067 (0016 amendment) | 0003 §5.2, §8; 0010 §3; RET-08; 0016 | 1 day | Todo |
| [T-016](T-016-grounding-validator-and-refusal-policy.md) | [#16](https://github.com/tayo-boboa/boboalego/issues/16) | Grounding validator and refusal policy | M3 | T-015 | 0003 §6, §7; RET-04..RET-06 | 0.75 day | Todo |
| [T-017](T-017-golden-set-safety-probes-and-evaluation-harness.md) | [#17](https://github.com/tayo-boboa/boboalego/issues/17) | Golden set, safety probes, and evaluation harness | M3 | T-016 | 0008 §2-§6, §10; EVA-01..EVA-05 | 1 day | Todo |
| [T-018](T-018-session-packs-and-offline-mode.md) | [#18](https://github.com/tayo-boboa/boboalego/issues/18) | Session packs and offline mode | M3 | T-016 | 0003 §8; 0009 §6; RET-10 | 0.75 day | Done |
| [T-019](T-019-web-scaffold.md) | [#19](https://github.com/tayo-boboa/boboalego/issues/19) | Web scaffold | M4 | T-002 | 0005; 0006 §5; 0009 §2 | 0.5 day | Done |
| [T-020](T-020-entry-avatars-and-modes.md) | [#20](https://github.com/tayo-boboa/boboalego/issues/20) | Entry, avatars, and modes | M4 | T-019 | 0005 §3, §15; 0006 §4, §5.1; FR-01..FR-03 | 1 day | Done |
| [T-021](T-021-deck-view-board-view-and-projector.md) | [#21](https://github.com/tayo-boboa/boboalego/issues/21) | Deck view, Board view, and projector | M4 | T-020, T-018 | 0005 §2, §5; 0003 §8.1; ADR-0009; UX-15..UX-16 | 3 days | In Progress |
| [T-022](T-022-ask-push-to-talk-voice-and-tts.md) | [#22](https://github.com/tayo-boboa/boboalego/issues/22) | Ask, push-to-talk voice, and TTS | M4 | T-020, T-014 | 0005 §6, §14; 0004 SAF-C10..SAF-C11; NFR-01 | 1.5 days | Todo |
| [T-023](T-023-loading-empty-error-offline-and-blocked-states.md) | [#23](https://github.com/tayo-boboa/boboalego/issues/23) | Loading, empty, error, offline, and blocked states | M4 | T-021, T-022 | 0005 §13; UX-02, UX-11; FR-22 | 0.75 day | Todo |
| [T-024](T-024-idea-lab-and-guided-co-creation.md) | [#24](https://github.com/tayo-boboa/boboalego/issues/24) | Idea Lab and guided co-creation | M5 | T-022 | 0003 §5.4, §5.5; 0010 §6-§7; FR-09..FR-10 | 1.5 days | Todo |
| [T-025](T-025-project-upload-and-gohighlevel-adapter.md) | [#25](https://github.com/tayo-boboa/boboalego/issues/25) | Project upload and GoHighLevel adapter | M5 | T-020 | 0007 §2-§4; MED-01..MED-03; ADR-0005 | 1.5 days | Todo |
| [T-026](T-026-project-memory-and-recall.md) | [#26](https://github.com/tayo-boboa/boboalego/issues/26) | Project memory and recall | M5 | T-013 (local-only; T-025 GHL deferred) | 0007 §5-§7; MED-04..MED-08 | 1 day | Done |
| [T-027](T-027-light-video-editor.md) | [#27](https://github.com/tayo-boboa/boboalego/issues/27) | Light video editor | M5 | T-025 | 0007 §8; MED-09..MED-10 | 2 days | Todo |
| [T-028](T-028-two-open-item-wip-limit.md) | [#28](https://github.com/tayo-boboa/boboalego/issues/28) | Two-open-item WIP limit | M5 | T-020, T-024 | 0005 §16; 0006 §2; FR-14 | 0.5 day | Todo |
| [T-029](T-029-coach-authentication-and-dashboard.md) | [#29](https://github.com/tayo-boboa/boboalego/issues/29) | Coach authentication and dashboard | M6 | T-020, T-007 | 0005 §12; 0006 §4; FR-15 | 1 day | Todo |
| [T-030](T-030-source-approvals-project-moderation-and-safety-logs.md) | [#30](https://github.com/tayo-boboa/boboalego/issues/30) | Source approvals, project moderation, and safety logs | M6 | T-029, T-010 | 0004 §2, §8; 0007 §9; FR-21 | 1 day | Todo |
| [T-031](T-031-lan-mode-qr-access-and-ngrok-tunnel.md) | [#31](https://github.com/tayo-boboa/boboalego/issues/31) | LAN mode, QR access, and ngrok tunnel | M6 | T-019 | 0009 §4-§5; FR-23; SAF-09 | 0.75 day | Todo |
| [T-032](T-032-backup-cost-cap-and-release-checklist.md) | [#32](https://github.com/tayo-boboa/boboalego/issues/32) | Backup, cost cap, and release checklist | M6 | T-030, T-031 | 0009 §7-§12; OPS-01..OPS-12 | 1 day | Todo |
| T-040 | [#40](https://github.com/tayo-boboa/boboalego/issues/40) | Schema-first build-step records (child of T-009) | M2 | T-005, T-008 | 0011; BKS-01..BKS-08, BKS-10; ADR-0010 | TBD | Done |
| [T-041](T-041-use-build-step-facts-in-game-co-creation.md) | [#41](https://github.com/tayo-boboa/boboalego/issues/41) | Use build-step facts in game co-creation (child of T-024) | M5 | T-022, T-013, T-040, T-048, T-073, T-075, T-077 | 0011 BKS-05..BKS-09; 0013 SPO-23, SPO-27; 0015 CORP-18, CORP-21; 0014A; 0015A | TBD | Todo |
| [T-043](T-043-part-image-assets-and-display-variants.md) | [#43](https://github.com/tayo-boboa/boboalego/issues/43) | Part image assets and display variants (child of T-009) | M2 | T-009 | 0012; PIA-01..PIA-14 | 1 day | Done |
| [T-044](T-044-part-vocabulary-registry-and-semantic-profiles.md) | [#44](https://github.com/tayo-boboa/boboalego/issues/44) | Part vocabulary registry and semantic profiles (child of T-040) | M2 | T-040, T-043 | 0013; SPO-01..SPO-05, SPO-14 | 1.5 days | Done |
| [T-045](T-045-lift-mechanism-semantic-reasoning-slice.md) | [#45](https://github.com/tayo-boboa/boboalego/issues/45) | Lift mechanism semantic reasoning slice (child of T-040) | M3 | T-040, T-044, T-043 | 0013; SPO-06..SPO-13, SPO-15 | 1.5 days | In Progress |
| [T-046](T-046-match-inventory-part-images-to-text-build-concepts.md) | [#46](https://github.com/tayo-boboa/boboalego/issues/46) | Match inventory part images to text-build concepts (child of T-044) | M2 | T-040, T-043, T-044 | 0013; MATCH-01..MATCH-10 | 1.5 days | In Progress |
| [T-047](T-047-curriculum-content-intent-ontology-and-session-5-pilot.md) | [#52](https://github.com/tayo-boboa/boboalego/issues/52) | Curriculum content intent ontology and Session 5 pilot | M3 | T-005, T-010, T-011, T-040 | 0014; CIO-01..CIO-14 | TBD | Done |
| [T-048](T-048-content-ontology-json-schema-and-loader.md) | [#53](https://github.com/tayo-boboa/boboalego/issues/53) | Define and validate the content ontology contract (child of T-047; 1.1 seam, 1.3 fields, 0014A page-region) | M3 | - | 0014; CIO-01, CIO-09, CIO-10, CIO-15; 0015 CORP-23..CORP-24; 0014A | TBD | Done |
| [T-049](T-049-session-5-slide-intent-and-guide-outcomes.md) | [#54](https://github.com/tayo-boboa/boboalego/issues/54) | Map Session 5 slides to Guide outcomes and teaching intent (child of T-047) | M3 | T-048 | 0014; CIO-02..CIO-05, CIO-08, CIO-15 | TBD | Done |
| [T-050](T-050-session-5-cross-source-pilot.md) | [#55](https://github.com/tayo-boboa/boboalego/issues/55) | Complete Session 5 cross-source pilot records (child of T-047) | M3 | T-049 | 0014; CIO-02, CIO-11, CIO-12, CIO-16 | TBD | Done |
| [T-051](T-051-session-5-visual-regions-and-schematic.md) | [#56](https://github.com/tayo-boboa/boboalego/issues/56) | Add Session 5 visual regions and ontology schematic (child of T-047) | M3 | T-049 | 0014; CIO-06, CIO-07, CIO-13 | TBD | Done |
| [T-052](T-052-part-selection-rationale-and-session-linked-build-use.md) | [#57](https://github.com/tayo-boboa/boboalego/issues/57) | Part-selection rationale and session-linked build use (parent) | M3 | T-040, T-044, T-045 | 0013 v0.2; SPO-17..SPO-27 | TBD | Done |
| [T-053](T-053-versioned-part-selection-rationale-contract.md) | [#58](https://github.com/tayo-boboa/boboalego/issues/58) | Add the versioned part-selection rationale contract (child of T-052) | M3 | - | 0013; SPO-17..SPO-24 | TBD | Done |
| [T-054](T-054-bag7-rationale-pilot-and-retrieval-projection.md) | [#59](https://github.com/tayo-boboa/boboalego/issues/59) | Populate Bag 7 rationales and project them for retrieval (child of T-052) | M3 | T-053 | 0013; SPO-18, SPO-20..SPO-27 | TBD | Done |
| [T-055](T-055-curriculum-batch-intro-sessions-1-3.md) | [#62](https://github.com/tayo-boboa/boboalego/issues/62) | Release intro and Sessions 1–3 content batches (child of #60) | T-048 | 0015; CORP-01..CORP-06, CORP-12, CORP-18..CORP-20, CORP-23 | Done |
| [T-056](T-056-build-book-1-occurrences-and-visual-context.md) | [#65](https://github.com/tayo-boboa/boboalego/issues/65) | Release Book 1 build occurrences and visual context (child of #60) | T-048 | 0015; CORP-07..CORP-14, CORP-19..CORP-24 | Done |
| [T-057](T-057-canonical-link-candidates.md) | [#61](https://github.com/tayo-boboa/boboalego/issues/61) | Recover and section canonical link candidates (child of #60) | - | 0015; CORP-01..CORP-02, CORP-15..CORP-16, CORP-19, CORP-22 | Done |
| [T-058](T-058-curriculum-batch-sessions-4-6-7.md) | [#63](https://github.com/tayo-boboa/boboalego/issues/63) | Release Sessions 4 and 6–7 content batches (child of #60) | T-048 | 0015; CORP-01..CORP-06, CORP-12, CORP-18..CORP-20, CORP-23 | Done |
| [T-059](T-059-curriculum-batch-sessions-8-10.md) | [#64](https://github.com/tayo-boboa/boboalego/issues/64) | Release Sessions 8–10 content batches (child of #60) | T-048 | 0015; CORP-01..CORP-06, CORP-12, CORP-18..CORP-20, CORP-23 | Done |
| [T-060](T-060-build-book-2-occurrences-outside-bag-7-pilot.md) | [#66](https://github.com/tayo-boboa/boboalego/issues/66) | Release Book 2 build occurrences outside the Bag 7 pilot (child of #60) | T-048 | 0015; CORP-07..CORP-14, CORP-19..CORP-24 | Done |
| [T-061](T-061-approved-links-in-course-suggestions.md) | [#67](https://github.com/tayo-boboa/boboalego/issues/67) | Use approved link sections in course suggestions (child of #60) | T-048, T-057 | 0015; CORP-05..CORP-06, CORP-15..CORP-20, CORP-23 | Done |
| [T-062](T-062-extended-learning-resource-integration-parent.md) | [#68](https://github.com/tayo-boboa/boboalego/issues/68) | Extended learning resources integration (parent under #60) | M3 | Owner approval | 0016 | TBD | Done |
| [T-063](T-063-extended-resource-source-inventory-and-governance.md) | [#70](https://github.com/tayo-boboa/boboalego/issues/70) | Inventory and govern extended learning resource sources | M3 | Owner approval | 0016; ELR-01..ELR-03, ELR-15 | TBD | Done |
| [T-064](T-064-extended-resource-ontology-1-2-audience-and-source-kind.md) | [#69](https://github.com/tayo-boboa/boboalego/issues/69) | Extend ontology contract for supplemental and caregiver resources | M3 | Owner decisions | 0016; ELR-04, ELR-09, ELR-10, ELR-12 | TBD | Done |
| [T-065](T-065-extended-resource-coach-and-archive-semantic-units.md) | [#71](https://github.com/tayo-boboa/boboalego/issues/71) | Annotate coach practices and archived FIRST comparisons | M3 | T-063, T-064 | 0016; ELR-03..ELR-07 | TBD | Done |
| [T-066](T-066-extended-resource-optional-learner-activities.md) | [#73](https://github.com/tayo-boboa/boboalego/issues/73) | Annotate optional learner activities and resource variants | M3 | T-063, T-064 | 0016; ELR-03..ELR-05, ELR-08, ELR-11 | TBD | Done |
| [T-067](T-067-extended-resource-family-engagement.md) | [#72](https://github.com/tayo-boboa/boboalego/issues/72) | Model optional family-engagement resources | M3 | T-063, T-064 | 0016; ELR-03..ELR-05, ELR-09..ELR-10 | TBD | Done |
| [T-068](T-068-extended-resource-ocr-and-image-layers.md) | [#74](https://github.com/tayo-boboa/boboalego/issues/74) | Extract OCR text and image layers for approved extended resources | M3 | T-063, T-064, owner source approval | 0016; ELR-01..ELR-03, ELR-08, ELR-15 | TBD | Done |
| [T-069](T-069-extended-resource-visual-descriptions.md) | [#75](https://github.com/tayo-boboa/boboalego/issues/75) | Add reviewed visual descriptions for extracted page layers | M3 | T-068 | 0016; ELR-03..ELR-05, ELR-08 | TBD | Done |
| [T-070](T-070-first-batch-complementary-source-integration-parent.md) | [#76](https://github.com/tayo-boboa/boboalego/issues/76) | First-batch complementary-source integration (parent) | M3 | Owner approval | 0017 | TBD | Todo |
| [T-071](T-071-source-family-and-snapshot-register.md) | [#79](https://github.com/tayo-boboa/boboalego/issues/79) | Source-family and snapshot register 1.1 | M3 | T-070 | 0017; CMP-01..CMP-03, CMP-07, CMP-08, CMP-14 | TBD | Done |
| [T-072](T-072-semantic-unit-register-1-1.md) | [#78](https://github.com/tayo-boboa/boboalego/issues/78) | Semantic-unit register 1.1 with structured profiles | M3 | T-071 | 0017; CMP-04, CMP-06, CMP-17 | TBD | Done |
| [T-073](T-073-content-ontology-1-3.md) | [#77](https://github.com/tayo-boboa/boboalego/issues/77) | Content ontology 1.3 additive fields and compatibility | M3 | T-071, T-072 | 0017; CMP-05, CMP-07, CMP-13, CMP-16 | TBD | Done |
| [T-074](T-074-crosswalk-register.md) | [#80](https://github.com/tayo-boboa/boboalego/issues/80) | Separate crosswalk register | M3 | T-072 | 0017; CMP-09 | TBD | Done |
| [T-075](T-075-release-seam-course-family-child-game.md) | [#83](https://github.com/tayo-boboa/boboalego/issues/83) | Release seam for course, family, and child-game consumers | M3 | T-073, T-074 | 0017; CMP-10..CMP-13, CMP-16 | TBD | Done |
| [T-076](T-076-populate-six-source-families-and-units.md) | [#82](https://github.com/tayo-boboa/boboalego/issues/82) | Populate six source families and 63 candidate units | M3 | T-071..T-074 | 0017; CMP-01, CMP-04, CMP-15, CMP-17 | TBD | Done |
| [T-077](T-077-coverage-determinism-and-tests.md) | [#81](https://github.com/tayo-boboa/boboalego/issues/81) | Coverage, deterministic rebuild, and full tests | M3 | T-075, T-076 | 0017; CMP-14, CMP-15, CMP-18 | TBD | Done |
| [T-078](T-078-complementary-page-text-image-and-visual-annotations.md) | [#85](https://github.com/tayo-boboa/boboalego/issues/85) | Complementary page, text-layer, image, and visual annotations | M3 | T-071, T-076 | 0017A; 0017 CMP-08, CMP-14, CMP-17 | TBD | Done |
| [T-079](T-079-rework-session-5-pilot-with-complementary-records.md) | [#86](https://github.com/tayo-boboa/boboalego/issues/86) | Rework Session 5 pilot with complementary registry and annotations | M3 | T-047, T-071, T-076, T-078 | 0014A; 0014 CIO-02..CIO-13 | TBD | Done |
| [T-080](T-080-supplemental-registry-references-in-curriculum-batches.md) | [#88](https://github.com/tayo-boboa/boboalego/issues/88) | Shared supplemental registry references in curriculum batches | M3 | T-048, T-055, T-058, T-059, T-071, T-072, T-076, T-077, T-078, T-079 | 0015A; CORP-14, CORP-18, CORP-23, CORP-24 | TBD | Done |
| [T-081](T-081-index-approved-supplemental-units.md) | [#90](https://github.com/tayo-boboa/boboalego/issues/90) | Index approved supplemental units with review evidence | M3 | T-071, T-072, T-076, T-013 | 0017B; CMP-19..CMP-32 | TBD | Done |
| [T-082](T-082-repair-duplicate-and-empty-build-chunk-ids.md) | [#91](https://github.com/tayo-boboa/boboalego/issues/91) | Repair duplicate and empty build chunk IDs | M3 | T-009, T-013 | 0002 §5–§6; T-081 follow-up | TBD | Done |

## Gate

T-002 (Python 3.12 environment) blocks all implementation tickets except documentation and ticket maintenance.

GitHub Issues have open/closed states only in this repository (no Project board exists). The `status:in-progress` label records active work. Spec 0015 tickets T-055–T-061 are approved and published under #60; spec 0016 tickets T-062–T-069 are complete under #68; spec 0017 tickets T-070–T-077 are approved and published under #76; 0017A ticket T-078 is #85; 0014A ticket T-079 is #86; 0015A ticket T-080 is #88; 0017B ticket T-081 is #90; T-082 is #91. Other ticket drafts have no issue number until approved.

## Traceability

Each ticket lists its spec section and requirement IDs. Acceptance criteria are copied from the spec and must not be weakened during implementation.
