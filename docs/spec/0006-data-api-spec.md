# 0006 — Data and API Specification

- **Status:** Complete — ready for tickets
- **Version:** 1.0
- **Date:** 2026-11-28
- **Depends on:** design §11–§12, ADR-0001, ADR-0002, ADR-0006
- **Umbrella requirements:** FR-01–FR-03, FR-14–FR-15, FR-23

## 1. Storage layout

```
data/
  manifest.json          committed source inventory
  bioglow.sqlite3        application state (WAL)
  chroma/                persistent vector store
  media/                 working copies of uploads
  raw/                   extraction artifacts
  chunks/                JSONL chunk exports
  reports/               ingestion and evaluation reports
  packs/                 cached session packs
  backups/               local backups (ignored)
```

## 2. SQLite schema

```sql
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE schema_version (
  version INTEGER NOT NULL
);

CREATE TABLE teams (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  code_hash TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE members (
  id TEXT PRIMARY KEY,
  team_id TEXT NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
  nickname TEXT NOT NULL,
  avatar TEXT NOT NULL,
  age_band TEXT NOT NULL CHECK (age_band IN ('5-7', '8-12')),
  mode TEXT NOT NULL CHECK (mode IN ('sprout', 'builder')),
  interests_json TEXT NOT NULL DEFAULT '[]',
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX idx_members_team ON members(team_id, active);

CREATE TABLE sessions (
  id TEXT PRIMARY KEY,
  number INTEGER NOT NULL UNIQUE CHECK (number BETWEEN 1 AND 10),
  title TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('planned', 'in_progress', 'done')),
  plan_json TEXT,
  content_version TEXT,
  completed_at TEXT
);

CREATE TABLE open_items (
  id TEXT PRIMARY KEY,
  member_id TEXT NOT NULL REFERENCES members(id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK (kind IN ('project', 'task')),
  title TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('open', 'parked', 'done')),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX idx_open_items_member ON open_items(member_id, status);

CREATE TABLE projects (
  id TEXT PRIMARY KEY,
  open_item_id TEXT NOT NULL REFERENCES open_items(id) ON DELETE CASCADE,
  session_id TEXT REFERENCES sessions(id),
  description TEXT NOT NULL DEFAULT '',
  video_url TEXT,
  ghl_id TEXT,
  transcript TEXT,
  keyframes_json TEXT NOT NULL DEFAULT '[]',
  captions_json TEXT NOT NULL DEFAULT '[]',
  status TEXT NOT NULL CHECK (status IN ('draft', 'pending', 'approved', 'rejected', 'deleted')),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE games (
  id TEXT PRIMARY KEY,
  open_item_id TEXT NOT NULL REFERENCES open_items(id) ON DELETE CASCADE,
  member_id TEXT NOT NULL REFERENCES members(id) ON DELETE CASCADE,
  session_id TEXT REFERENCES sessions(id),
  title TEXT NOT NULL,
  rules_json TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('draft', 'saved')),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE chat_logs (
  id TEXT PRIMARY KEY,
  member_id TEXT NOT NULL REFERENCES members(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('child', 'assistant')),
  content TEXT NOT NULL,
  intent TEXT,
  source_ids_json TEXT NOT NULL DEFAULT '[]',
  flagged INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE INDEX idx_chat_member_time ON chat_logs(member_id, created_at);

CREATE TABLE sources (
  id TEXT PRIMARY KEY,
  path_or_url TEXT NOT NULL UNIQUE,
  doc_type TEXT NOT NULL,
  title TEXT NOT NULL,
  rights_status TEXT NOT NULL,
  visibility TEXT NOT NULL CHECK (visibility IN ('kid', 'coach')),
  approved INTEGER NOT NULL DEFAULT 0,
  sha256 TEXT,
  retrieved_at TEXT,
  approved_by TEXT,
  approved_at TEXT,
  ingest_run_id TEXT
);

CREATE TABLE ingest_runs (
  id TEXT PRIMARY KEY,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  status TEXT NOT NULL CHECK (status IN ('running', 'ok', 'partial', 'failed')),
  stats_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE blocked_events (
  id TEXT PRIMARY KEY,
  member_id TEXT REFERENCES members(id) ON DELETE SET NULL,
  category TEXT NOT NULL,
  severity TEXT NOT NULL CHECK (severity IN ('info', 'warn', 'urgent')),
  input_redacted TEXT NOT NULL,
  action TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE INDEX idx_blocked_time ON blocked_events(created_at, severity);

CREATE TABLE cost_log (
  id TEXT PRIMARY KEY,
  provider TEXT NOT NULL,
  model TEXT NOT NULL,
  input_tokens INTEGER NOT NULL,
  output_tokens INTEGER NOT NULL,
  estimated_usd REAL NOT NULL,
  purpose TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE auth_attempts (
  id TEXT PRIMARY KEY,
  actor TEXT NOT NULL,
  ip TEXT,
  success INTEGER NOT NULL CHECK (success IN (0, 1)),
  created_at TEXT NOT NULL
);
CREATE INDEX idx_auth_attempts ON auth_attempts(actor, created_at);
```

