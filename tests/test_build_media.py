from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow import build_media  # noqa: E402

REGISTRY = REPO_ROOT / "data" / "ontology" / "supplement-build-registry.json"


class MediaMapTests(unittest.TestCase):
    def test_every_registered_build_has_a_media_directory(self) -> None:
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        build_ids = {build["build_id"] for build in registry["builds"]}
        self.assertEqual(build_ids, set(build_media.BUILD_MEDIA_DIR))
        self.assertEqual(len(set(build_media.BUILD_MEDIA_DIR.values())), len(build_ids))


class PageResolutionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.mapping = {"demo": "supplement-builds/demo"}
        self.patches = [
            mock.patch.object(build_media, "MEDIA_ROOT", self.root),
            mock.patch.dict(build_media.BUILD_MEDIA_DIR, self.mapping, clear=True),
        ]
        for patch in self.patches:
            patch.start()
        (self.root / "supplement-builds" / "demo").mkdir(parents=True)

    def tearDown(self) -> None:
        for patch in reversed(self.patches):
            patch.stop()
        self.temp.cleanup()

    def test_page_image_path_accepts_unpadded_names(self) -> None:
        target = self.root / "supplement-builds" / "demo" / "page-7.png"
        target.write_bytes(b"png")
        self.assertEqual(build_media.page_image_path("demo", 7), target)

    def test_page_image_path_accepts_two_and_three_digit_names(self) -> None:
        two = self.root / "supplement-builds" / "demo" / "page-07.png"
        two.write_bytes(b"png")
        self.assertEqual(build_media.page_image_path("demo", 7), two)
        two.unlink()
        three = self.root / "supplement-builds" / "demo" / "page-007.png"
        three.write_bytes(b"png")
        self.assertEqual(build_media.page_image_path("demo", 7), three)

    def test_missing_page_returns_none(self) -> None:
        self.assertIsNone(build_media.page_image_path("demo", 7))

    def test_available_page_numbers_lists_files(self) -> None:
        directory = self.root / "supplement-builds" / "demo"
        for name in ("page-1.png", "page-02.png", "page-013.png", "cover.png"):
            (directory / name).write_bytes(b"png")
        self.assertEqual(build_media.available_page_numbers("demo"), {1, 2, 13})

    def test_available_page_numbers_without_directory_is_empty(self) -> None:
        self.assertEqual(build_media.available_page_numbers("unknown"), set())


class CropPathTests(unittest.TestCase):
    def test_crop_path_lives_under_the_step_directory(self) -> None:
        path = build_media.crop_path("demo", "s01-p002.png")
        self.assertEqual(
            path,
            build_media.MEDIA_ROOT
            / build_media.STEP_CROPS_DIR
            / "demo"
            / "s01-p002.png",
        )


if __name__ == "__main__":
    unittest.main()
