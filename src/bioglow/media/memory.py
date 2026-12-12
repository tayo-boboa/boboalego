"""Local project memory: approved team projects, redacted and recallable.

No cloud hosting and no GHL dependency. A project keeps its local media,
transcript segments, keyframes, and captions in SQLite plus the local media
folder. Recall is team-level and only approved projects are searchable.
"""

from __future__ import annotations

import contextlib
import json
import re
import secrets
import shutil
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from bioglow.ingest.video import redact_text

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB = ROOT / "data" / "projects.sqlite3"
DEFAULT_MEDIA = ROOT / "data" / "media"

ProjectStatus = Literal["pending", "approved", "rejected", "deleted"]
STATUSES: tuple[ProjectStatus, ...] = (
    "pending",
    "approved",
    "rejected",
    "deleted",
)

_RECALL_PATTERN = re.compile(
    r"\b(?:what did we (?:build|make|do)|last (?:time|session|week)|"
    r"our (?:project|build|model)|tell me about our|remember)\b",
    re.IGNORECASE,
)
_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "did",
        "do",
        "for",
        "how",
        "i",
        "in",
        "is",
        "it",
        "last",
        "make",
        "me",
        "my",
        "of",
        "on",
        "or",
        "our",
        "the",
        "time",
        "to",
        "was",
        "we",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "you",
    }
)

_SCHEMA = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  session INTEGER,
  description TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected', 'deleted')),
  video_path TEXT,
  transcript_json TEXT NOT NULL DEFAULT '[]',
  keyframes_json TEXT NOT NULL DEFAULT '[]',
  captions TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  approved_at TEXT
);

