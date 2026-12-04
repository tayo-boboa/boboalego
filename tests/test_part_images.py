from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import pymupdf
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.assets.part_images import (  # noqa: E402
    build_part_image_assets,
    extract_part_assets,
    generate_variant,
    remove_part_image_variants,
    run_cli,
    select_part_image,
)


class ExtractPartAssetsTests(unittest.TestCase):
    def test_real_inventory_extracts_all_277_source_images(self) -> None:
        session_material = (
            REPO_ROOT
            / "docs/source/First-Inspires/First-Inspires/Session Material"
        )
        inventory_csv = session_material / "LEGO-part-inventory.csv"
        source_pdf = session_material / "biglow-buidling-instrction-visual-2.pdf"
        if not inventory_csv.is_file() or not source_pdf.is_file():
            self.skipTest("part inventory source files are not present")

        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "parts"
            manifest = extract_part_assets(inventory_csv, source_pdf, output_dir)

            self.assertEqual(len(manifest), 277)
            self.assertEqual(len({asset["element_id"] for asset in manifest}), 277)
            self.assertEqual(sum(asset["quantity"] for asset in manifest), 761)
            self.assertEqual(
                dict(Counter(asset["instruction_page"] for asset in manifest)),
                {60: 86, 61: 62, 62: 79, 63: 50},
            )
            self.assertEqual({asset["source_ppi"] for asset in manifest}, {400.0})
            for asset in manifest:
                path = output_dir / asset["image_path"]
                self.assertTrue(path.is_file())
                with Image.open(path) as image:
                    self.assertEqual(list(image.size), asset["native_px"])
                self.assertEqual(_file_sha256(path), asset["sha256"])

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
                for element_id, _color in zip(("10001", "10002"), colors, strict=True):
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
            self.assertEqual(
                [asset["asset_id"] for asset in manifest],
                ["part-image:10001", "part-image:10002"],
            )
            self.assertEqual(
                [asset["project_id"] for asset in manifest],
                ["bioglow-core", "bioglow-core"],
            )
            self.assertTrue(all(asset["source_hash"] for asset in manifest))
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

    def test_extracts_cmyk_as_rgb_and_preserves_embedded_alpha_mask(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_pdf = root / "inventory.pdf"
            inventory_csv = root / "inventory.csv"
            output_dir = root / "assets"

            cmyk_path = root / "cmyk.jpg"
            Image.new("CMYK", (20, 40), (0, 255, 255, 0)).save(cmyk_path, quality=100)
            alpha_path = root / "alpha.png"
            rgba = Image.new("RGBA", (20, 40), (0, 0, 0, 0))
            for x in range(5, 15):
                for y in range(10, 30):
                    rgba.putpixel((x, y), (30, 180, 90, 255))
            rgba.save(alpha_path)

            document = pymupdf.open()
            page = document.new_page(width=100, height=100)
            page.insert_image(pymupdf.Rect(10, 10, 13.6, 17.2), filename=str(cmyk_path))
            page.insert_image(pymupdf.Rect(50, 10, 53.6, 17.2), filename=str(alpha_path))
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
                for element_id in ("10011", "10012"):
                    writer.writerow(
                        {
                            "element_id": element_id,
                            "quantity": 1,
                            "instruction_page": 1,
                            "original_width_px": 10,
                            "original_height_px": 20,
                        }
                    )

            manifest = extract_part_assets(inventory_csv, source_pdf, output_dir)
            with Image.open(output_dir / manifest[0]["image_path"]) as cmyk_image:
                self.assertEqual(cmyk_image.mode, "RGB")
                red = cmyk_image.getpixel((10, 20))
                self.assertGreater(red[0], 230)
                self.assertLess(red[1], 35)
                self.assertLess(red[2], 45)
            with Image.open(output_dir / manifest[1]["image_path"]) as alpha_image:
                self.assertEqual(alpha_image.mode, "RGBA")
                self.assertEqual(alpha_image.getpixel((0, 0))[3], 0)
                self.assertEqual(alpha_image.getpixel((10, 20))[3], 255)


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
            with Image.open(output_path) as large_image:
                self.assertEqual(large_image.size, (512, 512))
                self.assertEqual(large_image.getpixel((0, 0)), (255, 255, 255))


class SelectPartImageTests(unittest.TestCase):
    def test_identification_uses_only_unenriched_variant_at_or_below_four_x(self) -> None:
        asset = {
            "image_path": "20001/native.png",
            "variants": [
                {
                    "variant": "large_512",
                    "path": "20001/large_512.png",
                    "scale": 7.2,
                    "is_enriched": False,
                },
                {
                    "variant": "detail",
                    "path": "20001/detail.png",
                    "scale": 4.0,
                    "is_enriched": False,
                },
                {
                    "variant": "xl_1024",
                    "path": "20001/xl_1024.png",
                    "scale": 22.0,
                    "is_enriched": True,
                },
            ],
        }

        for purpose in ("identification", "colour", "qa"):
            with self.subTest(purpose=purpose):
                selected = select_part_image(asset, purpose=purpose)
                self.assertEqual(selected["variant"], "detail")
                self.assertLessEqual(selected["scale"], 4)
                self.assertFalse(selected["is_enriched"])
        self.assertEqual(select_part_image(asset, purpose="display")["variant"], "large_512")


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
            first_manifest_bytes = (output_dir / "_manifest.json").read_bytes()
            first_hashes = [
                (part["element_id"], part["sha256"],
                 [(v["variant"], v["sha256"]) for v in part["variants"]])
                for part in first["parts"]
            ]
            second = build_part_image_assets(inventory_csv, source_pdf, output_dir)
            second_manifest_bytes = (output_dir / "_manifest.json").read_bytes()
            second_hashes = [
                (part["element_id"], part["sha256"],
                 [(v["variant"], v["sha256"]) for v in part["variants"]])
                for part in second["parts"]
            ]
            native_path = output_dir / "20001" / "native.png"
            native_hash = first["parts"][0]["sha256"]

            self.assertEqual(first["schema_version"], "1.0")
            self.assertEqual(first["counts"], {"parts": 1, "pieces": 3, "variants": 4})
            self.assertEqual(first_hashes, second_hashes)
            self.assertEqual(first_manifest_bytes, second_manifest_bytes)
            self.assertEqual(
                [variant["variant"] for variant in first["parts"][0]["variants"]],
                ["thumb", "card", "detail", "large_512"],
            )
            self.assertTrue((output_dir / "_manifest.json").is_file())
            self.assertEqual(
                Image.open(output_dir / "20001" / "large_512.png").size,
                (512, 512),
            )
            removed = remove_part_image_variants(output_dir, "20001")
            self.assertTrue(removed)
            self.assertTrue(native_path.is_file())
            self.assertEqual(_file_sha256(native_path), native_hash)
            self.assertFalse((output_dir / "20001" / "large_512.png").exists())

            rebuilt = build_part_image_assets(inventory_csv, source_pdf, output_dir)
            self.assertEqual(rebuilt["parts"][0]["sha256"], native_hash)
            self.assertTrue((output_dir / "20001" / "large_512.png").is_file())
            with_xl = build_part_image_assets(
                inventory_csv,
                source_pdf,
                output_dir,
                include_xl=True,
            )
            xl_variant = next(
                variant
                for variant in with_xl["parts"][0]["variants"]
                if variant["variant"] == "xl_1024"
            )
            self.assertEqual(with_xl["counts"]["variants"], 5)
            self.assertTrue(xl_variant["display_label_required"])
            self.assertTrue((output_dir / "20001" / "xl_1024.png").is_file())


class RemovePartImageVariantsTests(unittest.TestCase):
    def test_refuses_to_delete_a_different_parts_variant(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            native = output_dir / "20001" / "native.png"
            unrelated_variant = output_dir / "20002" / "card.png"
            native.parent.mkdir(parents=True)
            unrelated_variant.parent.mkdir(parents=True)
            native.write_bytes(b"native-source")
            unrelated_variant.write_bytes(b"other-part-variant")
            (output_dir / "_manifest.json").write_text(
                json.dumps(
                    {
                        "counts": {"parts": 1, "pieces": 1, "variants": 1},
                        "parts": [
                            {
                                "element_id": "20001",
                                "image_path": "20001/native.png",
                                "variants": [{"path": "20002/card.png"}],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            with self.assertRaises(ValueError):
                remove_part_image_variants(output_dir, "20001")

            self.assertEqual(native.read_bytes(), b"native-source")
            self.assertEqual(unrelated_variant.read_bytes(), b"other-part-variant")


class PartImageCliTests(unittest.TestCase):
    def test_cli_builds_default_variants_and_reports_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_pdf = root / "inventory.pdf"
            inventory_csv = root / "inventory.csv"
            output_dir = root / "assets"

            document = pymupdf.open()
            page = document.new_page(width=100, height=100)
            source_image = root / "source.png"
            Image.new("RGB", (20, 40), (40, 120, 200)).save(source_image)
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
                        "element_id": "30001",
                        "quantity": 1,
                        "instruction_page": 1,
                        "original_width_px": 10,
                        "original_height_px": 20,
                    }
                )

            result = run_cli(
                [
                    "--inventory-csv",
                    str(inventory_csv),
                    "--source-pdf",
                    str(source_pdf),
                    "--output-dir",
                    str(output_dir),
                ]
            )

            self.assertEqual(result, 0)
            manifest = json.loads((output_dir / "_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["counts"], {"parts": 1, "pieces": 1, "variants": 4})


def _file_sha256(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    unittest.main()
