"""Team-code, avatar, and kid-session storage for the web entry flow."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal, cast

AccountKind = Literal["pending", "member", "visitor"]
Mode = Literal["sprout", "builder"]
AgeBand = Literal["5-7", "8-12"]

SESSION_LIFETIME = timedelta(hours=12)
IDLE_TIMEOUT = timedelta(minutes=15)
# Guests get a longer window so a demo table does not lose its session while
# the coach is helping someone else; members and pending sessions stay at 15.
VISITOR_IDLE_TIMEOUT = timedelta(hours=2)
IDLE_TOUCH = timedelta(seconds=60)
PBKDF2_ITERATIONS = 600_000
MAX_MEMBERS = 12

_SCHEMA = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS teams (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  code_hash TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS members (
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
CREATE INDEX IF NOT EXISTS idx_members_team ON members(team_id, active);

CREATE TABLE IF NOT EXISTS kid_sessions (
  id TEXT PRIMARY KEY,
  token_hash TEXT NOT NULL UNIQUE,
  team_id TEXT NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
  member_id TEXT REFERENCES members(id) ON DELETE SET NULL,
  account_kind TEXT NOT NULL CHECK (account_kind IN ('pending', 'member', 'visitor')),
  mode TEXT NOT NULL CHECK (mode IN ('sprout', 'builder')),
  age_band TEXT CHECK (age_band IN ('5-7', '8-12')),
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  last_seen_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_kid_sessions_expiry ON kid_sessions(expires_at);
"""

_DEFAULT_MEMBERS = (
    ("Ava", "leaf", "5-7", "sprout"),
    ("Ben", "sun", "5-7", "sprout"),
    ("Cora", "sky", "8-12", "builder"),
    ("Dev", "bolt", "8-12", "builder"),
)


def _ensure_session_columns(connection: sqlite3.Connection) -> None:
    columns = {
        str(row[1])
        for row in connection.execute("PRAGMA table_info(kid_sessions)")
    }
    if "last_seen_at" not in columns:
        connection.execute(
            "ALTER TABLE kid_sessions ADD COLUMN last_seen_at TEXT"
        )


