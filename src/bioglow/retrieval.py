"""Vector and lexical indexes for BIOGLOW chunks.

Chroma holds the embeddings; SQLite FTS5 mirrors the same chunk IDs for BM25
search. Both are built from the same normalized chunk records and share the
``chunk_id`` key.
"""

from __future__ import annotations

import contextlib
import json
import re
import sqlite3
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from bioglow.content_ontology import DELIVERY_LANES, SOURCE_USES
from bioglow.ingest.embed import Embedder

COLLECTION_NAME = "bioglow_v1"
FTS_TABLE = "chunk_fts"
# Chroma rejects an upsert larger than 5461 records in one batch. Leave headroom
# so the whole corpus can be indexed in one build.
CHROMA_MAX_BATCH = 5000

# Spec 0002 §6 fields stored as Chroma metadata. ``text`` lives in the Chroma
# document and FTS text column, not in metadata. ``bbox`` is JSON text because
# Chroma only accepts scalar metadata values.
SUPPLEMENTAL_FIELDS = (
    "source_id",
    "snapshot_id",
    "unit_id",
    "source_kind",
    "authority_role",
    "approval_state",
    "review_state",
    "source_use",
    "delivery_lane",
)

PROJECTION_FIELDS = (
    "session_id",
    "sessionless_reason",
    "unit_type",
    "unit_ids",
    "visual_units",
    "activity_ids",
    "session_arc_role",
    "topic_alignment",
    "visual_role",
    "visual_message",
    "what_it_shows",
    "diagram_type",
    "part_ids",
    "part_labels",
    "parts_unknown_reason",
    "bounds",
    "source_page",
    "learning_goal_id",
    "activity_kind",
    "activity_role",
    "required_build_steps",
    "related_build_steps",
    "required_visual_ids",
    "supplement_kind",
    "corpus_family_id",
    "tier",
    "part_count_tokens",
)

METADATA_FIELDS = (
    "chunk_id",
    "doc_id",
    "source_path",
    "source_url",
    "doc_type",
    "title",
    "session",
    "page",
    "slide",
    "step",
    "row",
    "sheet",
    "bbox",
    "crop_path",
    "age_band",
    "source_age",
    "visibility",
    "rights_status",
    "approved",
    "retrieved_at",
    "sha256",
    "embedding_model",
    "chunker_version",
    "selection_rationale_ids",
    "selection_function_claim_ids",
    "selection_outcome_ids",
    "selection_session_ids",
    "selection_review_states",
    "selection_evidence_locators",
    *SUPPLEMENTAL_FIELDS,
    *PROJECTION_FIELDS,
)

FTS_SCALAR_FIELDS = (
    "chunk_id",
    "doc_id",
    "session",
    "visibility",
    "approved",
    "age_band",
    *SUPPLEMENTAL_FIELDS,
    *PROJECTION_FIELDS,
)

JSON_FTS_FIELDS = frozenset(
    {
        "source_use",
        "delivery_lane",
        "unit_ids",
        "visual_units",
        "activity_ids",
        "topic_alignment",
        "part_ids",
        "part_labels",
        "required_build_steps",
        "related_build_steps",
        "required_visual_ids",
        "bounds",
        "part_count_tokens",
    }
)


@dataclass(frozen=True)
class IndexFilters:
    session: int | None = None
    session_id: str | None = None
    visibility: str | None = None
    approved: bool | None = None
    age_band: str | None = None


@dataclass(frozen=True)
class IndexHit:
    chunk_id: str
    score: float
    metadata: dict[str, Any]
    text: str = ""


@dataclass(frozen=True)
class RetrievalHit:
    chunk_id: str
    score: float
    metadata: dict[str, Any]
    vector_rank: int | None = None
    lexical_rank: int | None = None
    supplemental: bool = False
    label: str | None = None
    text: str = ""


@dataclass(frozen=True)
class IndexStats:
    chunks: int
    vector_count: int
    fts_count: int
    duplicate_vectors: int
    embedding_model: str


