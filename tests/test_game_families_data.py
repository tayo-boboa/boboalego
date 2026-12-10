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
            "capability": 0.35,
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
        self.assertGreater(weights.capability, 0)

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

    def test_a_family_can_route_on_capability_overlap(self) -> None:
        row = _family("pulley_demo")
        row["phrases"] = ["never matches"]
        row["capabilities"] = ["lift", "pulley"]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "game-families.json"
            _write(path, _document(row))
            with mock.patch.object(families, "FAMILIES_PATH", path):
                families.load_family_data.cache_clear()
                family = families.family_for_text(
                    "hoist a bucket with a pulley"
                )
        self.assertIsNotNone(family)
        assert family is not None
        self.assertEqual(family.family_id, "pulley_demo")

    def test_one_shared_capability_is_not_enough_to_route(self) -> None:
        row = _family("lift_demo")
        row["phrases"] = ["never matches"]
        row["capabilities"] = ["lift"]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "game-families.json"
            _write(path, _document(row))
            with mock.patch.object(families, "FAMILIES_PATH", path):
                families.load_family_data.cache_clear()
                family = families.family_for_text("lift a box")
        self.assertIsNone(family)

    def test_passenger_pickup_is_family_data(self) -> None:
        row = _family("ride_demo")
        row["phrases"] = ["never matches"]
        row["passenger_pickup"] = True
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "game-families.json"
            _write(path, _document(row))
            with mock.patch.object(families, "FAMILIES_PATH", path):
                families.load_family_data.cache_clear()
                family = families.family_for_text(
                    "pick up friends from their house"
                )
        self.assertIsNotNone(family)
        assert family is not None
        self.assertEqual(family.family_id, "ride_demo")

    def test_human_transport_terms_surface_vehicle_family_evidence(self) -> None:
        for text in (
            "transport patient to hospital with ambulance",
            "a sick human",
            "transport people",
        ):
            with self.subTest(text=text):
                matches = families.matching_families_for_text(text)
                self.assertIn(
                    "vehicle", {family.family_id for family in matches}
                )

    def test_passenger_pickup_must_be_boolean(self) -> None:
        row = _family("bad_pickup")
        row["passenger_pickup"] = "yes"
        self._assert_rejected(_document(row))

    def test_passenger_ride_is_family_data(self) -> None:
        row = _family("ride_demo")
        row["phrases"] = ["never matches"]
        row["passenger_ride"] = True
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "game-families.json"
            _write(path, _document(row))
            with mock.patch.object(families, "FAMILIES_PATH", path):
                families.load_family_data.cache_clear()
                family = families.family_for_text(
                    "give my friend a ride to school"
                )
        self.assertIsNotNone(family)
        assert family is not None
        self.assertEqual(family.family_id, "ride_demo")

    def test_passenger_ride_must_be_boolean(self) -> None:
        row = _family("bad_ride")
        row["passenger_ride"] = "yes"
        self._assert_rejected(_document(row))

    def test_rescue_family_declares_capability_evidence_and_scope(self) -> None:
        loaded, _ = families.load_family_data()
        rescue = next(
            family for family in loaded if family.family_id == "rescue_lift"
        )
        self.assertEqual(rescue.capabilities, frozenset({"hold", "lift"}))
        self.assertTrue(rescue.whole_build)

    def test_transport_alternatives_do_not_replace_default_build(self) -> None:
        loaded, _ = families.load_family_data()
        transport = next(
            family for family in loaded if family.family_id == "transport"
        )
        self.assertEqual(transport.builds, ("levers",))
        self.assertEqual(
            set(transport.candidate_builds), {"pulleys", "cable-car"}
        )

    def test_whole_build_must_be_boolean(self) -> None:
        row = _family("bad_scope")
        row["whole_build"] = "yes"
        self._assert_rejected(_document(row))

    def test_unknown_capability_is_rejected(self) -> None:
        row = _family()
        row["capabilities"] = ["teleport"]
        self._assert_rejected(_document(row))

    def test_unknown_build_is_rejected(self) -> None:
        row = _family()
        row["builds"] = ["not-a-build"]
        self._assert_rejected(_document(row))

    def test_unknown_candidate_build_is_rejected(self) -> None:
        row = _family()
        row["candidate_builds"] = ["not-a-build"]
        self._assert_rejected(_document(row))

    def test_unknown_seed_is_rejected(self) -> None:
        row = _family()
        row["seeds"] = ["seed-not-a-game"]
        self._assert_rejected(_document(row))

    def test_duplicate_family_is_rejected(self) -> None:
        self._assert_rejected(_document(_family("demo"), _family("demo")))


if __name__ == "__main__":
    unittest.main()
