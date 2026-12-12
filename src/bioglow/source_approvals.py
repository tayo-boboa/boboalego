"""Coach approval of indexed sources without re-ingesting (T-030).

Approval flips the ``approved`` flag in both stores retrieval reads from: the
SQLite FTS mirror and the Chroma metadata. The embedded text is untouched, so
the change is immediate and reversible.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from bioglow.retrieval import COLLECTION_NAME, FTS_TABLE

MAX_BATCH = 100


class SourceApprovalError(RuntimeError):
    """The index could not be read or updated."""


def _db(db_path: Path) -> sqlite3.Connection | None:
    if not db_path.is_file():
        return None
    connection = sqlite3.connect(str(db_path), timeout=2.0)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=2000")
    return connection


def list_sources(
    db_path: Path,
    *,
    status: str = "pending",
    limit: int = 50,
) -> dict[str, Any]:
    if status not in {"pending", "approved", "all"}:
        raise SourceApprovalError("unknown source status")
    connection = _db(Path(db_path))
    if connection is None:
        return {"sources": [], "counts": {"pending": 0, "approved": 0}}
    try:
        clause = ""
        if status == "pending":
            clause = "WHERE approved = '0'"
        elif status == "approved":
            clause = "WHERE approved = '1'"
        rows = connection.execute(
            "SELECT chunk_id, doc_id, session, visibility, approved, "
            f"substr(text, 1, 200) AS snippet FROM {FTS_TABLE} {clause} "
            "ORDER BY doc_id, chunk_id LIMIT ?",
            (max(1, min(limit, 200)),),
        ).fetchall()
        pending = connection.execute(
            f"SELECT COUNT(*) FROM {FTS_TABLE} WHERE approved = '0'"
        ).fetchone()[0]
        approved = connection.execute(
            f"SELECT COUNT(*) FROM {FTS_TABLE} WHERE approved = '1'"
        ).fetchone()[0]
    except sqlite3.Error as error:
        raise SourceApprovalError(str(error)) from error
    finally:
        connection.close()
    return {
        "sources": [
            {
                "chunk_id": str(row["chunk_id"]),
                "doc_id": row["doc_id"],
                "session": row["session"],
                "visibility": row["visibility"],
                "approved": str(row["approved"]) == "1",
                "snippet": row["snippet"],
            }
            for row in rows
        ],
        "counts": {
            "pending": int(pending or 0),
            "approved": int(approved or 0),
        },
    }


def _collection(chroma_dir: Path) -> Any:
    import chromadb
    from chromadb.config import Settings as ChromaSettings

    client = chromadb.PersistentClient(
        path=str(chroma_dir),
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    return client.get_or_create_collection(
        name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
    )


def set_approved(
    db_path: Path,
    chroma_dir: Path,
    chunk_ids: list[str],
    *,
    approved: bool,
) -> int:
    ids = [str(item) for item in chunk_ids][:MAX_BATCH]
    if not ids:
        return 0
    placeholders = ", ".join("?" for _ in ids)
    connection = _db(Path(db_path))
    if connection is None:
        return 0
    try:
        with connection:
            cursor = connection.execute(
                f"UPDATE {FTS_TABLE} SET approved = ? "
                f"WHERE chunk_id IN ({placeholders})",
                ("1" if approved else "0", *ids),
            )
        updated = int(cursor.rowcount or 0)
    except sqlite3.Error as error:
        raise SourceApprovalError(str(error)) from error
    finally:
        connection.close()
    if not updated:
        return 0

    try:
        collection = _collection(Path(chroma_dir))
        existing = collection.get(ids=ids, include=["metadatas"])
        found = existing.get("ids") or []
        metadatas = existing.get("metadatas") or []
        patched: list[dict[str, Any]] = []
        for metadata in metadatas:
            data = dict(metadata or {})
            data["approved"] = approved
            patched.append(data)
        if found:
            collection.update(ids=found, metadatas=patched)
    except Exception as error:  # noqa: BLE001 - Chroma errors are opaque
        raise SourceApprovalError(
            f"FTS updated but Chroma did not: {error}"
        ) from error
    return updated
