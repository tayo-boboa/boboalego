"""The family router is data-driven and validates its reviewed table."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bioglow.build_lab import families


def _write(path: Path, document: dict[str, object]) -> None:
    path.write_text(json.dumps(document), encoding="utf-8")


def _document(*family_rows: dict[str, object]) -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "weights": {
            "phrase": 1.0,
            "word": 0.6,
            "build_boost": 0.16,
            "seed_boost": 0.25,
        },
        "families": list(family_rows),
    }


def _family(family_id: str = "demo") -> dict[str, object]:
    return {
        "family_id": family_id,
        "title": family_id.title(),
        "phrases": ["demo game"],
        "words": [],
        "capabilities": [],
        "builds": [],
        "seeds": [],
    }


class FamilyDataTests(unittest.TestCase):
    def tearDown(self) -> None:
        families.load_family_data.cache_clear()

    def test_reviewed_table_loads_by_priority(self) -> None:
        loaded, weights = families.load_family_data()
        self.assertEqual(
            [family.family_id for family in loaded],
            ["rescue_lift", "transport", "vehicle"],
        )
        self.assertEqual(len({family.family_id for family in loaded}), len(loaded))
        self.assertGreater(weights.build_boost, 0)
        self.assertGreater(weights.seed_boost, 0)

    def test_a_new_family_routes_without_code_changes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "game-families.json"
            _write(path, _document(_family("demo")))
            with mock.patch.object(families, "FAMILIES_PATH", path):
                families.load_family_data.cache_clear()
                family = families.family_for_text("a demo game please")
        self.assertIsNotNone(family)
        assert family is not None
        self.assertEqual(family.family_id, "demo")

    def _assert_rejected(self, document: dict[str, object]) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "game-families.json"
            _write(path, document)
            with mock.patch.object(families, "FAMILIES_PATH", path):
                families.load_family_data.cache_clear()
                with self.assertRaises(ValueError):
                    families.load_family_data()

    def test_unknown_capability_is_rejected(self) -> None:
        row = _family()
        row["capabilities"] = ["teleport"]
        self._assert_rejected(_document(row))

    def test_unknown_build_is_rejected(self) -> None:
        row = _family()
        row["builds"] = ["not-a-build"]
        self._assert_rejected(_document(row))

    def test_unknown_seed_is_rejected(self) -> None:
        row = _family()
        row["seeds"] = ["seed-not-a-game"]
        self._assert_rejected(_document(row))

    def test_duplicate_family_is_rejected(self) -> None:
        self._assert_rejected(_document(_family("demo"), _family("demo")))


if __name__ == "__main__":
    unittest.main()
