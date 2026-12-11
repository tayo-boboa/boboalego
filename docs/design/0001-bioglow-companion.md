# BIOGLOW Companion — v1 Design Record

- **Status:** Accepted
- **Date:** 2026-11-28
- **Build-knowledge amendment:** ADR-0010 (2026-12-03)
- **Repo:** `boboalego`
- **Working name:** BIOGLOW Companion (placeholder; source files spell the season "biglow")
- **Source of truth:** `docs/source/First-Inspires/First-Inspires/`

## 1. Context

A local LEGO club of **4 children (roughly ages 5, 7, 9, 11)** is running the FIRST LEGO League Explore **BIOGLOW** season. They meet **weekly for about 75 minutes**. The closing event is an **open reviewing event**, not a scored competition, and its date is not fixed.

The club wants a dynamic, kid-facing learning companion that:

- grounds every plan and answer in the official FIRST/LEGO materials;
- generates runnable session plans and project ideas;
- lets each child create their own exercise or game with agent guidance;
- supports voice interaction for pre-readers;
- keeps a searchable memory of the projects the team builds;
- works on one shared laptop and can be reached from other devices when online.

This record captures the decisions reached during the design interview. Implementation choices that were not explicitly decided are marked **Open** in §17.

## 2. Goals and non-goals

### Goals

1. Ingest the complete local source set plus permitted external resources into a Chroma knowledge base.
2. Generate session plans that match the Guide's objectives, materials, and activities, with citations.
3. Let a 5-year-old ask a question by voice and hear a grounded answer.
4. Let each child co-create a personal game/exercise tied to the current session.
5. Store project videos and make them retrievable as team memory.
6. Keep the experience safe: no open web, no personal data, no unapproved external content.
7. Run locally with a tunnel for remote access; degrade gracefully offline.

### Non-goals (v1)

- Public multi-club hosting or tenancy.
- Per-child progress tracking or assessment.
- Native mobile applications.
- Open web search at answer time.
- Languages other than English.
- Real-time collaboration between devices.
- Full non-linear video editing (multi-track, effects, colour grading).
- Part-level 3D reconstruction of LEGO build steps.

## 3. Users and operating constraints

| Constraint | Value |
|---|---|
| Children | 4, mixed ages ~5–12 |
| Session length | ~75 minutes, weekly |
| Event | Open reviewing event, date not fixed |
| State granularity | Team-level; **no per-child progress tracking** |
| Personalization | Per-child avatar, age band, interests |
| Access | Shared laptop (kiosk) and optional LAN devices; ngrok tunnel for remote |
| Host machine | Ryzen 7 7730U, 22 GB RAM, integrated Radeon, no CUDA |
| Connectivity | 100 Mbps fibre; cloud models assumed available |
| Identity | Shared team code; no emails, no required real names |

## 4. Experience model

Four kid-facing surfaces plus a coach surface.

### 4.1 Entry

- Enter team code → pick one of the configured avatars.
- **Visitor mode:** enter the team code, skip avatar selection, and open only
  session boards, games, and builds. Avatars, profiles, and saved projects stay
  private to the team. Visitor sessions do not create a member row.
- Avatars are **coach-managed**, **4 by default**, up to **12**.
- Each avatar stores: nickname, age band, mode, three interests, colour/icon.
- Age band selects the default mode:
  - **Sprout (5–7):** audio-first, 1–2 short sentences, picture cards, no links, tap-to-choose fallback.
  - **Builder (8–12):** step detail, vocabulary, "why" explanations.
- Coach can override an avatar's mode.

### 4.2 Today (Deck view)

- The generated session plan is rendered as a **deck of fixed-template slides**, derived deterministically from the plan timeline.
- Slide types: title, objective, vocabulary, activity, challenge, share, clean-up, coach note.
- A compact **Board** view shows the same plan as step cards; tapping a card jumps to its slide.
- Each slide shows minutes where relevant, materials chips, a "Read to me" control, and progress dots.
- **Projector mode:** one slide at a time, large type, no navigation.
- Timer per activity slide.
- Gemini fills the plan content; it does not generate slide layouts (ADR-0009).

### 4.3 Ask

