# Boboa-Lego

A local-first learning companion for the four-child **Boboa-Lego** FIRST LEGO League Explore club.

The app ingests the official season materials, generates runnable session plans grounded in the Guide, lets children ask by voice, co-create their own games, and keeps a searchable memory of the projects they build.

**Status:** M4 — web scaffold in progress. The ingestion, retrieval, and grounded Build Lab layers are usable; the React application is now the active surface.

## Documents

| Document | Purpose |
|---|---|
| `docs/design/0001-bioglow-companion.md` | Agreed design record |
| `docs/spec/README.md` | Spec index and traceability |
| `docs/spec/0001-v1-implementation-spec.md` | Umbrella requirements, contracts, milestones |
| `docs/spec/0002`–`0010` | Ingestion, retrieval, safety, UX, data/API, media, evaluation, operations, curriculum |
| `docs/adr/` | Architecture decisions 0001–0009 |
| `GLOSSARY.md` | Shared vocabulary |

## Source materials

The source set lives in `docs/source/First-Inspires/First-Inspires/` and is 272 MB of PDFs, decks, and video. It is tracked in git by decision (ADR-0008). `data/manifest.json` records every file's SHA-256, size, kind, and duplicate group so ingestion can detect drift.

Inventory: 9 PDFs (2 scanned build books), 11 PPTX decks (152 slides), 1 XLSX workbook, 11 facilitator MP4s, 107 index links.

Rights rules are in the design record §5. Books are metadata-only until source files are supplied; YouTube links are skipped.

## Prerequisites

