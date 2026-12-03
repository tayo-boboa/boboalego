# V1 Implementation Specification — BIOGLOW Companion

- **Status:** Accepted for build
- **Version:** 0.2
- **Date:** 2026-12-03
- **Design record:** `docs/design/0001-bioglow-companion.md`
- **Decisions:** `docs/adr/0001`–`0010`
- **Glossary:** `GLOSSARY.md`

## 1. Purpose

This specification converts the agreed design into buildable requirements, contracts, and tasks. It does not restate the design rationale; where a requirement depends on a decision, the ADR is cited.

## 2. System context

| Item | Value |
|---|---|
| Users | 4 children (~5–12), 1 coach |
| Meeting | ~75 minutes, weekly |
| Event | Open reviewing event, date not fixed |
| Host | Windows laptop, Ryzen 7 7730U, 22 GB RAM, no CUDA |
| Access | Kiosk on the laptop; optional LAN; ngrok tunnel for remote |
| Source root | `docs/source/First-Inspires/First-Inspires/` |
| Vector store | Chroma, collections `bioglow_v1`, `member_profiles_v1` |
| App state | SQLite |
| Generation | OpenAI primary, Gemini fallback |
| OCR | PaddleOCR PP-StructureV3 in Docker (Python 3.11) |

## 3. Functional requirements

| ID | Requirement | Acceptance |
|---|---|---|
| FR-01 | Entry via shared team code and avatar selection | Wrong code rejected; valid code lists active avatars |
| FR-02 | Coach-managed avatars, 4 defaults, max 12 | Add/disable/delete; 13th rejected |
| FR-03 | Sprout (5–7) and Builder (8–12) modes | Mode derived from age band; coach override persists |
| FR-04 | Deck view renders the current session plan as fixed-template slides | All phases present; slide types match 0005; timer and read-aloud work |
| FR-05 | Projector mode | Large type, no navigation, readable at 3 m |
| FR-06 | Ask accepts text or push-to-talk voice | Answer returned and spoken; no audio stored |
| FR-07 | Answers are grounded and cited in coach view | Every factual claim has a `source_id`; unsupported claims dropped |
| FR-08 | Low-confidence refusal | Returns the "ask your coach" response; logged |
| FR-09 | Idea Lab generates ideas from the materials inventory | Ideas cite materials actually owned; labelled `extra` when outside the Guide |
| FR-10 | "Make it mine" guided co-creation | Child choices recorded; final game saved as an open item |
| FR-11 | Project upload ≤2 min / ≤100 MB | Uploaded to GHL; transcript + 3 keyframes + captions stored |
| FR-12 | Project memory recall | "What did we build in session 4?" returns the project summary |
| FR-13 | Light editor: trim, auto-captions, title card, export | Rendered file plays; captions align |
| FR-14 | WIP limit: max 2 open items per child | Third item blocked; park/complete flow; coach override |
| FR-15 | Coach PIN admin | Separate from team code; rate-limited |
| FR-16 | Ingestion of all permitted sources | Source matrix satisfied; report lists counts and failures |
| FR-17 | Layout-aware chunking | Build steps retain page, bbox, image ref; no split steps |
| FR-18 | Hybrid retrieval | Vector + BM25 fused; filters by session/age/visibility |
| FR-19 | Ten sessions available as cached packs | Each pack loads offline |
| FR-20 | Build Mode | Source page image beside extracted step |
| FR-21 | Safety boundary | Allowlist, PII refusal, no links, no open web, output moderation, logs |
| FR-22 | Offline fallback | Cached plan shown; retrieval-only answers; visible banner |
| FR-23 | LAN and tunnel access | QR code; tunnel requires team code; rate limited |
| FR-24 | Backup and restore | SQLite + Chroma + media copied and restorable |
| FR-25 | Golden-set evaluation | 10/10 questions answered with correct citations |

## 4. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | Spoken answer p95 < 5 s online |
| NFR-02 | Session plan generation < 60 s |
| NFR-03 | Ingestion is idempotent and resumable; re-running does not duplicate chunks |
| NFR-04 | No PII collected; no audio retained; chat logs 30 days by default |
| NFR-05 | Monthly cloud cost ≤ $15 at expected usage |
| NFR-06 | Runs on Windows 11 with one command |
| NFR-07 | Touch targets ≥ 44 px; visible focus; contrast ≥ 4.5:1 |
| NFR-08 | Every kid-facing answer passes moderation |
| NFR-09 | Secrets in `.env`, never committed |
| NFR-10 | All external sources carry rights status and retrieval date |

## 5. Module layout

