"""Source inventory: hashing, classification, and duplicate detection.

The source set is large and is not committed to git. This module produces a
committed manifest that records what was ingested and proves integrity.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1

EXCLUDED_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "__pycache__",
        ".venv",
        "venv",
        "env",
        "node_modules",
        "dist",
        "build",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
    }
)

KIND_BY_SUFFIX = {
    ".pdf": "pdf",
    ".pptx": "pptx",
    ".xlsx": "xlsx",
    ".xlsm": "xlsm",
    ".xls": "xls",
    ".mp4": "video",
    ".mov": "video",
    ".webm": "video",
    ".jpeg": "image",
    ".jpg": "image",
    ".png": "image",
    ".svg": "image",
    ".md": "markdown",
    ".txt": "text",
}


@dataclass(frozen=True)
class SourceFile:
    path: str
    size: int
    sha256: str
    kind: str
    duplicate_of: str | None = None


def sha256_file(path: Path, chunk_size: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def classify(path: Path) -> str:
    """Classify a file by type.

    The build-instruction PDFs are image-only scans. Their filenames contain
    "visual", which is the only reliable signal before OCR is run.
    """
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return "pdf_scanned" if "visual" in path.name.lower() else "pdf"
    return KIND_BY_SUFFIX.get(suffix, "other")


def iter_source_files(root: Path) -> Iterator[Path]:
    root = root.resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"source root does not exist: {root}")
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        yield path


def build_manifest(root: Path) -> dict[str, Any]:
    root = root.resolve()
    seen: dict[str, str] = {}
    duplicate_groups: dict[str, list[str]] = {}
    files: list[SourceFile] = []
    by_kind: dict[str, dict[str, int]] = {}

    for path in iter_source_files(root):
        relative = path.relative_to(root).as_posix()
        size = path.stat().st_size
        digest = sha256_file(path)
        kind = classify(path)

        canonical = seen.get(digest)
        duplicate_of: str | None = None
        if canonical is None:
            seen[digest] = relative
        else:
            duplicate_of = canonical
            duplicate_groups.setdefault(canonical, []).append(relative)

        files.append(
            SourceFile(
                path=relative,
                size=size,
                sha256=digest,
                kind=kind,
                duplicate_of=duplicate_of,
            )
        )

        bucket = by_kind.setdefault(kind, {"count": 0, "bytes": 0})
        bucket["count"] += 1
        bucket["bytes"] += size

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "root_label": root.name,
        "files": [asdict(file) for file in files],
        "duplicate_groups": duplicate_groups,
        "stats": {
            "file_count": len(files),
            "total_bytes": sum(file.size for file in files),
            "by_kind": dict(sorted(by_kind.items())),
            "duplicate_group_count": len(duplicate_groups),
            "duplicate_file_count": sum(len(paths) for paths in duplicate_groups.values()),
        },
    }


def write_manifest(manifest: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
