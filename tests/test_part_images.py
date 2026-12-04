from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.assets.part_images import (  # noqa: E402
    build_part_image_assets,
    extract_part_assets,
    generate_variant,
)


class ExtractPartAssetsTests(unittest.TestCase):
    def test_extracts_native_rasters_with_inventory_identity_and_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_pdf = root / "inventory.pdf"
            inventory_csv = root / "inventory.csv"
            output_dir = root / "assets"

            page = pymupdf.open()
            pdf_page = page.new_page(width=200, height=100)
            colors = [(230, 20, 30), (15, 180, 40)]
            rects = [
                pymupdf.Rect(10, 10, 13.6, 17.2),
                pymupdf.Rect(100, 10, 103.6, 17.2),
            ]
            for color, rect in zip(colors, rects, strict=True):
                image_path = root / f"{color[0]}.png"
                Image.new("RGB", (20, 40), color).save(image_path)
                pdf_page.insert_image(rect, filename=str(image_path))
            page.save(source_pdf)
            page.close()

            with inventory_csv.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(
                    stream,
                    fieldnames=[
                        "element_id",
                        "quantity",
                        "instruction_page",
                        "original_width_px",
                        "original_height_px",
                        "original_image",
                        "enlarged_image",
                    ],
                )
                writer.writeheader()
                for element_id, color in zip(("10001", "10002"), colors, strict=True):
                    writer.writerow(
                        {
                            "element_id": element_id,
                            "quantity": 1,
                            "instruction_page": 1,
                            "original_width_px": 10,
                            "original_height_px": 20,
                            "original_image": f"original/{element_id}.png",
                            "enlarged_image": f"1024px/{element_id}.png",
                        }
                    )

            manifest = extract_part_assets(inventory_csv, source_pdf, output_dir)

            self.assertEqual([asset["element_id"] for asset in manifest], ["10001", "10002"])
            self.assertEqual([asset["quantity"] for asset in manifest], [1, 1])
            self.assertEqual([asset["native_px"] for asset in manifest], [[20, 40], [20, 40]])
            self.assertEqual([asset["source_ppi"] for asset in manifest], [400, 400])
            self.assertEqual([asset["bbox_pt"] for asset in manifest], [
                [10.0, 10.0, 13.6, 17.2],
                [100.0, 10.0, 103.6, 17.2],
            ])
            self.assertTrue(all(asset["sha256"] for asset in manifest))
            self.assertTrue(all(asset["image_path"].endswith(".png") for asset in manifest))

            extracted = [
                Image.open(output_dir / asset["image_path"]).convert("RGB")
                for asset in manifest
            ]
            self.assertEqual(extracted[0].getpixel((10, 20)), colors[0])
            self.assertEqual(extracted[1].getpixel((10, 20)), colors[1])


class GenerateVariantTests(unittest.TestCase):
    def test_large_variant_resamples_native_pixels_without_claiming_more_source_ppi(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_path = root / "native.png"
            output_path = root / "large.png"
            Image.new("RGB", (46, 71), (30, 80, 140)).save(source_path)

            variant = generate_variant(source_path, "large_512", output_path)

            self.assertEqual(variant["variant"], "large_512")
            self.assertEqual(variant["target_px"], 512)
            self.assertEqual(variant["output_px"], 512)
            self.assertAlmostEqual(variant["scale"], 512 / 71, places=3)
            self.assertEqual(variant["method"], "lanczos+unsharp")
            self.assertFalse(variant["is_enriched"])
            self.assertEqual(variant["claim_type"], "derived")
            self.assertEqual(variant["quality"], "enlarged_beyond_4x")
            self.assertIn("low_source_resolution", variant["flags"])
            self.assertFalse(variant["display_label_required"])
            self.assertNotIn("source_ppi", variant)
            self.assertTrue(variant["sha256"])
            self.assertEqual(variant["bytes"], output_path.stat().st_size)
            self.assertEqual(Image.open(output_path).size, (512, 512))


class BuildPartImageAssetsTests(unittest.TestCase):
    def test_builds_native_and_display_variants_with_stable_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_pdf = root / "inventory.pdf"
            inventory_csv = root / "inventory.csv"
            output_dir = root / "assets"

            document = pymupdf.open()
            page = document.new_page(width=100, height=100)
            source_image = root / "source.png"
            Image.new("RGB", (20, 40), (200, 150, 50)).save(source_image)
            page.insert_image(pymupdf.Rect(10, 10, 13.6, 17.2), filename=str(source_image))
            document.save(source_pdf)
            document.close()

            with inventory_csv.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(
                    stream,
                    fieldnames=[
                        "element_id",
                        "quantity",
                        "instruction_page",
                        "original_width_px",
                        "original_height_px",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "element_id": "20001",
                        "quantity": 3,
                        "instruction_page": 1,
                        "original_width_px": 10,
                        "original_height_px": 20,
                    }
                )

            first = build_part_image_assets(inventory_csv, source_pdf, output_dir)
            first_hashes = [
                (part["element_id"], part["sha256"],
                 [(v["variant"], v["sha256"]) for v in part["variants"]])
                for part in first["parts"]
            ]
            second = build_part_image_assets(inventory_csv, source_pdf, output_dir)
            second_hashes = [
                (part["element_id"], part["sha256"],
                 [(v["variant"], v["sha256"]) for v in part["variants"]])
                for part in second["parts"]
            ]

            self.assertEqual(first["schema_version"], "1.0")
            self.assertEqual(first["counts"], {"parts": 1, "pieces": 3, "variants": 4})
            self.assertEqual(first_hashes, second_hashes)
            self.assertEqual(
                [variant["variant"] for variant in first["parts"][0]["variants"]],
                ["thumb", "card", "detail", "large_512"],
            )
            self.assertTrue((output_dir / "_manifest.json").is_file())
            self.assertEqual(
                Image.open(output_dir / "20001" / "large_512.png").size,
                (512, 512),
            )


if __name__ == "__main__":
    unittest.main()