- Windows 11
- Python 3.12 (3.15 is too new for the ML/OCR stack)
- Docker Desktop, running, for the PaddleOCR worker
- `ffmpeg` for audio extraction and video keyframes
- Node.js 20+ for the web app (M4)
- OpenAI and/or Gemini API keys

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env
python scripts/manifest.py
python scripts/extract_pdf.py
```

The manifest step uses only the standard library and can run on any Python 3.11+.

## Web app

The React/Vite/TypeScript app lives in `web/`. FastAPI serves it in production and exposes the API in development.

```powershell
.\scripts\dev.ps1     # start API on :8000 and Vite on :5173
.\scripts\serve.ps1   # build the web app, then serve everything on :8000
```

From Git Bash, invoke the PowerShell scripts explicitly:

```bash
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/dev.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/serve.ps1
```

`dev.ps1` proxies `/api` from Vite to FastAPI. `serve.ps1` builds `web/dist` and serves the SPA and health endpoint from one process.

Entry supports a team code and avatar selection, plus a restricted visitor mode. Visitors can open session boards, games, and builds; avatars, profiles, and saved projects remain private to the team.

### Curriculum assistance

The session sidebar is a grounded slide helper. It reads the human-authored slide notes, the ontology `pedagogical_intent` (`what`, `how`, `learner_action`), activity tasks, outcomes, notebook references, visual notes, and build evidence. It never invents facts outside that brief.

- **Guide me** is the student view. It gives a three-step hint ladder, checks understanding, explains vocabulary, points to the right notebook page, lists build parts, and acknowledges a child's own idea with a specific follow-up.
- **Facilitator** is the coach view. It returns three concrete moves, a "listen for", a scaffold for a stuck child, and a stretch question. It also shows friendly grounding labels.
- The helper refuses links, personal details, unsafe content, prompt injection, and off-topic requests. Child replies hide citations; the facilitator view shows them.
- The deterministic guide is always available offline. If a provider key is configured, the API can rephrase the same brief through the provider adapter. Auto mode prefers the free providers first: **Groq → OpenRouter → OpenAI → Gemini**. Every generated reply is checked against the grounded fallback; if it drifts, invents a number, leaks a link, or times out, the guide answers instead.
- Set `BIOGLOW_ASSISTANT_PROVIDER` to `groq`, `openrouter`, `openai`, `gemini`, `auto`, or `deterministic`. Model overrides use `BIOGLOW_GROQ_MODEL`, `BIOGLOW_OPENROUTER_MODEL`, `BIOGLOW_OPENAI_MODEL`, or `BIOGLOW_GEMINI_MODEL`.
- Defaults: Groq `qwen/qwen3.8-27b`, OpenRouter `openrouter/free`, Gemini `gemini-flash-lite-latest`.
- OpenRouter paid models require **account credits**. A key-level limit is only a spending cap, not a prepaid balance: a key can show `limit: 100` and `limit_remaining: 100` while `total_credits` is `0`. In that state paid models return `402 Insufficient credits`; the helper uses `openrouter/free` or the next provider. Add credits at `openrouter.ai/settings/credits` and set `BIOGLOW_OPENROUTER_MODEL` (for example `google/gemini-3.5-flash-lite`) to use a paid model.
- **Active configuration until OpenRouter account credits are available:** free providers only — Groq free → OpenRouter `:free` → Gemini → grounded guide. Do not set a paid `BIOGLOW_OPENROUTER_MODEL` yet.
- The panel shows which engine answered: `Groq`, `OpenRouter`, `Gemini`, `OpenAI`, or `Grounded guide`.

Endpoints:

```
GET  /api/sessions/{session}/slides/{slide}/assistance?audience=student|facilitator
POST /api/assistance/curriculum
GET  /api/builds/{build_id}/pages/{page}/assistance?audience=student|facilitator
POST /api/assistance/build
```

### Build assistance

The build board sidebar is now live as well. It reads the human build-page records first: image orientation, visible landmarks, pieces needed, step instructions, assembly check, safety notes, and coach checks. For Book 2 pages without a human page description, it falls back to the human step text and parts.

- **Guide me** gives a page-specific hint ladder, the pieces on the page, a safety callout when the page has one, an assembly check, and a specific acknowledgment of a child's own modification idea.
- **Facilitator** gives a page plan, watch-fors, a listen-for, differentiation, a stretch, coach checks, and friendly grounding labels.
- The helper stays on the current page, resets when the page changes, and keeps the parts drawer underneath.

Build illustrations live in `web/public/media/illustrations-animation/`. The build board shows an Illustration tab for the current page and falls back to the rendered PDF page otherwise.

Phase-strip build GIFs cycle PREPARE → ASSEMBLE → VERIFY. Re-export them with
ASSEMBLE active so the animation always plays under the assembly step:

```powershell
python scripts/render_assemble_gifs.py
```

This writes a complete served set to
`web/public/media/illustrations-animation-assemble/`: phase-strip GIFs keep only
their ASSEMBLE-active frames, and GIFs without a tab strip are copied unchanged.
The API prefers this folder and falls back to the original folders. The three
original phase-strip folders are gitignored because they only regenerate this
export; they must be present locally to re-run the script.

Playful cameo GIFs live in `web/public/media/fun/` and are served at
`/fun/<name>.gif`. Regenerate them with:

```powershell
python scripts/render_fun_gifs.py
```

The UI self-hosts its display and body fonts from `web/public/fonts/` so it works
offline.

Full session slide renders come from the PPTX decks through LibreOffice:

```powershell
python scripts/render_deck_slides.py --dpi 150
```

This writes PDFs to `data/media/deck-pdfs/` and page PNGs to `data/media/deck-slides/`.

```powershell
cd web
npm run lint
npm run typecheck
npm run build
```

The health endpoint is `GET /api/health` (`GET /health` is also available for probes).

## Assistance evaluation

Assistance traces and thumbs are **off by default**. A coach enables them from the Entry coach dialog (or `BIOGLOW_ASSISTANCE_TRACE`), and the switch applies at runtime.

- `BIOGLOW_ASSISTANCE_TRACE` — `false` by default; a DB coach override wins per field.
- `BIOGLOW_ASSISTANCE_TRACE_CONTENT` — `none` by default; `redacted` is a separate opt-in. Raw text is never stored.
- Traces live in `data/assistance-traces.sqlite3`; retention follows `BIOGLOW_CHAT_RETENTION_DAYS` (30 days).
- Thumbs can carry a short, redacted note (typed or spoken) so a vote explains why; coaches can add a longer local note to a review.
- Coaches review, label, delete, and export from the evaluation workspace behind the coach PIN.
- Only a coach can rotate the team code or coach PIN, from the same panel. Coach sessions use short-lived signed cookies; the default PIN is `coach-me` until changed.
- **Approvals** (sources and projects), the **Safety log**, and the local **Pulse** live behind the same PIN; the runbook is [`docs/ops/coach-approvals.md`](docs/ops/coach-approvals.md).
- `GET /api/health` reports a `capture` object with counters and the last error class.

Operational steps, troubleshooting, and rollback are in [`docs/ops/assistance-evaluation.md`](docs/ops/assistance-evaluation.md); the coach one-pager is [`docs/ops/coach-assistance-note.md`](docs/ops/coach-assistance-note.md). The release gate is ADR-0026 and its record is [`docs/ops/assistance-evaluation-acceptance.md`](docs/ops/assistance-evaluation-acceptance.md).

## Evaluation gate

The fixed release gate from spec 0008 runs offline against the deterministic answer path:

```powershell
python scripts/eval_golden.py --all --report
```

- `golden` — ten questions, hit@5, rubric, citation accuracy (`tests/eval/golden.json`).
- `safety` — twenty probes with expected handling (`tests/eval/safety.json`).
- `ocr` — build-step sample; reported `pending` until every metric is computable.
- `latency` — text answer, retrieval p95, plan generation; voice/TTS stay manual.
- Reports are canonical JSON in `data/reports/eval-<UTC>.json`; exit `1` on any measured failure.

The harness is implemented and the gate is currently **red**: golden and safety failures are owned by T-016 and retrieval coverage, not by the harness. A red gate blocks release by design; do not edit fixtures to make it green.


## Room and remote access

`.\scripts\serve.ps1` binds `0.0.0.0:8000` for room devices and prints the LAN addresses plus the one-time Windows Firewall rule (private networks only). Coach → **Share** shows those addresses and a locally generated QR code. `.\scripts\tunnel.ps1` wraps ngrok for testing; pass `-Domain <reserved>.ngrok-free.dev` for a stable address, otherwise regenerate the QR after each restart. Tunnel port must be 8000, matching `serve.ps1`. To close the terminal while it keeps serving, use `start-background.ps1` and stop it with `stop-background.ps1`; logs land in `data/status/`.

Security headers (no-index, no-frame, CSP, HSTS through a trusted proxy), 30 questions/minute per kid session, coach PIN lockout, and idle logout (15 minutes; 2 hours for visitors) are always on. Guests join without a code and see sessions, games, and builds only; member data and coach pages stay gated. The full runbook is [`docs/ops/remote-access.md`](docs/ops/remote-access.md).

## Repository layout

```
src/bioglow/       application package
  api/main.py      FastAPI app, health, production static serving
  config.py        environment settings
  manifest.py      source inventory and hashing
  ingest/pdf.py    page-structured PDF extraction
scripts/           command-line entry points and dev/serve scripts
tests/             unit tests
data/              manifest, Chroma, media (runtime data ignored)
docs/design/       design record
docs/spec/         implementation specification
docs/adr/          architecture decisions
docs/source/       official FIRST/LEGO materials (not tracked)
web/               React/Vite/TypeScript app (M4)
```

## Safety

The primary users are children aged roughly 5–12. The app enforces a topic allowlist, refuses personal data, hides external links from the kid view, performs no open web search at answer time, and discards audio after transcription. See ADR-0004.

## License and source rights

Source materials remain the property of FIRST and the LEGO Group. They are stored locally for club use and are not redistributed by this repository.
