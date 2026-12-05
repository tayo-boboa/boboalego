from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import (  # noqa: E402
    load_content_ontology,
    release_content_batch,
)

BATCHES = {
    "intro-sessions-1-3-v1.3.json": (
        "intro-sessions-1-3.json",
        12,
        59,
    ),
    "sessions-4-6-7-v1.3.json": (
        "sessions-4-6-7.json",
        10,
        48,
    ),
    "sessions-8-10-v1.3.json": (
        "sessions-8-10.json",
        10,
        40,
    ),
}


class CurriculumRegistryBatchBuildTests(unittest.TestCase):
    def run_builder(self, output_dir: Path) -> None:
        subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "build_supplemental_curriculum_batches.py"),
                "--output-dir",
                str(output_dir),
            ],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
            timeout=180,
        )

    def test_builds_all_additive_13_batches_with_one_reference(self) -> None:
        original_bytes = {
            filename: (
                REPO_ROOT / "data" / "ontology" / filename
            ).read_bytes()
            for filename in (
                "intro-sessions-1-3.json",
                "sessions-4-6-7.json",
                "sessions-8-10.json",
                "session-5.json",
            )
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            self.run_builder(output_dir)

            expected_names = {*BATCHES, "session-5-complementary.json"}
            self.assertEqual(
                {path.name for path in output_dir.glob("*.json")},
                expected_names,
            )
            for output_name, (baseline_name, source_count, unit_count) in BATCHES.items():
                with self.subTest(batch=output_name):
                    raw = json.loads(
                        (output_dir / output_name).read_text(encoding="utf-8")
                    )
                    baseline = json.loads(
                        (
                            REPO_ROOT
                            / "data"
                            / "ontology"
                            / baseline_name
                        ).read_text(encoding="utf-8")
                    )
                    self.assertEqual(raw["schema_version"], "1.3")
                    self.assertEqual(raw["sources"], baseline["sources"])
                    self.assertEqual(raw["outcomes"], baseline["outcomes"])
                    self.assertEqual(raw["units"], baseline["units"])
                    self.assertEqual(len(raw["sources"]), source_count)
                    self.assertEqual(len(raw["units"]), unit_count)
                    self.assertEqual(len(raw["supplemental_registry_refs"]), 1)
                    reference = raw["supplemental_registry_refs"][0]
                    self.assertEqual(
                        reference["registry_id"],
                        "complementary-learning-resources",
                    )
                    self.assertEqual(len(reference["source_family_ids"]), 6)
                    self.assertEqual(len(reference["snapshot_ids"]), 9)
                    self.assertNotIn("path", reference)
                    self.assertNotIn("url", reference)
                    self.assertTrue(
                        any(
                            entry["source_kind"] == "supplemental"
                            and entry["status"] == "needs_review"
                            and entry["unit_ids"] == []
                            for entry in raw["coverage"]
                        )
                    )
                    ontology = load_content_ontology(output_dir / output_name)
                    self.assertEqual(len(ontology.units), unit_count)
                    self.assertEqual(len(ontology.supplemental_registry_refs), 1)

                    base_ontology = load_content_ontology(
                        REPO_ROOT / "data" / "ontology" / baseline_name
                    )
                    for consumer in (
                        "course_authoring",
                        "child_game_suggestion",
                    ):
                        base_release = release_content_batch(
                            base_ontology, consumer=consumer
                        )
                        new_release = release_content_batch(
                            ontology, consumer=consumer
                        )
                        self.assertEqual(
                            [
                                (item.record_type, item.record_id, item.source_id)
                                for item in new_release.eligible
                            ],
                            [
                                (item.record_type, item.record_id, item.source_id)
                                for item in base_release.eligible
                            ],
                        )
                        self.assertEqual(
                            [
                                (item.record_type, item.record_id, item.reason_code)
                                for item in new_release.excluded
                            ],
                            [
                                (item.record_type, item.record_id, item.reason_code)
                                for item in base_release.excluded
                            ],
                        )

            session5 = load_content_ontology(
                output_dir / "session-5-complementary.json"
            )
            self.assertEqual(session5.schema_version, "1.3")
            self.assertEqual(len(session5.supplemental_registry_refs), 1)
            self.assertEqual(len(session5.units), 343)

            first_bytes = {
                path.name: path.read_bytes()
                for path in output_dir.glob("*.json")
            }
            self.run_builder(output_dir)
            second_bytes = {
                path.name: path.read_bytes()
                for path in output_dir.glob("*.json")
            }
            self.assertEqual(first_bytes, second_bytes)

        for filename, content in original_bytes.items():
            self.assertEqual(
                (REPO_ROOT / "data" / "ontology" / filename).read_bytes(),
                content,
                filename,
            )


if __name__ == "__main__":
    unittest.main()