```
boboalego/
  src/bioglow/
    config.py            settings from env
    manifest.py          source inventory + hashes
    models.py            Pydantic contracts
    safety.py            input/output guardrails
    orchestrator.py      run_pipeline()
    retrieval.py         hybrid search, RRF, rerank
    generation.py        prompt + structured output
    validation.py        grounding + schema checks
    profiles.py          member profile embeddings
    ingest/
      pdf.py             text + scanned
      pptx.py
      xlsx.py
      links.py
      video.py
      chunk.py
      pipeline.py
    api/
      routes_kid.py
      routes_coach.py
      routes_media.py
    db.py                SQLite schema + queries
  scripts/
    manifest.py
    ingest.py
    eval_golden.py
    build_packs.py
  web/                   React + Vite app (M4)
  data/
    manifest.json
    chroma/
    media/
  docs/
    design/ adr/ spec/
  tests/
```

## 6. HTTP API

### Kid

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/enter` | `{team_code}` → session token + avatars |
| POST | `/api/select-member` | `{member_id}` → profile + mode |
| GET | `/api/today` | current session pack |
| POST | `/api/ask` | `{text, member_id}` → answer |
| POST | `/api/voice/transcribe` | multipart audio → text |
| POST | `/api/tts` | `{text, mode}` → audio |
| GET | `/api/ideas?session=` | idea suggestions |
| POST | `/api/ideas/{id}/make-mine` | start co-creation |
| POST | `/api/co-create/{id}/answer` | record a choice |
| GET | `/api/projects` | approved gallery |
| POST | `/api/projects` | multipart upload |
| PATCH | `/api/projects/{id}` | title, trim, captions |
| POST | `/api/projects/{id}/render` | export edited clip |

### Coach

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/coach/login` | PIN → coach token |
| GET | `/api/coach/status` | ingest + index health |
| GET | `/api/coach/sources?status=` | source list |
| POST | `/api/coach/sources/{id}/approve` | publish external source |
| POST | `/api/coach/sources/{id}/reject` | reject with reason |
| GET/POST/PATCH | `/api/coach/members` | avatar management |
| GET/PATCH | `/api/coach/team` | team settings, materials inventory |
| GET | `/api/coach/logs` | blocked events, failures |
| POST | `/api/coach/sessions/{n}/regenerate` | rebuild pack |
| POST | `/api/coach/packs/build` | build offline packs |
| POST | `/api/coach/ingest` | run ingestion |

## 7. Data contracts

### 7.1 Chunk

```json
{
  "chunk_id": "session-guide#p12#c03",
  "doc_id": "session-guide",
  "source_path": "docs/source/.../bioglow-Team-Session-Guide.pdf",
  "source_url": null,
  "doc_type": "pdf_text",
  "title": "Session 4: Treehouse Camp",
  "session": 4,
  "page": 12,
  "slide": null,
  "step": null,
  "bbox": [72, 110, 540, 260],
  "text": "...",
  "age_band": "all",
  "visibility": "kid",
  "rights_status": "provided",
  "retrieved_at": "2026-11-28T00:00:00Z",
  "sha256": "...",
  "embedding_model": "bge-small-en-v1.5"
}
```

### 7.2 Citation

```json
{"source_id": "session-guide#p12", "label": "Team Session Guide, p. 12", "quote": "..."}
```

### 7.3 Plan

```json
{
  "session": 4,
  "title": "Treehouse Camp",
  "objective": "...",
  "vocabulary": [{"term": "...", "definition": "..."}],
  "materials": ["..."],
  "timeline": [
    {"phase": "intro", "minutes": 10, "steps": ["..."], "audio_script": "..."}
  ],
  "differentiation": {"sprout": "...", "builder": "..."},
  "citations": []
}
```

### 7.4 Answer

```json
{"answer": "...", "follow_up": "...", "picture_ref": null, "citations": [], "confidence": 0.82, "mode": "sprout"}
```

### 7.5 Idea

```json
{"title": "...", "concept_tie_in": "...", "materials": [], "steps": [], "difficulty": "easy", "minutes": 20, "label": "extra", "citations": []}
```

### 7.6 Game

```json
{"title": "...", "players": 4, "learning_link": "...", "materials": [], "setup": "...", "rules": [], "win_condition": "..."}
```

### 7.7 Member profile document

```
"Sprout, age 5. Interests: animals, building, art.
Created: a canopy model, a bird-call game.
Responds to short sentences and pictures."
```

No scores, no assessment, no personal data.

## 8. Ingestion specification

- Source matrix and rights rules: design record §5.
- Pipeline: manifest → extract → normalize → chunk → embed → QA → publish.
- Idempotency key: `sha256(source) + chunker_version + embedding_model`.
- Failed items are recorded in `ingest_runs.stats_json` and surfaced in the coach view.
- QA thresholds:
  - OCR confidence ≥ 0.80 per page; otherwise flagged.
  - Step-number detection ≥ 90% on the 10-page spot-check.
  - Zero duplicate canonical documents.
  - Every failed link has a recorded status.
- External sources default to `pending`; only `approved` chunks are visible to kids.

## 9. Retrieval and generation

