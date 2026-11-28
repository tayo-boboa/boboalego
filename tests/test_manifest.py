from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.manifest import build_manifest, classify  # noqa: E402


class ManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, relative: str, content: bytes) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def test_duplicate_detection(self) -> None:
        self.write("a.txt", b"same")
        self.write("nested/b.txt", b"same")
        self.write("c.pdf", b"different")

        manifest = build_manifest(self.root)
        by_path = {entry["path"]: entry for entry in manifest["files"]}

        self.assertEqual(by_path["a.txt"]["duplicate_of"], None)
        self.assertEqual(by_path["nested/b.txt"]["duplicate_of"], "a.txt")
        self.assertEqual(manifest["duplicate_groups"], {"a.txt": ["nested/b.txt"]})
        self.assertEqual(manifest["stats"]["duplicate_file_count"], 1)

    def test_excluded_directories(self) -> None:
        self.write(".git/config", b"x")
        self.write("node_modules/pkg/index.js", b"x")
        self.write("__pycache__/mod.pyc", b"x")
        self.write("keep.txt", b"x")

        manifest = build_manifest(self.root)
        paths = {entry["path"] for entry in manifest["files"]}

        self.assertEqual(paths, {"keep.txt"})

    def test_classification(self) -> None:
        self.assertEqual(classify(Path("guide.pdf")), "pdf")
        self.assertEqual(classify(Path("biglow-buidling-instrction-visual-1.pdf")), "pdf_scanned")
        self.assertEqual(classify(Path("slides.pptx")), "pptx")
        self.assertEqual(classify(Path("video.mp4")), "video")
        self.assertEqual(classify(Path("unknown.bin")), "other")

    def test_deterministic_file_entries(self) -> None:
        self.write("a.txt", b"same")
        self.write("b.txt", b"same")
        self.write("c.pdf", b"different")

        first = build_manifest(self.root)
        second = build_manifest(self.root)

        self.assertEqual(first["files"], second["files"])
        self.assertEqual(first["duplicate_groups"], second["duplicate_groups"])

    def test_missing_root(self) -> None:
        with self.assertRaises(NotADirectoryError):
            build_manifest(self.root / "missing")

    def test_stats_totals(self) -> None:
        self.write("a.txt", b"12345")
        self.write("b.pdf", b"123")

        manifest = build_manifest(self.root)
        stats = manifest["stats"]

        self.assertEqual(stats["file_count"], 2)
        self.assertEqual(stats["total_bytes"], 8)
        self.assertEqual(stats["by_kind"]["text"], {"count": 1, "bytes": 5})
        self.assertEqual(stats["by_kind"]["pdf"], {"count": 1, "bytes": 3})


if __name__ == "__main__":
    unittest.main()