CREATE TABLE IF NOT EXISTS project_chunks (
  chunk_id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  text TEXT NOT NULL,
  session INTEGER,
  approved INTEGER NOT NULL DEFAULT 0,
  kind TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_project_chunks_project
  ON project_chunks(project_id);
CREATE INDEX IF NOT EXISTS idx_project_chunks_approved
  ON project_chunks(approved, session);
"""


@dataclass(frozen=True)
class TranscriptSegment:
    start: float
    end: float
    text: str


@dataclass(frozen=True)
class Keyframe:
    time: float
    caption: str


@dataclass(frozen=True)
class ProjectRecord:
    id: str
    title: str
    session: int | None
    description: str
    status: ProjectStatus
    video_path: str | None
    transcript: tuple[TranscriptSegment, ...]
    keyframes: tuple[Keyframe, ...]
    captions: str
    created_at: str
    updated_at: str
    approved_at: str | None

    def to_public(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "session": self.session,
            "description": self.description,
            "status": self.status,
            "video_url": (
                f"/media/{self.video_path}" if self.video_path else None
            ),
            "transcript": [
                {
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text,
                }
                for segment in self.transcript
            ],
            "keyframes": [
                {"time": frame.time, "caption": frame.caption}
                for frame in self.keyframes
            ],
            "captions": self.captions,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "approved_at": self.approved_at,
        }


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _safe(text: object) -> str:
    return " ".join(str(text or "").split())


def _redact(text: object) -> str:
    return redact_text(_safe(text))[0]


def _tokens(text: str) -> set[str]:
    return {
        word
        for word in re.findall(r"[a-z0-9]+", text.lower())
        if len(word) >= 3 and word not in _STOPWORDS
    }


def _sentence(text: str) -> str:
    value = _safe(text)
    if not value:
        return ""
    if value[-1] not in ".!?":
        value += "."
    return value


def _child_safe(text: str) -> str:
    return (
        text.replace("[REDACTED_NAME]", "a team member")
        .replace("[REDACTED_LOCATION]", "our area")
        .replace("[REDACTED_URL]", "")
        .replace("[REDACTED_EMAIL]", "")
        .replace("[REDACTED_PHONE]", "")
        .replace("[REDACTED_POSTCODE]", "")
    )


def _capitalize(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


def _transcript_from_json(value: str) -> tuple[TranscriptSegment, ...]:
    rows = json.loads(value or "[]")
    return tuple(
        TranscriptSegment(
            start=float(row.get("start") or 0),
            end=float(row.get("end") or 0),
            text=str(row.get("text") or ""),
        )
        for row in rows
        if isinstance(row, Mapping)
    )


def _keyframes_from_json(value: str) -> tuple[Keyframe, ...]:
    rows = json.loads(value or "[]")
    return tuple(
        Keyframe(
            time=float(row.get("time") or 0),
            caption=str(row.get("caption") or ""),
        )
        for row in rows
        if isinstance(row, Mapping)
    )


def _record(row: sqlite3.Row) -> ProjectRecord:
    return ProjectRecord(
        id=str(row["id"]),
        title=str(row["title"]),
        session=int(row["session"]) if row["session"] is not None else None,
        description=str(row["description"] or ""),
        status=row["status"],
        video_path=(
            str(row["video_path"]) if row["video_path"] is not None else None
        ),
        transcript=_transcript_from_json(str(row["transcript_json"] or "[]")),
        keyframes=_keyframes_from_json(str(row["keyframes_json"] or "[]")),
        captions=str(row["captions"] or ""),
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
        approved_at=(
            str(row["approved_at"]) if row["approved_at"] is not None else None
        ),
    )


def _chunks(record: ProjectRecord) -> list[tuple[str, str]]:
    """Return (kind, text) chunks for one project."""
    chunks: list[tuple[str, str]] = []
    summary = _safe(record.title)
    if record.description:
        summary = f"{summary}. {_sentence(record.description)}"
    if record.session:
        summary = f"{summary} Session {record.session}."
    if summary:
        chunks.append(("summary", summary))

    group: list[str] = []
    group_start = 0.0
    for segment in record.transcript:
        if group and (
            segment.end - group_start >= 45 or len(group) >= 4
        ):
            chunks.append(("transcript", " ".join(group)))
            group = []
        if not group:
            group_start = segment.start
        if segment.text:
            group.append(segment.text)
    if group:
        chunks.append(("transcript", " ".join(group)))

    for frame in record.keyframes:
        if frame.caption:
            chunks.append(("keyframe", frame.caption))
    if record.captions:
        chunks.append(("captions", record.captions))
    return chunks


def project_summary(record: ProjectRecord, age_mode: str = "builder") -> str:
    """Return a short, child-safe summary of one project."""
    description = _sentence(record.description)
    if not description and record.transcript:
        description = _sentence(
            next(
                (segment.text for segment in record.transcript if segment.text),
                "",
            )
        )
    caption = next(
        (frame.caption for frame in record.keyframes if frame.caption), ""
    )
    if age_mode == "sprout":
        parts = [f"Your team built {_child_safe(record.title)}."]
        if description:
            parts.append(_capitalize(_child_safe(description)))
        if caption:
            parts.append(_child_safe(_sentence(caption)))
        return " ".join(parts)[:520]
    lead = f"Last time your team built {_child_safe(record.title)}"
    if record.session:
        lead += f" in Session {record.session}"
    lead += "."
    parts = [lead]
    if description:
        parts.append(_capitalize(_child_safe(description)))
    if caption:
        parts.append(f"It looked like: {_child_safe(_sentence(caption))}")
    return " ".join(parts)[:700]


class ProjectStore:
    """SQLite-backed local project memory and media folder."""

    def __init__(
        self,
        db_path: Path = DEFAULT_DB,
        media_dir: Path = DEFAULT_MEDIA,
        *,
        known_names: Sequence[str] = (),
    ) -> None:
        self.db_path = Path(db_path)
        self.media_dir = Path(media_dir)
        self.known_names = tuple(
            name for name in known_names if name.strip()
        )
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.media_dir.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _redact_known(self, text: object) -> str:
        value = _redact(text)
        for name in sorted(self.known_names, key=len, reverse=True):
            value = re.sub(
                rf"\b{re.escape(name)}\b",
                "[REDACTED_NAME]",
                value,
                flags=re.IGNORECASE,
            )
        return value

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with contextlib.closing(self._connect()) as connection:
            connection.executescript(_SCHEMA)
            connection.commit()

    def create(
        self,
        *,
        title: str,
        session: int | None = None,
        description: str = "",
        transcript: Sequence[TranscriptSegment] = (),
        keyframes: Sequence[Keyframe] = (),
        captions: str = "",
        video_path: str | None = None,
        status: ProjectStatus = "pending",
        project_id: str | None = None,
    ) -> ProjectRecord:
        if status not in STATUSES:
            raise ValueError(f"unknown project status: {status}")
        if session is not None and not 1 <= session <= 10:
            raise ValueError(f"session out of range: {session}")
        project_id = project_id or f"project-{secrets.token_hex(6)}"
        now = _now()
        safe_title = self._redact_known(title) or "Team project"
        safe_description = self._redact_known(description)
        safe_transcript = tuple(
            TranscriptSegment(
                start=segment.start,
                end=segment.end,
                text=self._redact_known(segment.text),
            )
            for segment in transcript
        )
        safe_keyframes = tuple(
            Keyframe(
                time=frame.time, caption=self._redact_known(frame.caption)
            )
            for frame in keyframes
        )
        safe_captions = self._redact_known(captions)
        with contextlib.closing(self._connect()) as connection, connection:
            connection.execute(
                """
                    INSERT INTO projects (
                      id, title, session, description, status, video_path,
                      transcript_json, keyframes_json, captions,
                      created_at, updated_at, approved_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                (
                    project_id,
                    safe_title,
                    session,
                    safe_description,
                    status,
                    video_path,
                    json.dumps(
                        [
                            {
                                "start": segment.start,
                                "end": segment.end,
                                "text": segment.text,
                            }
                            for segment in safe_transcript
                        ],
                        ensure_ascii=False,
                    ),
                    json.dumps(
                        [
                            {
                                "time": frame.time,
                                "caption": frame.caption,
                            }
                            for frame in safe_keyframes
                        ],
                        ensure_ascii=False,
                    ),
                    safe_captions,
                    now,
                    now,
                    now if status == "approved" else None,
                ),
            )
            row = connection.execute(
                "SELECT * FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
            assert row is not None
            record = _record(row)
            self._replace_chunks(connection, record)
        return record

    def _replace_chunks(
        self, connection: sqlite3.Connection, record: ProjectRecord
    ) -> None:
        connection.execute(
            "DELETE FROM project_chunks WHERE project_id = ?",
            (record.id,),
        )
        approved = 1 if record.status == "approved" else 0
        for index, (kind, text) in enumerate(_chunks(record)):
            connection.execute(
                """
                INSERT INTO project_chunks (
                  chunk_id, project_id, text, session, approved, kind
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    f"{record.id}#{kind}-{index:02d}",
                    record.id,
                    text,
                    record.session,
                    approved,
                    kind,
                ),
            )

    def get(self, project_id: str) -> ProjectRecord | None:
        with contextlib.closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT * FROM projects WHERE id = ? AND status != 'deleted'",
                (project_id,),
            ).fetchone()
        return _record(row) if row is not None else None

    def list_projects(
        self,
        *,
        approved_only: bool = True,
        session: int | None = None,
        status: str | None = None,
    ) -> list[ProjectRecord]:
        clauses = ["status != 'deleted'"]
        values: list[object] = []
        if status is not None:
            clauses.append("status = ?")
            values.append(status)
        elif approved_only:
            clauses.append("status = 'approved'")
        if session is not None:
            clauses.append("session = ?")
            values.append(session)
        with contextlib.closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT * FROM projects WHERE "
                + " AND ".join(clauses)
                + " ORDER BY created_at DESC",
                values,
            ).fetchall()
        return [_record(row) for row in rows]

    def unpublish(self, project_id: str) -> ProjectRecord | None:
        """Return an approved project to pending without deleting its media."""
        now = _now()
        with contextlib.closing(self._connect()) as connection, connection:
            connection.execute(
                """
                    UPDATE projects
                    SET status = 'pending', approved_at = NULL, updated_at = ?
                    WHERE id = ? AND status = 'approved'
                """,
                (now, project_id),
            )
        return self.get(project_id)

    def approve(self, project_id: str) -> ProjectRecord | None:
        now = _now()
        with contextlib.closing(self._connect()) as connection, connection:
            connection.execute(
                """
                    UPDATE projects
                    SET status = 'approved', approved_at = ?, updated_at = ?
                    WHERE id = ? AND status != 'deleted'
                    """,
                (now, now, project_id),
            )
            connection.execute(
                "UPDATE project_chunks SET approved = 1 "
                "WHERE project_id = ?",
                (project_id,),
            )
            row = connection.execute(
                "SELECT * FROM projects WHERE id = ? "
                "AND status != 'deleted'",
                (project_id,),
            ).fetchone()
            if row is None:
                return None
            record = _record(row)
            self._replace_chunks(connection, record)
        return record

    def reject(self, project_id: str) -> ProjectRecord | None:
        now = _now()
        with contextlib.closing(self._connect()) as connection, connection:
            connection.execute(
                """
                    UPDATE projects
                    SET status = 'rejected', approved_at = NULL,
                        updated_at = ?
                    WHERE id = ? AND status != 'deleted'
                    """,
                (now, project_id),
            )
            connection.execute(
                "UPDATE project_chunks SET approved = 0 "
                "WHERE project_id = ?",
                (project_id,),
            )
            row = connection.execute(
                "SELECT * FROM projects WHERE id = ? "
                "AND status != 'deleted'",
                (project_id,),
            ).fetchone()
        return _record(row) if row is not None else None

    def delete(self, project_id: str) -> bool:
        record = self.get(project_id)
        if record is None:
            return False
        with contextlib.closing(self._connect()) as connection, connection:
            connection.execute(
                "DELETE FROM project_chunks WHERE project_id = ?",
                (project_id,),
            )
            connection.execute(
                "DELETE FROM projects WHERE id = ?", (project_id,)
            )
        if record.video_path:
            path = (self.media_dir / record.video_path).resolve()
            if self.media_dir.resolve() in path.parents:
                path.unlink(missing_ok=True)
                with contextlib.suppress(OSError):
                    path.parent.rmdir()
        return True

    def chunks(self, project_id: str) -> list[dict[str, Any]]:
        with contextlib.closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT * FROM project_chunks WHERE project_id = ? "
                "ORDER BY chunk_id",
                (project_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def recent_projects(
        self, *, limit: int = 5, session: int | None = None
    ) -> list[ProjectRecord]:
        return self.list_projects(
            approved_only=True, session=session
        )[:limit]

    def recall(
        self,
        query: str,
        *,
        session: int | None = None,
        limit: int = 3,
    ) -> list[tuple[ProjectRecord, float]]:
        wanted = _tokens(query)
        clauses = ["approved = 1"]
        values: list[object] = []
        if session is not None:
            clauses.append("session = ?")
            values.append(session)
        with contextlib.closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT project_id, text, kind FROM project_chunks WHERE "
                + " AND ".join(clauses),
                values,
            ).fetchall()
        scores: dict[str, float] = {}
        for row in rows:
            overlap = len(wanted & _tokens(str(row["text"])))
            if not overlap:
                continue
            score = float(overlap)
            if row["kind"] == "summary":
                score += 1.0
            project_id = str(row["project_id"])
            scores[project_id] = max(scores.get(project_id, 0.0), score)
        if scores:
            ordered = sorted(
                scores.items(), key=lambda item: (-item[1], item[0])
            )[:limit]
            matches: list[tuple[ProjectRecord, float]] = []
            for project_id, score in ordered:
                record = self.get(project_id)
                if record is not None:
                    matches.append((record, score))
            if matches:
                return matches
        if _RECALL_PATTERN.search(query):
            return [
                (record, 0.0)
                for record in self.recent_projects(
                    limit=limit, session=session
                )
            ]
        return []


def create_from_manifest(
    manifest_path: Path,
    store: ProjectStore,
    *,
    approve: bool = False,
) -> ProjectRecord:
    """Create a local project from a JSON manifest and optional local video."""
    path = Path(manifest_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, Mapping):
        raise ValueError("project manifest must be a JSON object")
    project_id = f"project-{secrets.token_hex(6)}"
    video_path: str | None = None
    video_value = data.get("video")
    if video_value:
        source = (path.parent / str(video_value)).resolve()
        if not source.is_file():
            raise FileNotFoundError(f"project video not found: {source}")
        destination = (
            store.media_dir
            / "projects"
            / project_id
            / f"source{source.suffix.lower()}"
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        video_path = destination.relative_to(store.media_dir).as_posix()
    transcript = tuple(
        TranscriptSegment(
            start=float(row.get("start") or 0),
            end=float(row.get("end") or 0),
            text=str(row.get("text") or ""),
        )
        for row in data.get("transcript") or []
        if isinstance(row, Mapping)
    )
    keyframes = tuple(
        Keyframe(
            time=float(row.get("time") or 0),
            caption=str(row.get("caption") or ""),
        )
        for row in data.get("keyframes") or []
        if isinstance(row, Mapping)
    )
    session_value = data.get("session")
    session = int(session_value) if session_value is not None else None
    return store.create(
        title=str(data.get("title") or "Team project"),
        session=session,
        description=str(data.get("description") or ""),
        transcript=transcript,
        keyframes=keyframes,
        captions=str(data.get("captions") or ""),
        video_path=video_path,
        status="approved" if approve else "pending",
        project_id=project_id,
    )


def import_manifest(
    manifest_path: Path,
    *,
    approve: bool = False,
    store: ProjectStore | None = None,
) -> ProjectRecord:
    return create_from_manifest(
        manifest_path,
        store or ProjectStore(),
        approve=approve,
    )