- Large push-to-talk button; three suggested questions.
- Answer: 1–3 sentences (Sprout) or up to 4 sentences plus steps (Builder), with an optional picture.
- "Tell me more" expands.
- Offline: retrieval-only answers using local embeddings; generation disabled.
- Low confidence: "I don't know — ask your coach."

### 4.4 Idea Lab

- Project ideas constrained by the team's real materials inventory, session concept, and available time.
- Every generated idea is labelled **"Extra idea — not from the Guide"**.
- **"Make it mine"** starts guided co-creation: the agent asks choices ("what should happen when someone gets it wrong?"), the child decides, the agent assembles rules, materials, and steps.
- Finished games are saved as **open items**.

### 4.5 Our Projects

- Upload a clip (≤2 minutes, ≤100 MB) with title, session, and skills.
- Upload goes to the **GoHighLevel media library** and is embedded in the app UI.
- The agent generates a transcript, three keyframes, and vision captions, stored as **project memory**.
- Clips are team-private, coach-approved before appearing in the gallery, deletable on request.
- Used for recall ("what did we build in week 4?") and continuity in new ideas.

### 4.6 Coach (PIN)

1. Ingestion status and OCR confidence per page.
2. External-source approval queue.
3. Team profile, materials inventory, avatar management.
4. Project moderation.
5. Blocked-question and safety log.
6. Regenerate plan; build offline pack.
7. Optional light video editing controls.

## 5. Source and rights model

| Source | Count | Treatment | Rights |
|---|---|---|---|
| Local text PDFs | 7 | Full text, page-cited | Provided materials |
| Scanned build books | 2 × 64 pp | OCR + source-located step records and typed part/action relations; targeted vision only for unresolved image-grounded fields or QA | Provided materials |
| PPTX decks | 11 (152 slides) | Slide text + notes; optional slide image | Provided materials |
| Workbook XLSX | 1 (2 sheets) | Row records | Provided materials |
| Facilitator MP4 | 11 | Whisper transcripts | Provided materials |
| FIRST Inspires / LEGO pages | subset of 107 links | Full snapshot text + retrieval date | Owner confirms permission |
| Other article pages | subset of 107 links | Snapshot text, private educational use, attributed | Respect robots; no republication |
| Listed books | 8 titles | **Metadata only** (title, author, description) | No full text until files supplied |
| YouTube links | — | **Skipped** per owner instruction | — |

Notes:

- `fll-explore-bioglow-multimedia-connections.pdf` and `Supporting-Material-Index-Page.pdf` are duplicates and must be deduplicated by content hash.
- The 107 links include tracking-wrapped `safelinks` URLs; strip tracking parameters before fetching and dedupe.
- The Guide contains **10 sessions**; the 30-hour scope document says **12**. Preserve both, mark the discrepancy, do not silently resolve it.
- The season spelling is **BIOGLOW**; source filenames use "biglow".

## 6. Ingestion pipeline

**Stages:** manifest → extract → normalize → chunk → embed → QA gate → publish.

### 6.1 Manifest

- Walk `docs/source`, compute SHA-256 per file, classify by type.
- Emit `data/manifest.json` with path, size, hash, type, duplicate group.
- Binaries stay out of git; the manifest is committed.

### 6.2 Extraction

| Type | Method |
|---|---|
| Text PDF | PyMuPDF per page; retain page number, headings, reading order |
| Scanned PDF | Render at 300 dpi → PaddleOCR PP-StructureV3 (layout boxes, reading order) → source-located typed step facts; targeted ingestion vision only for unresolved fields or QA |
| PPTX | Slide XML text + speaker notes; optional slide render for captions |
| XLSX | Sheet → header-repeated row records |
| MP4 | Whisper transcript with timestamps; align to deck/session by filename |
| Links | Filter/dedupe → fetch → readability extraction → raw HTML snapshot |
| Books | Metadata record |

PaddleOCR runs in a **Docker image with Python 3.11** because the host Python (3.15/3.14) is unsupported by Paddle. `ffmpeg` is required for audio extraction and keyframes.

### 6.3 Chunking — layout-aware, selective

Layout is used where it carries meaning; semantic boundaries elsewhere. No blind fixed-token splitting.