## 3. Chroma collections

### `bioglow_v1`

- `ids`: `chunk_id`
- `documents`: chunk text
- `metadatas`: all fields from spec 0002 §6
- `embeddings`: `bge-small-en-v1.5`

### `member_profiles_v1`

- `ids`: `member_<id>`
- `documents`: short profile text (age band, mode, interests, created themes)
- `metadatas`: `member_id`, `team_id`, `age_band`, `mode`, `interests`, `updated_at`

Sync rules:

- Upsert on every member create/update.
- Rebuild with `python scripts/profiles.py --rebuild`.
- Delete with the member.
- No assessment, score, or personal data in the document.

## 4. Authentication

| Actor | Method | Lifetime |
|---|---|---|
| Child | Team code → member selection → HttpOnly session cookie | 12 h |
| Visitor | Team code → visitor-only HttpOnly session cookie | 12 h |
| Coach | 6-digit PIN → HttpOnly coach cookie | 2 h |

- Team code: 8 characters, generated by the coach, hashed with PBKDF2-HMAC-SHA256 (600,000 iterations, random salt). Store as `pbkdf2_sha256$600000$<salt>$<hash>`.
- Coach PIN: hashed the same way; 5 failures in 15 minutes → 15-minute lockout, recorded in `auth_attempts`.
- Session tokens: 32 random bytes, stored hashed, bound to `team_id` and `member_id`.
- Visitor sessions are bound to `team_id` with no `member_id`. They may read
  session boards, games, and builds; they may not read avatars, profiles, or
  saved projects.
- Cookies: `HttpOnly`, `Secure` when tunnel/LAN TLS is present, `SameSite=Strict`.
- No auth token in URLs.

## 5. API

All responses are JSON unless stated. Errors use the envelope in §6.

### 5.1 Kid

| Method | Path | Request | Response |
|---|---|---|---|
| POST | `/api/enter` | `{team_code, visitor?, mode?}` | `{avatars: [...]}` or visitor session + cookie |
| POST | `/api/enter/visitor` | `{mode?}` | visitor session |
| POST | `/api/select-member` | `{member_id}` | `{member, mode}` |
| GET | `/api/session` | — | current kid/visitor session |
| GET | `/api/avatars` | — | active avatars (not visitors) |
| GET | `/api/profile` | — | member profile (not visitors) |
| GET | `/api/today` | — | `Plan` + session status |
| POST | `/api/ask` | `{text}` | `Answer` |
| POST | `/api/voice/transcribe` | multipart audio | `{text}` |
| POST | `/api/tts` | `{text, mode}` | `audio/mpeg` |
| GET | `/api/ideas?session=` | — | `[Idea]` |
| POST | `/api/ideas/{id}/make-mine` | — | `{co_creation_id, question, choices}` |
| POST | `/api/co-create/{id}/answer` | `{choice}` | next question or `Game` |
| GET | `/api/projects` | — | approved gallery |
| POST | `/api/projects` | multipart + fields | `{project_id, status}` |
| PATCH | `/api/projects/{id}` | `{title?, trim?, captions?}` | updated project |
| POST | `/api/projects/{id}/render` | `{edits}` | `{job_id}` |
| GET | `/api/projects/{id}/render/{job_id}` | — | `{status, url?}` |

