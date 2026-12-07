from __future__ import annotations

import contextlib
import math
import re
import sqlite3
import sys
import tempfile
import time
import unittest
import zlib
from collections.abc import Iterator, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    load_semantic_units,
)
from bioglow.complementary_chunks import (  # noqa: E402
    build_complementary_chunks,
)
from bioglow.complementary_review import (  # noqa: E402
    apply_review_evidence,
    load_review_evidence,
)
from bioglow.retrieval import (  # noqa: E402
    Index,
    IndexFilters,
    IndexHit,
    RegisterEligibility,
    retrieve,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
)
UNITS_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-semantic-units.json"
)
EVIDENCE_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-review-evidence.json"
)

DIMENSIONS = 16


class FakeEmbedder:
    model_name = "fake-embedder"

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * DIMENSIONS
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            vector[zlib.crc32(word.encode("utf-8")) % DIMENSIONS] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


@contextlib.contextmanager
def open_index() -> Iterator[Index]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        yield Index(
            db_path=root / "bioglow.sqlite3",
            chroma_dir=root / "chroma",
            embedder=FakeEmbedder(),
        )


def chunk_record(
    chunk_id: str,
    text: str,
    *,
    approved: bool = True,
    age_band: str = "all",
    visibility: str = "kid",
    doc_id: str = "guide",
    **metadata: Any,
) -> dict[str, Any]:
    record = {
        "chunk_id": chunk_id,
        "doc_id": doc_id,
        "source_path": "Session Material/bioglow-Team-Session-Guide.pdf",
        "source_url": None,
        "doc_type": "pdf",
        "title": text.split()[0],
        "session": 1,
        "page": 1,
        "slide": None,
        "step": None,
        "row": None,
        "sheet": None,
        "bbox": [50.0, 50.0, 550.0, 120.0],
        "crop_path": None,
        "text": text,
        "age_band": age_band,
        "visibility": visibility,
        "rights_status": "provided",
        "approved": approved,
        "retrieved_at": None,
        "sha256": "1d75a04a887f" + "0" * 52,
        "embedding_model": "fake-embedder",
        "chunker_version": "1",
    }
    record.update(metadata)
    return record


def hit(chunk_id: str, *, doc_id: str = "guide", **metadata: Any) -> IndexHit:
    return IndexHit(
        chunk_id=chunk_id,
        score=0.0,
        metadata={"chunk_id": chunk_id, "doc_id": doc_id, **metadata},
    )


class StubSearchIndex:
    def __init__(
        self,
        *,
        vector: list[IndexHit],
        lexical: list[IndexHit],
    ) -> None:
        self.vector = vector
        self.lexical = lexical
        self.filters: Any = None

    def vector_search(
        self,
        query: str,
        *,
        limit: int = 20,
        filters: Any = None,
    ) -> list[IndexHit]:
        self.filters = filters
        return list(self.vector)[:limit]

    def fts_search(
        self,
        query: str,
        *,
        limit: int = 20,
        filters: Any = None,
    ) -> list[IndexHit]:
        self.filters = filters
        return list(self.lexical)[:limit]

    def hybrid_search(self, query: str, **kwargs: Any) -> list[Any]:
        return Index.hybrid_search(self, query, **kwargs)


class HybridFusionTests(unittest.TestCase):
    def test_hybrid_search_fuses_ranks_with_rrf_k_60(self) -> None:
        index = StubSearchIndex(
            vector=[hit("guide#a"), hit("guide#b")],
            lexical=[hit("guide#b"), hit("guide#c")],
        )

        results = Index.hybrid_search(index, "canopy", k=60, final_limit=8)

        self.assertEqual(
            [result.chunk_id for result in results],
            ["guide#b", "guide#a", "guide#c"],
        )
        self.assertAlmostEqual(results[0].score, 1 / 62 + 1 / 61)
        self.assertAlmostEqual(results[1].score, 1 / 61)
        self.assertAlmostEqual(results[2].score, 1 / 62)
        self.assertEqual(results[0].vector_rank, 2)
        self.assertEqual(results[0].lexical_rank, 1)
        self.assertIsNone(results[1].lexical_rank)


class RegisterEligibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.units = load_semantic_units(UNITS_PATH, cls.register)
        cls.evidence = load_review_evidence(
            EVIDENCE_PATH, cls.register, cls.units
        )
        cls.applied_register, cls.applied_units = apply_review_evidence(
            cls.register, cls.units, cls.evidence
        )
        cls.policy = RegisterEligibility(cls.register, cls.units.units)
        cls.approved_policy = RegisterEligibility(
            cls.applied_register,
            cls.applied_units.units,
            retrieval_allowed_unit_ids=cls.evidence.unit_ids,
        )

    def metadata_for(self, unit: Any) -> dict[str, Any]:
        return {
            "source_id": unit.source_id,
            "snapshot_id": unit.snapshot_id,
            "unit_id": unit.unit_id,
            "authority_role": "supplemental",
            "source_kind": "supplemental",
        }

    def test_candidate_complementary_units_are_not_eligible(self) -> None:
        unit = next(item for item in self.units.units if item.snapshot_id)

        self.assertFalse(self.policy(self.metadata_for(unit)))

    def test_rights_pending_requires_explicit_retrieval_allowance(self) -> None:
        unit = next(item for item in self.applied_units.units if item.snapshot_id)
        metadata = self.metadata_for(unit)
        self.assertFalse(
            RegisterEligibility(
                self.applied_register, self.applied_units.units
            )(metadata)
        )
        self.assertTrue(self.approved_policy(metadata))

    def test_approved_supplemental_unit_is_retrievable_end_to_end(self) -> None:
        chunks = build_complementary_chunks(
            self.applied_register, self.applied_units, self.evidence
        )
        with open_index() as index:
            index.build(chunks)
            results = retrieve(
                index,
                "animal adaptations",
                eligibility=self.approved_policy,
                final_limit=8,
            )
        ids = [item.chunk_id for item in results]
        self.assertIn("XLR-002-U008#c01", ids)
        self.assertTrue(
            next(
                item
                for item in results
                if item.chunk_id == "XLR-002-U008#c01"
            ).supplemental
        )

    def test_candidate_supplemental_chunk_is_excluded_end_to_end(self) -> None:
        unit = next(item for item in self.units.units if item.snapshot_id)
        supplemental = chunk_record(
            "XLR-001#u01",
            "creature biodiversity supplemental",
            doc_id="xlr",
            source_id=unit.source_id,
            snapshot_id=unit.snapshot_id,
            unit_id=unit.unit_id,
            authority_role="supplemental",
            source_kind="supplemental",
            approval_state=unit.approval_state,
            review_state=unit.review_state,
            source_use=list(unit.source_use),
            delivery_lane=list(unit.delivery_lane),
        )
        canonical = chunk_record(
            "guide#a", "creature biodiversity guide", doc_id="guide"
        )
        policy = RegisterEligibility(self.register, self.units.units)
        with open_index() as index:
            index.build([supplemental, canonical])

            results = retrieve(
                index, "creature biodiversity", eligibility=policy
            )
            metadata = index.vector_search(
                "creature biodiversity", limit=20
            )[0].metadata

        self.assertEqual([item.chunk_id for item in results], ["guide#a"])
        self.assertEqual(metadata["source_id"], unit.source_id)
        self.assertEqual(metadata["snapshot_id"], unit.snapshot_id)
        self.assertEqual(
            metadata["approval_state"], unit.approval_state
        )

    def test_approved_family_snapshot_and_unit_are_eligible(self) -> None:
        family = self.register.source_families[0]
        snapshot = next(
            item
            for item in self.register.snapshots
            if item.source_id == family.source_id
        )
        unit = next(
            item
            for item in self.units.units
            if item.snapshot_id == snapshot.snapshot_id
        )
        approved_family = replace(
            family,
            approval_state="approved",
            review_state="reviewed",
            rights_state="approved",
            redistribution="allowed",
        )
        approved_snapshot = replace(
            snapshot,
            approval_state="approved",
            review_state="reviewed",
            rights_state="approved",
        )
        approved_unit = replace(
            unit, approval_state="approved", review_state="reviewed"
        )
        register = replace(
            self.register,
            source_families=(approved_family,),
            snapshots=(approved_snapshot,),
        )
        policy = RegisterEligibility(register, (approved_unit,))

        self.assertTrue(policy(self.metadata_for(approved_unit)))
        disallowed_lane = RegisterEligibility(
            register,
            (approved_unit,),
            allowed_delivery_lanes=frozenset({"family"}),
        )
        self.assertFalse(
            disallowed_lane(self.metadata_for(approved_unit))
        )