| Source | Chunk unit | Notes |
|---|---|---|
| Text PDF | Heading section | ≤512 tokens, 100-token overlap; never split tables/lists |
| Scanned build book | **One record per numbered step/page region** | Fields: `book, bag, page, step, part concepts/occurrences, actions, relations`; per-fact provenance, bbox + image ref |
| PPTX | One chunk per slide | Title + bullets + notes; slide image ref |
| XLSX | One row | Header repeated |
| Transcript | 30–60 s sentence window | Timestamp range |
| Link snapshot | Heading section | ≤500 tokens |
| Book metadata | One record | No full text |

### 6.4 Chunk metadata

Every chunk carries:

```
chunk_id, doc_id, source_path | source_url, doc_type, title,
session, page | slide | step, bbox, text,
age_band, visibility (kid | coach), rights_status,
retrieved_at, sha256, embedding_model
```

### 6.5 QA gate

- OCR confidence per page; flag low-confidence pages.
- Empty-page and duplicate detection.
- Link fetch status; failed links are recorded, not silently dropped.
- Manual spot-check of 10 random scanned pages before publish.
- External sources remain `pending` until coach approval.

### 6.6 Expected volume

Approximately **1,200–1,600 chunks** across all sources.

## 7. Knowledge base and retrieval

- **Vector store:** Chroma persistent client with two collections:
  - `bioglow_v1` — source chunks (the curriculum, build steps, transcripts, snapshots).
  - `member_profiles_v1` — one derived profile embedding per avatar.
- **Embeddings:** `bge-small-en-v1.5` locally via `fastembed` (ONNX, CPU).
- **Lexical index:** SQLite FTS5 BM25 over the same chunks.
- **Fusion:** reciprocal rank fusion of vector top-20 and BM25 top-20.
- **Rerank:** optional `bge-reranker-base` on the top 20.
- **Filters:** session, age band, visibility, rights status.
- **Citation format:** `session-guide#p12`, `slides-4#s7`, `build-visual-1#p23-step4`.

## 8. Answer and generation policy

1. Classify intent: `session_plan | question | idea | game_co_creation | project_recall`.
2. Retrieve and rerank.
3. Generate structured JSON per intent with schema validation.
4. Validate grounding:
   - every factual claim maps to a `source_id`;
   - unsupported additions are dropped from plans or labelled **"Extra idea — not from the Guide"**;
   - low confidence returns "I don't know — ask your coach."
5. Cache generated session packs by `(session, mode, profile_hash)`.
6. Kid view hides citations and links; coach view shows them.

### 8.1 Session plan schema

`session`, `title`, `objective`, `vocabulary`, `materials`, `timeline[]` (phase, minutes, steps), `differentiation` (Sprout/Builder), `audio_script`, `citations[]`.

### 8.2 Idea schema

`title`, `concept_tie_in`, `materials_from_inventory`, `steps`, `difficulty`, `minutes`, `label` (`guide` | `extra`), `citations[]`.

### 8.3 Game schema

`title`, `players`, `learning_link`, `materials`, `setup`, `rules[]`, `win_condition`, `created_by`, `session`, `status`.

## 9. Safety and privacy

- Team code + avatars; **no emails, no required real names, no per-child progress**.
- Voice: push-to-talk only; audio processed and discarded; transcript text only.
- Topic allowlist: BIOGLOW, rainforest, biodiversity, LEGO building, SPIKE/coding, Core Values, science careers, event preparation.
- Off-topic input → friendly redirect + coach log.
- PII detection and refusal (names, school, address, phone, email).
- No external links in kid view; no open web at answer time.
- Output moderation on every kid-facing answer.
- Project clips: coach approval, team-private, deletable, short retention.
- Chat-log retention: 30 days, configurable.
- Rate limiting on the public tunnel.

## 10. Projects, video, and WIP limit

### 10.1 Open-item limit

- A child may have **at most 2 open items total**; a project or a task/game each counts as one.
- At the limit, the UI blocks new work with "finish or park one first".
- Completed and archived items do not count.
- Coach can override.

### 10.2 Light video editing

- **v1:** trim, auto-captions, title card, export (server-side ffmpeg).
- **v1.1:** one transition.
- Editing is framed as an intro to video and graphic design: shot list, caption writing, title composition, transition choice.
- The editor is deliberately non-linear-light: no multi-track, no effects library, no colour grading.

### 10.3 Media hosting

