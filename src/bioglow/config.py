"""Environment-driven settings.

Uses only the standard library so the foundation can run before the
application dependencies are installed.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _read_dotenv(path: Path) -> None:
    """Load KEY=VALUE pairs without overriding the real environment."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :]
        key, separator, value = line.partition("=")
        if not separator:
            continue
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _resolve_path(value: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = REPO_ROOT / path
    return path.resolve()


def _env_str(key: str, default: str) -> str:
    return os.environ.get(key, default)


def _env_int(key: str, default: int) -> int:
    raw = os.environ.get(key)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _env_float(key: str, default: float) -> float:
    raw = os.environ.get(key)
    if raw is None or raw.strip() == "":
        return default
    return float(raw)


def _env_bool(key: str, default: bool) -> bool:
    raw = os.environ.get(key)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    root: Path
    source_dir: Path
    data_dir: Path
    chroma_dir: Path
    media_dir: Path
    db_path: Path
    team_name: str
    team_code: str
    coach_pin: str
    llm_provider: str
    openai_api_key: str | None
    gemini_api_key: str | None
    groq_api_key: str | None
    openrouter_api_key: str | None
    monthly_cap_usd: float
    chat_retention_days: int
    offline: bool = False
    assistance_trace: bool = False
    assistance_trace_content: str = "none"

    @classmethod
    def from_env(cls) -> Settings:
        _read_dotenv(REPO_ROOT / ".env")
        data_dir = _resolve_path(_env_str("BIOGLOW_DATA_DIR", "data"))
        return cls(
            root=REPO_ROOT,
            source_dir=_resolve_path(
                _env_str(
                    "BIOGLOW_SOURCE_DIR",
                    "docs/source/First-Inspires/First-Inspires",
                )
            ),
            data_dir=data_dir,
            chroma_dir=_resolve_path(_env_str("BIOGLOW_CHROMA_DIR", "data/chroma")),
            media_dir=_resolve_path(_env_str("BIOGLOW_MEDIA_DIR", "data/media")),
            db_path=_resolve_path(_env_str("BIOGLOW_DB_PATH", "data/bioglow.sqlite3")),
            team_name=_env_str("BIOGLOW_TEAM_NAME", "Boboa LEGO Club"),
            team_code=_env_str("BIOGLOW_TEAM_CODE", "change-me"),
            coach_pin=_env_str("BIOGLOW_COACH_PIN", "change-me"),
            llm_provider=_env_str("BIOGLOW_LLM_PROVIDER", "openai"),
            openai_api_key=os.environ.get("OPENAI_API_KEY") or None,
            gemini_api_key=os.environ.get("GEMINI_API_KEY") or None,
            groq_api_key=os.environ.get("GROQ_API_KEY") or None,
            openrouter_api_key=os.environ.get("OPENROUTER_API_KEY") or None,
            monthly_cap_usd=_env_float("BIOGLOW_MONTHLY_CAP_USD", 15.0),
            chat_retention_days=_env_int("BIOGLOW_CHAT_RETENTION_DAYS", 30),
            offline=_env_bool("BIOGLOW_OFFLINE", False),
            assistance_trace=_env_bool("BIOGLOW_ASSISTANCE_TRACE", False),
            assistance_trace_content=_env_str(
                "BIOGLOW_ASSISTANCE_TRACE_CONTENT", "none"
            ),
        )

    def ensure_dirs(self) -> None:
        for path in (self.data_dir, self.chroma_dir, self.media_dir):
            path.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