class RetrievePolicyTests(unittest.TestCase):
    def test_defaults_to_approved_kid_chunks(self) -> None:
        index = StubSearchIndex(vector=[hit("guide#a")], lexical=[])

        retrieve(index, "canopy")

        self.assertEqual(
            index.filters, IndexFilters(approved=True, visibility="kid")
        )

    def test_supplemental_chunks_require_policy_and_are_labelled(self) -> None:
        index = StubSearchIndex(
            vector=[
                hit(
                    "XLR-001#u01",
                    doc_id="xlr",
                    authority_role="supplemental",
                    source_id="XLR-001",
                    approval_state="approved",
                ),
                hit("guide#a", doc_id="guide"),
            ],
            lexical=[],
        )

        denied = retrieve(index, "biodiversity")
        allowed = retrieve(
            index,
            "biodiversity",
            eligibility=lambda metadata: metadata.get("approval_state")
            == "approved",
        )

        self.assertEqual([item.chunk_id for item in denied], ["guide#a"])
        self.assertEqual(
            [item.chunk_id for item in allowed],
            ["XLR-001#u01", "guide#a"],
        )
        self.assertTrue(allowed[0].supplemental)
        self.assertEqual(allowed[0].label, "supplemental")
        self.assertFalse(allowed[1].supplemental)
        self.assertIsNone(allowed[1].label)


class HybridDiversityTests(unittest.TestCase):
    def test_at_most_three_chunks_per_doc_unless_doc_is_named(self) -> None:
        index = StubSearchIndex(
            vector=[
                hit("guide#1", doc_id="guide"),
                hit("guide#2", doc_id="guide"),
                hit("guide#3", doc_id="guide"),
                hit("guide#4", doc_id="guide"),
                hit("coach#1", doc_id="coach"),
            ],
            lexical=[],
        )

        limited = Index.hybrid_search(
            index, "canopy", max_per_doc=3, final_limit=8
        )
        named = Index.hybrid_search(
            index,
            "canopy",
            max_per_doc=3,
            final_limit=8,
            named_doc_id="guide",
        )

        self.assertEqual(
            [item.chunk_id for item in limited],
            ["guide#1", "guide#2", "guide#3", "coach#1"],
        )
        self.assertEqual(
            [item.chunk_id for item in named],
            ["guide#1", "guide#2", "guide#3", "guide#4", "coach#1"],
        )