- Uploads go to the **GoHighLevel media library** and are embedded directly in the app UI.
- Accepted residual risk: GHL media may resolve to shareable CDN URLs without per-child access control.
- Mitigations: coach approval before display, no public gallery, no search indexing, delete-on-request, short retention, app-side session gating.
- Raw working copies remain on the laptop for transcription and keyframes.

## 11. Architecture and stack

```
┌─────────────────────────── local laptop (Windows) ───────────────────────────┐
│  React/Vite SPA  ──►  FastAPI (Python 3.12)  ──►  SQLite (app state)         │
│   kiosk + LAN          │        │        │                                   │
│                        │        │        └──► Chroma (persistent)            │
│                        │        └───────────► BM25 (SQLite FTS5)             │
│                        └────────────────────► OpenAI / Gemini                │
│                                                                              │
│  Ingestion worker (Docker, Python 3.11)                                      │
│    PaddleOCR PP-StructureV3 + typed step facts → chunks → embeddings        │
│                                                                              │
│  media/ (working copies) ──► GoHighLevel Media API ──► embedded player       │
│  ngrok tunnel ──► remote laptop/tablet access                                │
└──────────────────────────────────────────────────────────────────────────────┘
```

| Layer | Choice | Reason |
|---|---|---|
| API | FastAPI | Simple, async, single process |
| Orchestration | Plain Python pipeline + Pydantic | Deterministic, one model call in the normal path (ADR-0007) |
| UI | React + Vite + TypeScript | Audio capture, timers, projector view |
| App state | SQLite | Zero-ops, adequate for 4 users |
| Vectors | Chroma persistent | Owner requirement; sufficient scale |
| Embeddings | `bge-small-en-v1.5` (fastembed) | Free, local, CPU-friendly |
| Generation | OpenAI primary; Gemini fallback | Owner has both; provider interface |
| STT/TTS | OpenAI Whisper + TTS; browser TTS fallback | Quality for young children |
| Vision | Same provider | Scanned pages, project keyframes |
| OCR | PaddleOCR PP-StructureV3 in Docker | Owner requirement; layout + reading order |
| Tunnel | ngrok free for testing; stable tunnel later | Owner choice |
| Media | GoHighLevel | Existing account; direct embedding |

## 12. Data model (SQLite)

- `teams` — id, name, code_hash, created_at
- `members` — id, team_id, nickname, avatar, age_band, mode, interests_json, active
- `sessions` — id, number, title, status, plan_json, completed_at
- `open_items` — id, member_id, kind (`project` | `task`), title, status (`open` | `parked` | `done`), created_at
- `projects` — id, open_item_id, session_id, description, video_url, ghl_id, transcript, keyframes_json, status, created_at
- `games` — id, open_item_id, member_id, session_id, title, rules_json, status
- `chat_logs` — id, member_id, role, content, intent, source_ids, created_at, flagged
- `sources` — id, path/url, type, title, rights_status, visibility, hash, ingested_at, approved_by, approved_at
- `ingest_runs` — id, started_at, finished_at, status, stats_json
- `blocked_events` — id, member_id, reason, input, created_at
- `settings` — key, value

### 12.1 Storage split: relational record vs derived embedding

SQLite is the **system of record** for avatars. Chroma holds **derived indexes** that can be rebuilt from SQLite at any time.

| Data | Authoritative store | Derived vector | Purpose |
|---|---|---|---|
| Avatar identity (nickname, icon, age band, mode, interests, active) | SQLite `members` | `member_profiles_v1` | Semantic matching of content and ideas to a child |
| Session plans and status | SQLite `sessions` | — | State, not retrieval |
| Open projects/tasks and the 2-item limit | SQLite `open_items` | — | Counted constraint |
| Project videos and transcripts | GHL + SQLite `projects` | `bioglow_v1` (transcript/keyframe captions) | Project memory |
| Source chunks | Files / snapshots | `bioglow_v1` | Curriculum retrieval |
| Chat and safety logs | SQLite | — | Audit and retention |

**Profile embedding rules**

- The document is a short, non-evaluative summary: age band, mode, three interests, and themes of work the child created. No assessment, no progress score, no personal data.
- Deterministic ID: `member_<id>`; upsert on every member write.
- A `make profiles` command rebuilds the collection from SQLite.
- Deletion removes the row and the vector together.
- The profile text is also used as a **query** against `bioglow_v1` to personalize retrieval for that child.
- `member_profiles_v1` supports cross-member queries ("which child likes animals?") and similarity between profiles; it never replaces the relational record.