class Index:
    """Build and query the Chroma + FTS5 pair."""

    def __init__(
        self,
        *,
        db_path: Path,
        chroma_dir: Path,
        embedder: Embedder,
        collection: str = COLLECTION_NAME,
    ) -> None:
        self.db_path = Path(db_path)
        self.chroma_dir = Path(chroma_dir)
        self.embedder = embedder
        self.collection_name = collection
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(self.chroma_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._ensure_fts()

    def build(
        self,
        chunks: Iterable[dict[str, Any]],
        *,
        embeddings: Sequence[Sequence[float]] | None = None,
    ) -> IndexStats:
        records = list(chunks)
        self._validate(records)
        self._ensure_fts()
        if not records:
            return IndexStats(
                chunks=0,
                vector_count=0,
                fts_count=0,
                duplicate_vectors=0,
                embedding_model=self.embedder.model_name,
            )
        collection = self._collection()
        texts = [str(record["text"]) for record in records]
        vectors = (
            [[float(value) for value in vector] for vector in embeddings]
            if embeddings is not None
            else self.embedder.embed_documents(texts)
        )
        if len(vectors) != len(records):
            raise ValueError("embedder returned a different number of vectors than chunks")

        ids = [str(record["chunk_id"]) for record in records]
        metadatas = [_chroma_metadata(record) for record in records]
        for start in range(0, len(records), CHROMA_MAX_BATCH):
            stop = start + CHROMA_MAX_BATCH
            collection.upsert(
                ids=ids[start:stop],
                documents=texts[start:stop],
                metadatas=metadatas[start:stop],
                embeddings=vectors[start:stop],
            )
        with self._db() as connection:
            connection.executemany(
                f"DELETE FROM {FTS_TABLE} WHERE chunk_id = ?",
                [(str(record["chunk_id"]),) for record in records],
            )
            columns = ", ".join((*FTS_SCALAR_FIELDS, "text"))
            placeholders = ", ".join("?" for _ in range(len(FTS_SCALAR_FIELDS) + 1))
            connection.executemany(
                f"INSERT INTO {FTS_TABLE} ({columns}) VALUES ({placeholders})",
                [_fts_row(record) for record in records],
            )
        return IndexStats(
            chunks=len(records),
            vector_count=collection.count(),
            fts_count=self._fts_count(),
            duplicate_vectors=_duplicate_vectors(vectors),
            embedding_model=self.embedder.model_name,
        )

    def rebuild(
        self,
        chunks: Iterable[dict[str, Any]],
        *,
        embeddings: Sequence[Sequence[float]] | None = None,
    ) -> IndexStats:
        """Discard both indexes and build them again from the given chunks."""
        if self.collection_name in {item.name for item in self._client.list_collections()}:
            self._client.delete_collection(self.collection_name)
        with self._db() as connection:
            connection.execute(f"DROP TABLE IF EXISTS {FTS_TABLE}")
        return self.build(chunks, embeddings=embeddings)

    def chunk_ids(self) -> list[str]:
        """Return the shared IDs, failing loudly if the two indexes drift."""
        with self._db() as connection:
            rows = connection.execute(f"SELECT chunk_id FROM {FTS_TABLE}")
            lexical = {str(row[0]) for row in rows}
        vector = set(self._collection().get(include=[])["ids"])
        if lexical != vector:
            raise RuntimeError(
                f"index drift: {len(lexical - vector)} chunk(s) only in FTS, "
                f"{len(vector - lexical)} only in Chroma"
            )
        return sorted(lexical)

    def collection_count(self) -> int:
        return int(self._collection().count())

    def metadata_by_id(self, ids: Sequence[str]) -> dict[str, dict[str, Any]]:
        if not ids:
            return {}
        result = self._collection().get(
            ids=[str(item) for item in ids],
            include=["metadatas"],
        )
        return {
            str(chunk_id): dict(metadata or {})
            for chunk_id, metadata in zip(
                result["ids"], result["metadatas"], strict=True
            )
        }

    def embeddings_by_id(self, ids: Sequence[str]) -> dict[str, list[float]]:
        """Read already-stored vectors so a metadata-only rebuild is cheap."""
        if not ids:
            return {}
        result = self._collection().get(
            ids=[str(item) for item in ids],
            include=["embeddings"],
        )
        embeddings = result.get("embeddings")
        if embeddings is None:
            return {}
        return {
            str(chunk_id): [float(value) for value in vector]
            for chunk_id, vector in zip(result["ids"], embeddings, strict=True)
        }

    def stats(self) -> IndexStats:
        """Return counts derived from the live Chroma + FTS pair."""
        ids = self.chunk_ids()
        embeddings = self.embeddings_by_id(ids)
        metadata = self.metadata_by_id(ids[:1])
        model = str(next(iter(metadata.values()), {}).get("embedding_model", ""))
        if not model:
            model = self.embedder.model_name
        return IndexStats(
            chunks=len(ids),
            vector_count=self.collection_count(),
            fts_count=self._fts_count(),
            duplicate_vectors=_duplicate_vectors(list(embeddings.values())),
            embedding_model=model,
        )

    def vector_search(
        self,
        query: str,
        *,
        limit: int = 20,
        filters: IndexFilters | None = None,
    ) -> list[IndexHit]:
        collection = self._collection()
        if collection.count() == 0:
            return []
        result = collection.query(
            query_embeddings=[self.embedder.embed_query(query)],
            n_results=limit,
            where=_chroma_where(filters or IndexFilters()),
            include=["metadatas", "distances", "documents"],
        )
        hits: list[IndexHit] = []
        documents = result.get("documents") or [[]]
        for chunk_id, distance, metadata, document in zip(
            result["ids"][0],
            result["distances"][0],
            result["metadatas"][0],
            documents[0],
            strict=True,
        ):
            hits.append(
                IndexHit(
                    chunk_id=str(chunk_id),
                    score=1.0 - float(distance),
                    metadata=_decode_chroma_metadata(metadata),
                    text=str(document or ""),
                )
            )
        return hits

    def fts_search(
        self,
        query: str,
        *,
        limit: int = 20,
        filters: IndexFilters | None = None,
    ) -> list[IndexHit]:
        match = _fts_match(query)
        if match is None:
            return []
        filters = filters or IndexFilters()
        clauses = [f"{FTS_TABLE} MATCH ?"]
        parameters: list[Any] = [match]
        if filters.session is not None:
            clauses.append("session = ?")
            parameters.append(str(filters.session))
        if filters.session_id is not None:
            clauses.append("session_id = ?")
            parameters.append(filters.session_id)
        if filters.visibility is not None:
            clauses.append("visibility = ?")
            parameters.append(filters.visibility)
        if filters.approved is not None:
            clauses.append("approved = ?")
            parameters.append("1" if filters.approved else "0")
        if filters.age_band is not None:
            clauses.append("age_band IN (?, ?)")
            parameters.extend((filters.age_band, "all"))
        parameters.append(limit)
        selected = ", ".join(FTS_SCALAR_FIELDS) + ", text"
        sql = (
            f"SELECT {selected}, bm25({FTS_TABLE}) AS rank FROM {FTS_TABLE} "
            f"WHERE {' AND '.join(clauses)} ORDER BY rank LIMIT ?"
        )
        with self._db() as connection:
            rows = connection.execute(sql, parameters).fetchall()
        text_index = len(FTS_SCALAR_FIELDS)
        rank_index = text_index + 1
        return [
            IndexHit(
                chunk_id=str(row[0]),
                score=-float(row[rank_index]),
                metadata=_fts_metadata(row),
                text=str(row[text_index]),
            )
            for row in rows
        ]

    def hybrid_search(
        self,
        query: str,
        *,
        limit: int = 20,
        filters: IndexFilters | None = None,
        k: int = 60,
        final_limit: int = 8,
        max_per_doc: int = 3,
        named_doc_id: str | None = None,
        eligible: Callable[[dict[str, Any]], bool] | None = None,
    ) -> list[RetrievalHit]:
        """Fuse vector and lexical ranks with reciprocal rank fusion."""
        vector_hits = self.vector_search(query, limit=limit, filters=filters)
        lexical_hits = self.fts_search(query, limit=limit, filters=filters)
        if eligible is not None:
            vector_hits = [
                candidate
                for candidate in vector_hits
                if eligible(candidate.metadata)
            ]
            lexical_hits = [
                candidate
                for candidate in lexical_hits
                if eligible(candidate.metadata)
            ]
        return _fuse_rrf(
            vector_hits,
            lexical_hits,
            k=k,
            final_limit=final_limit,
            max_per_doc=max_per_doc,
            named_doc_id=named_doc_id,
        )

    @contextlib.contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _collection(self) -> Any:
        return self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def _ensure_fts(self) -> None:
        column_defs = ", ".join(
            f"{field} UNINDEXED" for field in FTS_SCALAR_FIELDS
        )
        create_sql = (
            f"CREATE VIRTUAL TABLE {FTS_TABLE} USING fts5("
            f"{column_defs}, text)"
        )
        with self._db() as connection:
            existing = {
                str(row[1])
                for row in connection.execute(
                    f"PRAGMA table_info({FTS_TABLE})"
                )
            }
            if not existing:
                connection.execute(create_sql)
                return
            if set(FTS_SCALAR_FIELDS) | {"text"} <= existing:
                return
            legacy = f"{FTS_TABLE}_legacy"
            connection.execute(f"DROP TABLE IF EXISTS {legacy}")
            connection.execute(f"ALTER TABLE {FTS_TABLE} RENAME TO {legacy}")
            connection.execute(create_sql)
            common = [
                field
                for field in (*FTS_SCALAR_FIELDS, "text")
                if field in existing
            ]
            selected = ", ".join(common)
            connection.execute(
                f"INSERT INTO {FTS_TABLE} ({selected}) "
                f"SELECT {selected} FROM {legacy}"
            )
            connection.execute(f"DROP TABLE {legacy}")

    def _fts_count(self) -> int:
        with self._db() as connection:
            row = connection.execute(f"SELECT COUNT(*) FROM {FTS_TABLE}").fetchone()
        return int(row[0]) if row else 0

    @staticmethod
    def _validate(records: list[dict[str, Any]]) -> None:
        ids = [str(record["chunk_id"]) for record in records]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate chunk_id in index input")
        if any(not str(record.get("text", "")).strip() for record in records):
            raise ValueError("cannot index an empty chunk")


def retrieve(
    index: Index,
    query: str,
    *,
    filters: IndexFilters | None = None,
    eligibility: Callable[[dict[str, Any]], bool] | None = None,
    limit: int = 20,
    k: int = 60,
    final_limit: int = 8,
    max_per_doc: int = 3,
    named_doc_id: str | None = None,
) -> list[RetrievalHit]:
    """Retrieve kid-visible approved chunks with supplemental gating.

    Supplemental chunks are excluded unless an eligibility policy approves
    their metadata. Canonical chunks remain governed by the index filters.
    """
    active_filters = filters or IndexFilters(approved=True, visibility="kid")

    def eligible(metadata: dict[str, Any]) -> bool:
        if not _is_supplemental(metadata):
            return True
        return eligibility is not None and bool(eligibility(metadata))

    return index.hybrid_search(
        query,
        limit=limit,
        filters=active_filters,
        k=k,
        final_limit=final_limit,
        max_per_doc=max_per_doc,
        named_doc_id=named_doc_id,
        eligible=eligible,
    )


class RegisterEligibility:
    """Gate supplemental chunks against source and semantic-unit registers."""

    def __init__(
        self,
        register: Any,
        units: Iterable[Any] = (),
        *,
        allowed_source_uses: frozenset[str] = SOURCE_USES,
        allowed_delivery_lanes: frozenset[str] = DELIVERY_LANES,
        retrieval_allowed_unit_ids: frozenset[str] = frozenset(),
    ) -> None:
        self._families = {
            family.source_id: family for family in register.source_families
        }
        self._snapshots = {
            snapshot.snapshot_id: snapshot for snapshot in register.snapshots
        }
        self._units = {unit.unit_id: unit for unit in units}
        self._allowed_source_uses = allowed_source_uses
        self._allowed_delivery_lanes = allowed_delivery_lanes
        self._retrieval_allowed = retrieval_allowed_unit_ids

    def __call__(self, metadata: dict[str, Any]) -> bool:
        if not _is_supplemental(metadata):
            return True
        source_id = str(metadata.get("source_id", ""))
        snapshot_id = str(metadata.get("snapshot_id", ""))
        unit_id = str(metadata.get("unit_id", ""))
        family = self._families.get(source_id)
        snapshot = self._snapshots.get(snapshot_id)
        unit = self._units.get(unit_id)
        if family is None or snapshot is None or unit is None:
            return False
        if family.source_kind != "supplemental":
            return False
        if family.approval_state != "approved" or family.review_state != "reviewed":
            return False
        rights_pending_allowed = unit.unit_id in self._retrieval_allowed
        if family.rights_state != "approved" and not rights_pending_allowed:
            return False
        if family.redistribution == "not_allowed" and not rights_pending_allowed:
            return False
        if snapshot.rights_state != "approved" and not rights_pending_allowed:
            return False
        if snapshot.source_id != source_id:
            return False
        if (
            snapshot.approval_state != "approved"
            or snapshot.review_state != "reviewed"
        ):
            return False
        if unit.source_id != source_id or unit.snapshot_id != snapshot_id:
            return False
        if unit.approval_state != "approved" or unit.review_state != "reviewed":
            return False
        if not set(unit.source_use) & self._allowed_source_uses:
            return False
        return bool(set(unit.delivery_lane) & self._allowed_delivery_lanes)


def _is_supplemental(metadata: dict[str, Any]) -> bool:
    return (
        metadata.get("supplemental") is True
        or str(metadata.get("authority_role", "")) == "supplemental"
        or str(metadata.get("source_kind", "")) == "supplemental"
    )


def _fuse_rrf(
    vector_hits: Sequence[IndexHit],
    lexical_hits: Sequence[IndexHit],
    *,
    k: int,
    final_limit: int,
    max_per_doc: int = 3,
    named_doc_id: str | None = None,
) -> list[RetrievalHit]:
    fused: dict[str, dict[str, Any]] = {}
    for rank, candidate in enumerate(vector_hits, start=1):
        fused.setdefault(
            candidate.chunk_id,
            {
                "score": 0.0,
                "metadata": dict(candidate.metadata),
                "text": candidate.text,
                "vector_rank": None,
                "lexical_rank": None,
            },
        )
        fused[candidate.chunk_id]["score"] += 1.0 / (k + rank)
        fused[candidate.chunk_id]["vector_rank"] = rank
        if candidate.text:
            fused[candidate.chunk_id]["text"] = candidate.text
    for rank, candidate in enumerate(lexical_hits, start=1):
        fused.setdefault(
            candidate.chunk_id,
            {
                "score": 0.0,
                "metadata": dict(candidate.metadata),
                "text": candidate.text,
                "vector_rank": None,
                "lexical_rank": None,
            },
        )
        fused[candidate.chunk_id]["score"] += 1.0 / (k + rank)
        fused[candidate.chunk_id]["lexical_rank"] = rank
        if candidate.text:
            fused[candidate.chunk_id]["text"] = candidate.text
    ranked = sorted(
        fused.items(),
        key=lambda item: (-float(item[1]["score"]), item[0]),
    )
    results: list[RetrievalHit] = []
    per_doc: dict[str, int] = {}
    for chunk_id, data in ranked:
        metadata = dict(data["metadata"])
        doc_id = str(metadata.get("doc_id", ""))
        if (
            doc_id != named_doc_id
            and per_doc.get(doc_id, 0) >= max_per_doc
        ):
            continue
        per_doc[doc_id] = per_doc.get(doc_id, 0) + 1
        results.append(
            RetrievalHit(
                chunk_id=chunk_id,
                score=float(data["score"]),
                metadata=metadata,
                vector_rank=data["vector_rank"],
                lexical_rank=data["lexical_rank"],
                supplemental=_is_supplemental(metadata),
                label="supplemental"
                if _is_supplemental(metadata)
                else None,
                text=str(data.get("text") or ""),
            )
        )
        if len(results) >= final_limit:
            break
    return results


def _chroma_metadata(record: dict[str, Any]) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    for field in METADATA_FIELDS:
        value = record.get(field)
        if value is None:
            continue
        if isinstance(value, (list, dict)):
            metadata[field] = json.dumps(value, sort_keys=True)
        elif isinstance(value, (str, int, float, bool)):
            metadata[field] = value
        else:
            metadata[field] = str(value)
    metadata.setdefault("visibility", "coach")
    metadata.setdefault("age_band", "all")
    return metadata


def _decode_chroma_metadata(value: Any) -> dict[str, Any]:
    """Decode JSON metadata fields so Chroma and FTS hits agree."""
    metadata = dict(value or {})
    for field in JSON_FTS_FIELDS:
        stored = metadata.get(field)
        if isinstance(stored, str):
            with contextlib.suppress(json.JSONDecodeError):
                metadata[field] = json.loads(stored)
    return metadata


def _fts_row(record: dict[str, Any]) -> tuple[str, ...]:
    values: list[str] = []
    for field in FTS_SCALAR_FIELDS:
        if field == "approved":
            values.append("1" if record.get(field) else "0")
        elif field == "session":
            value = record.get(field)
            values.append("" if value is None else str(value))
        elif field == "visibility":
            values.append(str(record.get(field) or "coach"))
        elif field == "age_band":
            values.append(str(record.get(field) or "all"))
        else:
            values.append(_fts_value(record.get(field)))
    values.append(str(record["text"]))
    return tuple(values)


def _fts_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, dict)):
        return json.dumps(value, sort_keys=True)
    return str(value)