def hash_secret(secret: str) -> str:
    """Hash a team code or PIN with the reviewed PBKDF2 parameters."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", secret.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest.hex()}"


def verify_secret(secret: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt, expected = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            secret.encode("utf-8"),
            bytes.fromhex(salt),
            int(iterations),
        )
        return hmac.compare_digest(digest.hex(), expected)
    except (ValueError, TypeError):
        return False


def derive_mode(age_band: AgeBand) -> Mode:
    return "sprout" if age_band == "5-7" else "builder"


@dataclass(frozen=True)
class Team:
    id: str
    name: str

    def to_public(self) -> dict[str, str]:
        return {"id": self.id, "name": self.name}


@dataclass(frozen=True)
class Member:
    id: str
    team_id: str
    nickname: str
    avatar: str
    age_band: AgeBand
    mode: Mode
    interests: tuple[str, ...] = ()
    active: bool = True

    def to_public(self) -> dict[str, object]:
        return {
            "id": self.id,
            "nickname": self.nickname,
            "avatar": self.avatar,
            "age_band": self.age_band,
            "mode": self.mode,
        }


@dataclass(frozen=True)
class Principal:
    session_id: str
    team: Team
    account_kind: AccountKind
    mode: Mode
    age_band: AgeBand | None
    member: Member | None = None

    def permissions(self) -> dict[str, bool]:
        if self.account_kind == "member":
            return {
                "session_boards": True,
                "games": True,
                "builds": True,
                "avatars": True,
                "projects": True,
                "profile": True,
            }
        if self.account_kind == "visitor":
            return {
                "session_boards": True,
                "games": True,
                "builds": True,
                "avatars": False,
                "projects": False,
                "profile": False,
            }
        return {
            "session_boards": False,
            "games": False,
            "builds": False,
            "avatars": False,
            "projects": False,
            "profile": False,
        }

    def to_public(self) -> dict[str, object]:
        return {
            "account": self.account_kind,
            "team": self.team.to_public(),
            "member": None if self.member is None else self.member.to_public(),
            "mode": self.mode,
            "age_band": self.age_band,
            "permissions": self.permissions(),
        }


class MemberLimitError(ValueError):
    """Raised when a team already has the maximum active avatars."""


class KidStore:
    """SQLite-backed entry store for one local team."""

    def __init__(self, db_path: Path, team_name: str, team_code: str) -> None:
        self.db_path = Path(db_path)
        self.team_name = team_name
        self.team_code = team_code
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            connection.executescript(_SCHEMA)
            _ensure_session_columns(connection)
            row = connection.execute(
                "SELECT id FROM teams WHERE name = ?", (self.team_name,)
            ).fetchone()
            if row is None:
                team_id = f"team-{secrets.token_hex(6)}"
                connection.execute(
                    """
                    INSERT INTO teams (id, name, code_hash, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        team_id,
                        self.team_name,
                        hash_secret(self.team_code),
                        now,
                        now,
                    ),
                )
            else:
                # The environment code only seeds a new team. Once a coach
                # rotates the code, the stored hash is authoritative and a
                # restart must not silently restore the old code.
                team_id = str(row["id"])
            count = connection.execute(
                "SELECT COUNT(*) FROM members WHERE team_id = ?", (team_id,)
            ).fetchone()[0]
            if count == 0:
                for nickname, avatar, age_band, mode in _DEFAULT_MEMBERS:
                    self._insert_member(
                        connection,
                        team_id,
                        nickname,
                        avatar,
                        age_band,  # type: ignore[arg-type]
                        mode,  # type: ignore[arg-type]
                        (),
                        now,
                    )

    @staticmethod
    def _insert_member(
        connection: sqlite3.Connection,
        team_id: str,
        nickname: str,
        avatar: str,
        age_band: AgeBand,
        mode: Mode,
        interests: tuple[str, ...],
        now: str,
    ) -> str:
        member_id = f"member-{secrets.token_hex(6)}"
        connection.execute(
            """
            INSERT INTO members
              (id, team_id, nickname, avatar, age_band, mode, interests_json,
               active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (
                member_id,
                team_id,
                nickname,
                avatar,
                age_band,
                mode,
                json.dumps(list(interests)),
                now,
                now,
            ),
        )
        return member_id

    @staticmethod
    def _member(row: sqlite3.Row) -> Member:
        return Member(
            id=str(row["id"]),
            team_id=str(row["team_id"]),
            nickname=str(row["nickname"]),
            avatar=str(row["avatar"]),
            age_band=str(row["age_band"]),  # type: ignore[arg-type]
            mode=str(row["mode"]),  # type: ignore[arg-type]
            interests=tuple(json.loads(str(row["interests_json"]))),
            active=bool(row["active"]),
        )

    def team_by_name(self, name: str) -> Team | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM teams WHERE name = ?", (name,)
            ).fetchone()
        return (
            None
            if row is None
            else Team(id=str(row["id"]), name=str(row["name"]))
        )

    def first_team(self) -> Team | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM teams ORDER BY created_at LIMIT 1"
            ).fetchone()
        return (
            None
            if row is None
            else Team(id=str(row["id"]), name=str(row["name"]))
        )

    def prune_expired_sessions(self) -> int:
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM kid_sessions WHERE expires_at <= ?", (now,)
            )
            return int(cursor.rowcount or 0)

    def team_for_code(self, code: str) -> Team | None:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM teams").fetchall()
            for row in rows:
                if verify_secret(code.strip(), str(row["code_hash"])):
                    return Team(id=str(row["id"]), name=str(row["name"]))
        return None

    def set_team_code(self, team_name: str, code: str) -> bool:
        """Rotate the team entry code and sign out every kid session."""
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id FROM teams WHERE name = ?", (team_name,)
            ).fetchone()
            if row is None:
                return False
            team_id = str(row["id"])
            connection.execute(
                "UPDATE teams SET code_hash = ?, updated_at = ? WHERE id = ?",
                (hash_secret(code), now, team_id),
            )
            connection.execute(
                "DELETE FROM kid_sessions WHERE team_id = ?", (team_id,)
            )
        return True

    def list_members(self, team_id: str) -> tuple[Member, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM members
                WHERE team_id = ? AND active = 1
                ORDER BY nickname COLLATE NOCASE, id
                """,
                (team_id,),
            ).fetchall()
        return tuple(self._member(row) for row in rows)

    def member(self, team_id: str, member_id: str) -> Member | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT * FROM members
                WHERE team_id = ? AND id = ? AND active = 1
                """,
                (team_id, member_id),
            ).fetchone()
        return None if row is None else self._member(row)

    def add_member(
        self,
        team_id: str,
        *,
        nickname: str,
        avatar: str,
        age_band: AgeBand,
        mode: Mode | None = None,
        interests: tuple[str, ...] = (),
    ) -> Member:
        if age_band not in ("5-7", "8-12"):
            raise ValueError("age_band must be 5-7 or 8-12")
        selected_mode = mode or derive_mode(age_band)
        if selected_mode not in ("sprout", "builder"):
            raise ValueError("mode must be sprout or builder")
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM members WHERE team_id = ? AND active = 1",
                (team_id,),
            ).fetchone()[0]
            if count >= MAX_MEMBERS:
                raise MemberLimitError("a team can have at most 12 active avatars")
            member_id = self._insert_member(
                connection,
                team_id,
                nickname,
                avatar,
                age_band,
                selected_mode,
                interests,
                now,
            )
        member = self.member(team_id, member_id)
        assert member is not None
        return member

    def _create_session(
        self, team_id: str, account_kind: AccountKind, mode: Mode
    ) -> str:
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = datetime.now(UTC)
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO kid_sessions
                  (id, token_hash, team_id, member_id, account_kind, mode,
                   age_band, created_at, expires_at, last_seen_at)
                VALUES (?, ?, ?, NULL, ?, ?, NULL, ?, ?, ?)
                """,
                (
                    f"session-{secrets.token_hex(8)}",
                    token_hash,
                    team_id,
                    account_kind,
                    mode,
                    now.isoformat(),
                    (now + SESSION_LIFETIME).isoformat(),
                    now.isoformat(),
                ),
            )
        return token

    def create_pending_session(self, team_id: str) -> str:
        return self._create_session(team_id, "pending", "builder")

    def create_visitor_session(self, team_id: str, mode: Mode = "builder") -> str:
        return self._create_session(team_id, "visitor", mode)

    def _session_row(self, token: str) -> sqlite3.Row | None:
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT s.*, t.name AS team_name
                FROM kid_sessions s
                JOIN teams t ON t.id = s.team_id
                WHERE s.token_hash = ?
                """,
                (token_hash,),
            ).fetchone()
        return cast(sqlite3.Row | None, row)

    def _principal(self, row: sqlite3.Row) -> Principal | None:
        now = datetime.now(UTC)
        if datetime.fromisoformat(str(row["expires_at"])) <= now:
            self._delete_session_id(str(row["id"]))
            return None
        last_seen = datetime.fromisoformat(
            str(row["last_seen_at"] or row["created_at"])
        )
        idle_limit = (
            VISITOR_IDLE_TIMEOUT
            if str(row["account_kind"]) == "visitor"
            else IDLE_TIMEOUT
        )
        if now - last_seen > idle_limit:
            # Idle expiry ends the session even if the absolute 12-hour
            # lifetime has not run out.
            self._delete_session_id(str(row["id"]))
            return None
        if now - last_seen > IDLE_TOUCH:
            with self._connect() as connection:
                connection.execute(
                    "UPDATE kid_sessions SET last_seen_at = ? WHERE id = ?",
                    (now.isoformat(), str(row["id"])),
                )
        team = Team(id=str(row["team_id"]), name=str(row["team_name"]))
        member = None
        if row["member_id"] is not None:
            member = self.member(team.id, str(row["member_id"]))
            if member is None:
                return None
        return Principal(
            session_id=str(row["id"]),
            team=team,
            account_kind=str(row["account_kind"]),  # type: ignore[arg-type]
            mode=str(row["mode"]),  # type: ignore[arg-type]
            age_band=(
                None
                if row["age_band"] is None
                else str(row["age_band"])  # type: ignore[arg-type]
            ),
            member=member,
        )

    def principal_for_token(self, token: str) -> Principal | None:
        row = self._session_row(token)
        return None if row is None else self._principal(row)

    def bind_member(self, token: str, member_id: str) -> Principal | None:
        row = self._session_row(token)
        if row is None:
            return None
        principal = self._principal(row)
        if principal is None or principal.account_kind not in ("pending", "member"):
            return None
        member = self.member(principal.team.id, member_id)
        if member is None:
            return None
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE kid_sessions
                SET member_id = ?, account_kind = 'member', mode = ?, age_band = ?
                WHERE id = ?
                """,
                (member.id, member.mode, member.age_band, principal.session_id),
            )
        return self.principal_for_token(token)

    def bind_visitor(self, token: str, mode: Mode = "builder") -> Principal | None:
        row = self._session_row(token)
        if row is None:
            return None
        principal = self._principal(row)
        if principal is None or principal.account_kind != "pending":
            return None
        age_band = "5-7" if mode == "sprout" else "8-12"
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE kid_sessions
                SET member_id = NULL, account_kind = 'visitor', mode = ?,
                    age_band = ?
                WHERE id = ?
                """,
                (mode, age_band, principal.session_id),
            )
        return self.principal_for_token(token)

    def _delete_session_id(self, session_id: str) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM kid_sessions WHERE id = ?", (session_id,))

    def delete_session(self, token: str) -> None:
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM kid_sessions WHERE token_hash = ?", (token_hash,)
            )