class FtsMigrationTests(unittest.TestCase):
    def test_legacy_fts_table_is_migrated_on_open(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            db_path = root / "bioglow.sqlite3"
            connection = sqlite3.connect(db_path)
            connection.execute(
                "CREATE VIRTUAL TABLE chunk_fts USING fts5("
                "chunk_id UNINDEXED, doc_id UNINDEXED, session UNINDEXED, "
                "visibility UNINDEXED, approved UNINDEXED, age_band UNINDEXED, "
                "text)"
            )
            connection.execute(
                "INSERT INTO chunk_fts VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("legacy#a", "legacy", "", "kid", "1", "all", "legacyword"),
            )
            connection.commit()
            connection.close()

            index = Index(
                db_path=db_path,
                chroma_dir=root / "chroma",
                embedder=FakeEmbedder(),
            )

            hits = index.fts_search("legacyword")

        self.assertEqual([item.chunk_id for item in hits], ["legacy#a"])

    def test_existing_fts_table_keeps_rows_when_new_columns_are_added(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            db_path = root / "bioglow.sqlite3"
            connection = sqlite3.connect(db_path)
            connection.execute(
                "CREATE VIRTUAL TABLE chunk_fts USING fts5("
                "chunk_id UNINDEXED, doc_id UNINDEXED, session UNINDEXED, "
                "visibility UNINDEXED, approved UNINDEXED, age_band UNINDEXED, "
                "text)"
            )
            connection.execute(
                "INSERT INTO chunk_fts VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("legacy#a", "legacy", "", "kid", "1", "all", "legacyword"),
            )
            connection.commit()
            connection.close()

            index = Index(
                db_path=db_path,
                chroma_dir=root / "chroma",
                embedder=FakeEmbedder(),
            )
            index.build([chunk_record("guide#a", "new word")])

            hits = index.fts_search("legacyword")

        self.assertEqual([item.chunk_id for item in hits], ["legacy#a"])


class LatencyTests(unittest.TestCase):
    def test_retrieval_p95_stays_under_300_ms(self) -> None:
        chunks = [
            chunk_record(
                f"guide#{number}",
                f"session topic{number} curriculum detail",
                session=number,
            )
            for number in range(1, 11)
        ]
        with open_index() as index:
            index.build(chunks)
            durations: list[float] = []
            for number in range(1, 21):
                started = time.perf_counter()
                retrieve(index, f"topic{number % 10 + 1}", final_limit=5)
                durations.append(time.perf_counter() - started)

        durations.sort()
        p95 = durations[int(len(durations) * 0.95) - 1]
        self.assertLess(p95, 0.300)


class GoldenFixtureTests(unittest.TestCase):
    def test_ten_golden_queries_hit_expected_source_in_top_five(self) -> None:
        chunks = [
            chunk_record(
                f"guide#{number}",
                f"session topic{number} unique{number} curriculum detail",
                session=number,
            )
            for number in range(1, 11)
        ]
        with open_index() as index:
            index.build(chunks)

            for number in range(1, 11):
                results = retrieve(
                    index, f"topic{number}", final_limit=5
                )
                ids = [item.chunk_id for item in results]
                self.assertIn(f"guide#{number}", ids)


class HybridFilterTests(unittest.TestCase):
    def test_approved_visibility_and_age_band_filters_apply_to_both_lists(self) -> None:
        chunks = [
            chunk_record("guide#a", "creature canopy approved all"),
            chunk_record(
                "guide#b", "creature unapproved", approved=False
            ),
            chunk_record(
                "guide#c", "creature builder", age_band="8-12"
            ),
            chunk_record(
                "guide#d", "creature sprout", age_band="5-7"
            ),
            chunk_record(
                "guide#e", "creature coach", visibility="coach"
            ),
        ]
        filters = IndexFilters(
            approved=True, visibility="kid", age_band="8-12"
        )
        with open_index() as index:
            index.build(chunks)

            vector = index.vector_search("creature", limit=20, filters=filters)
            lexical = index.fts_search("creature", limit=20, filters=filters)
            hybrid = index.hybrid_search(
                "creature", limit=20, filters=filters
            )

        expected = {"guide#a", "guide#c"}
        self.assertEqual({item.chunk_id for item in vector}, expected)
        self.assertEqual({item.chunk_id for item in lexical}, expected)
        self.assertEqual({item.chunk_id for item in hybrid}, expected)


if __name__ == "__main__":
    unittest.main()