def _chroma_where(filters: IndexFilters) -> dict[str, Any] | None:
    clauses: list[dict[str, Any]] = []
    if filters.session is not None:
        clauses.append({"session": filters.session})
    if filters.session_id is not None:
        clauses.append({"session_id": filters.session_id})
    if filters.visibility is not None:
        clauses.append({"visibility": filters.visibility})
    if filters.approved is not None:
        clauses.append({"approved": filters.approved})
    if filters.age_band is not None:
        clauses.append({"age_band": {"$in": [filters.age_band, "all"]}})
    if not clauses:
        return None
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}


def _fts_metadata(row: tuple[Any, ...]) -> dict[str, Any]:
    """Restore the scalar types FTS5 stores as text."""
    metadata: dict[str, Any] = {}
    for index, field in enumerate(FTS_SCALAR_FIELDS):
        value = row[index]
        if field == "session":
            if value in (None, ""):
                metadata[field] = None
            else:
                text = str(value)
                metadata[field] = int(text) if text.isdigit() else text
        elif field == "approved":
            metadata[field] = str(value) == "1"
        elif field in JSON_FTS_FIELDS and value not in (None, ""):
            metadata[field] = json.loads(str(value))
        elif value not in (None, ""):
            metadata[field] = str(value)
    return metadata


def _fts_match(query: str) -> str | None:
    """Turn free text into safe FTS5 terms; punctuation never reaches syntax."""
    terms = re.findall(r"[A-Za-z0-9]+", query)
    if not terms:
        return None
    return " OR ".join(f'"{term}"' for term in terms)


def _duplicate_vectors(embeddings: list[list[float]]) -> int:
    seen: set[tuple[float, ...]] = set()
    duplicates = 0
    for embedding in embeddings:
        key = tuple(float(value) for value in embedding)
        if key in seen:
            duplicates += 1
        else:
            seen.add(key)
    return duplicates