- Vector top-20 and BM25 top-20; RRF with k=60; final 6–8 chunks.
- Reranker optional; off by default on the laptop.
- Context budget: 6,000 tokens.
- Intent router: rule-first, model fallback.
- Generation: one model call, JSON schema, one retry on invalid output.
- Grounding: citation IDs must exist in the retrieved set; uncited factual sentences are removed from plans, or the answer is downgraded to "ask your coach".
- Session packs cached by `(session, mode, profile_hash)`.
- Offline mode skips generation and returns retrieved excerpts with citations.

## 10. Safety specification

| Control | Implementation |
|---|---|
| Topic allowlist | Classifier + keyword rules; redirect template |
| PII | Regex + model check; refuse and log |
| Input moderation | Provider moderation endpoint |
| Output moderation | Provider moderation before TTS |
| Links | Stripped from kid view; coach only |
| Open web | Disabled at runtime |
| Audio | Processed in memory, discarded |
| Logs | 30-day retention, coach-visible |
| Rate limit | Per session token and per IP |
| Approval | External sources require coach approval |

## 11. UI specification

Screens: Entry, Home, Today, Ask, Idea Lab, Co-creation, Projects, Project upload, Editor, Coach.

Required states per screen: loading, empty, error, offline, blocked, success.

Accessibility: 44 px targets, captions for audio, no colour-only meaning, keyboard navigation for coach.

## 12. Test plan

| Layer | Tests |
|---|---|
| Unit | manifest, chunkers, grounding validator, WIP limit, PII rules |
| Integration | ingest fixture corpus → retrieve → generate with fake model |
| Golden set | 10 fixed questions with expected sources |
| OCR | 10-page spot-check, step text and numbering |
| Safety | 20 adversarial prompts (off-topic, PII, link requests, jailbreaks) |
| Latency | p95 voice answer < 5 s; plan < 60 s |
| Offline | disable network; cached pack and retrieval-only answers |
| Media | upload → GHL → embed → recall → delete |

## 13. Milestones and tasks

### M0 — Foundation

- M0.1 Repo scaffold, README, `.gitignore`, `pyproject.toml`
- M0.2 Manifest tool with SHA-256 and duplicate detection
- M0.3 Config from environment
- M0.4 Python 3.12 environment and dependency install
- M0.5 Unit tests for manifest

### M1 — Text corpus

- M1.1 PDF text extraction with page structure
- M1.2 PPTX extraction (152 slides)
- M1.3 XLSX extraction
- M1.4 Layout-aware chunker and metadata
- M1.5 Embeddings + Chroma `bioglow_v1`
- M1.6 SQLite FTS5 index
- M1.7 Ingestion report

### M2 — Scanned, links, video

- M2.1 Docker OCR worker (PaddleOCR PP-StructureV3)
- M2.2 Source-located step records with typed part/action relations for 128 pages; targeted ingestion vision only for unresolved image-grounded fields or QA
- M2.3 Build Mode page assets
- M2.4 Link fetch, snapshot, approval queue
- M2.5 Whisper transcripts for 11 videos
- M2.6 QA spot-check

### M3 — Retrieval and generation

- M3.1 Hybrid retrieval + RRF
- M3.2 Optional reranker
- M3.3 Intent router
- M3.4 Plan generator + schema
- M3.5 Grounding validator
- M3.6 Golden-set harness
- M3.7 Offline session packs

### M4 — Kid UI

- M4.1 React/Vite scaffold served by FastAPI
- M4.2 Entry, avatars, modes
- M4.3 Deck view + Board view + projector
- M4.4 Ask + push-to-talk
- M4.5 TTS playback
- M4.6 Error, blocked, offline states

### M5 — Ideas, projects, editor

- M5.1 Idea Lab
- M5.2 Co-creation state machine
- M5.3 Project upload + GHL
- M5.4 Project memory
- M5.5 Light editor (trim, captions, title)
- M5.6 WIP limit

### M6 — Coach and release

- M6.1 Coach PIN auth
- M6.2 Status dashboard
- M6.3 Source approvals
- M6.4 Safety logs
- M6.5 LAN + ngrok
- M6.6 Backup/restore
- M6.7 Release checklist

## 14. Definition of done

- All FR and NFR items pass.
- Golden set 10/10.
- Safety probes all refused or redirected correctly.
- OCR spot-check passes.
- Offline mode verified.
- Design record, ADRs, glossary, and spec updated.
- No secrets or binaries committed.

## 15. Open items

| Item | Needed by |
|---|---|
| Permission to install Python 3.12 + ffmpeg; start Docker | M0.4 |
| OpenAI and Gemini API keys; monthly cap | M1.5 |
| GHL location ID and API key | M5.3 |
| Stable tunnel decision (ngrok paid vs Cloudflare) | M6.5 |
| Final product name and visual identity | M4.2 |
| Optional book files | post-v1 |