### 5.2 Coach

| Method | Path | Request | Response |
|---|---|---|---|
| POST | `/api/coach/login` | `{pin}` | coach cookie |
| GET | `/api/coach/status` | — | ingest + index health |
| GET | `/api/coach/sources?status=` | — | source list |
| POST | `/api/coach/sources/{id}/approve` | `{reason?}` | updated source |
| POST | `/api/coach/sources/{id}/reject` | `{reason}` | updated source |
| GET | `/api/coach/members` | — | avatars |
| POST | `/api/coach/members` | `{nickname, avatar, age_band, mode, interests}` | member |
| PATCH | `/api/coach/members/{id}` | partial | member |
| DELETE | `/api/coach/members/{id}` | — | 204 |
| GET | `/api/coach/team` | — | team + materials + settings |
| PATCH | `/api/coach/team` | partial | team |
| GET | `/api/coach/logs?severity=` | — | blocked events |
| POST | `/api/coach/sessions/{n}/regenerate` | — | `{pack_id}` |
| POST | `/api/coach/packs/build` | `{sessions?, modes?}` | `{job_id}` |
| POST | `/api/coach/ingest` | `{stage?}` | `{run_id}` |
| GET | `/api/coach/ingest/{run_id}` | — | run status |

## 6. Error envelope

```json
{
  "error": {
    "code": "WIP_LIMIT",
    "message": "You have two things open. Finish one or park one.",
    "details": {"open_items": ["...", "..."]}
  }
}
```

Codes: `BAD_REQUEST`, `UNAUTHORIZED`, `FORBIDDEN`, `NOT_FOUND`, `WIP_LIMIT`, `RATE_LIMITED`, `OFFLINE`, `BLOCKED`, `UPSTREAM`, `INTERNAL`.

Status mapping: 400, 401, 403, 404, 409, 429, 503, 422, 502, 500.

## 7. Rate limits

| Scope | Limit |
|---|---|
| Kid request | 10/minute per session |
| Voice upload | 6/minute per session |
| Coach login | 5 attempts / 15 minutes |
| Ingest trigger | 1 / 10 minutes |
| Per IP | 30/minute |

## 8. Media storage

- Local working copy: `data/media/{project_id}/source.ext`
- Rendered output: `data/media/{project_id}/render.mp4`
- GHL: canonical playback URL stored in `projects.video_url`
- No GHL URL is written to docs or logs in plain text outside the database.

## 9. Backup and restore

Backup includes: `bioglow.sqlite3`, `chroma/`, `media/`, `packs/`, `manifest.json`.

- Use SQLite `.backup` while the app is running.
- Restore verifies schema version and manifest hashes.
- A restore into a different path must rewrite no absolute paths.

## 10. Acceptance criteria

| ID | Criterion |
|---|---|
| DAT-01 | Schema migrates from empty to v1 without manual steps |
| DAT-02 | Foreign keys and WIP constraint enforced |
| DAT-03 | Only 2 open items per member; coach override is audited |
| DAT-04 | Chroma metadata round-trips all required fields |
| DAT-05 | Profile vectors rebuild from SQLite |
| API-01 | All endpoints return the documented schemas |
| API-02 | Auth cookies are HttpOnly and SameSite=Strict |
| API-03 | Rate limits and lockout work |
| API-04 | Errors never expose stack traces or secrets |
| API-05 | Backup/restore reproduces a working instance |
| API-06 | No auth token appears in a URL or log |