Why not store avatars only in Chroma: embeddings are lossy, have no uniqueness or relational constraints, cannot enforce the 12-avatar cap or the 2-open-item limit, and require re-embedding for exact field changes. Chroma's local persistent mode itself uses SQLite for metadata; the two stores are layers, not alternatives.

## 13. Operations

- Commands: `make dev`, `make ingest`, `make eval`, `make pack`.
- Local access: `http://localhost:8000`.
- LAN access: `http://<laptop-ip>:8000` plus QR code.
- Remote: ngrok tunnel (free tier shows an interstitial warning page; acceptable for testing only).
- Offline: banner + cached session pack + retrieval-only answers.
- Backup: SQLite + `chroma/` + `media/` to external drive.
- Cost estimate: **$5–15/month**; targeted ingestion vision has variable one-time cost. Build Mode and build-backed retrieval/games do not call vision at runtime.
- Git: source binaries are tracked in git by decision (ADR-0008); `data/manifest.json` records their hashes for ingestion integrity.

## 14. Acceptance criteria

1. All local documents ingested with page/slide citations.
2. Session 1–2 plan generated in under 60 seconds and matching Guide objectives and materials.
3. A child can hold push-to-talk, ask, and hear a grounded answer in under 5 seconds.
4. A project upload becomes searchable project memory.
5. A 10-question golden set is answered correctly with citations.
6. Loss of internet still shows the saved plan.
7. The two-open-items limit is enforced per child, with coach override.
8. Build Mode shows the original page image beside the extracted step.
9. Avatars are coach-managed: 4 defaults, up to 12.
10. Light editor trims, adds auto-captions and a title card, and exports.

## 15. Build plan

| Milestone | Work | Gate |
|---|---|---|
| M0 | Scaffold, Python 3.12 env, config, manifest | Repo runs |
| M1 | PDF/PPTX/XLSX ingestion, layout chunks, embeddings | All local docs cited |
| M2 | PaddleOCR + schema-first build records, targeted vision QA, link snapshots, transcripts | Source-located step and relation spot-check passes |
| M3 | Hybrid retrieval, 10-question eval, plan generator | Plan matches Guide |
| M4 | Kiosk UI, avatars, Deck view, Ask, voice | Answer <5 s |
| M5 | Idea Lab co-creation, projects, light editor, WIP limit | Upload → recall |
| M6 | Coach admin, approvals, logs, offline pack, tunnel | All acceptance criteria |

Roughly **4 weeks part-time**.

## 16. Risks

| Risk | Mitigation |
|---|---|
| PaddleOCR unsupported on Python 3.15 | Docker image with Python 3.11 |
| OCR or relation extraction misreads dense build diagrams | Preserve source page/crop, explicit uncertainty, targeted vision for unresolved fields, and manual spot-check |
| 5-year-old speech recognition | Tap-to-choose fallback; short prompts |
| GHL CDN URLs expose clips | Coach approval, no public gallery, short retention (residual risk accepted) |
| ngrok free interstitial confuses kids | Testing only; stable tunnel before regular use |
| Chroma single-process limits | Acceptable for 4 users; revisit before hosting |
| Scope creep from video editing | v1 limited to trim, captions, title card |
| Third-party snapshots stale | Manual "refresh season sources"; retrieval date stored |
| 10 vs 12 session discrepancy | Preserved and flagged |

## 17. Open items

| Item | Owner | Needed by |
|---|---|---|
| Permission to install Python 3.12 + ffmpeg, start Docker Desktop | Owner | M0 |
| GoHighLevel location ID and API credentials | Owner | M5 |
| OpenAI / Gemini API keys and monthly cap | Owner | M1 |
| Stable tunnel choice (ngrok paid vs Cloudflare Tunnel) | Owner | M6 |
| Final product name and visual identity | Owner | M4 |
| Optional EPUB/PDF files for the 8 listed books | Owner | post-v1 |
| Library scaffold (`docs/design/`, `docs/adr/`, `GLOSSARY.md`) | Agent | done |
| Full spec suite for ticket generation | Agent | done |
