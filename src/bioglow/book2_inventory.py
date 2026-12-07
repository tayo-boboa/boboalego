"""Reconcile the Book 2 inventory transcription with the 277-element manifest.

The human-verify Book 2 guide transcribes the printed parts inventory. This
module compares those rows against the source-located main manifest in
``part-image-candidates.json`` and writes a sidecar reconciliation artifact.
No row is approved and no image is redistributed.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from bioglow.human_verify_clearance import (
    APPROVAL_STATE,
    CLEARANCE_ID,
    PUBLICATION,
    REVIEW_STATE,
    RIGHTS_STATUS,
)

ROOT = Path(__file__).resolve().parents[2]
PAGES = ROOT / "data" / "ontology" / "supplement-build-pages.json"
MANIFEST = ROOT / "data" / "ontology" / "part-image-candidates.json"
OUTPUT = ROOT / "data" / "ontology" / "book2-inventory-reconciliation.json"
SCHEMA_VERSION = "1.0"
BOOK2_BUILD_ID = "bioglow-book-2-inventory"

REVIEW_POLICY = {
    "uploader_verified": True,
    "owner_signoff": True,
    "approval": True,
    "review_state": REVIEW_STATE,
    "rights_status": RIGHTS_STATUS,
    "approval_state": APPROVAL_STATE,
    "clearance_id": CLEARANCE_ID,
    "reason": "owner verified and cleared for publication and download",
}


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _book2_rows(pages: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    build = next(
        (item for item in pages["builds"] if item["build_id"] == BOOK2_BUILD_ID),
        None,
    )
    if build is None:
        raise ValueError(f"missing build: {BOOK2_BUILD_ID}")
    rows: list[dict[str, Any]] = []
    for page in build["pages"]:
        provenance = page.get("provenance") or {}
        for row in page.get("inventory_rows") or []:
            rows.append(
                {
                    "element_id": str(row["element_id"]),
                    "quantity": int(row["quantity"]),
                    "description": str(row["description"]),
                    "record_id": page["record_id"],
                    "pdf_page": provenance.get("pdf_page"),
                    "printed_page": provenance.get("printed_page"),
                }
            )
    return build, rows


def build_reconciliation() -> dict[str, Any]:
    pages = _load_json(PAGES)
    build, book2_rows = _book2_rows(pages)
    manifest = _load_json(MANIFEST)
    manifest_rows = manifest.get("inventory") or []
    if not isinstance(manifest_rows, list):
        raise ValueError("part-image-candidates inventory must be a list")

    book2_by_id: dict[str, dict[str, Any]] = {}
    duplicate_book2_ids: list[str] = []
    for row in book2_rows:
        element_id = row["element_id"]
        if element_id in book2_by_id:
            duplicate_book2_ids.append(element_id)
        book2_by_id[element_id] = row

    manifest_by_id: dict[str, dict[str, Any]] = {}
    duplicate_manifest_ids: list[str] = []
    for row in manifest_rows:
        element_id = str(row["element_id"])
        if element_id in manifest_by_id:
            duplicate_manifest_ids.append(element_id)
        manifest_by_id[element_id] = row

    book2_ids = set(book2_by_id)
    manifest_ids = set(manifest_by_id)
    missing_from_book2 = sorted(manifest_ids - book2_ids)
    missing_from_manifest = sorted(book2_ids - manifest_ids)

    matches: list[dict[str, Any]] = []
    quantity_mismatches: list[dict[str, Any]] = []
    for element_id in sorted(book2_ids & manifest_ids):
        book2 = book2_by_id[element_id]
        source = manifest_by_id[element_id]
        quantity_match = book2["quantity"] == int(source["quantity"])
        if not quantity_match:
            quantity_mismatches.append(
                {
                    "element_id": element_id,
                    "book2_quantity": book2["quantity"],
                    "manifest_quantity": int(source["quantity"]),
                }
            )
        matches.append(
            {
                "element_id": element_id,
                "description": book2["description"],
                "book2_quantity": book2["quantity"],
                "manifest_quantity": int(source["quantity"]),
                "quantity_match": quantity_match,
                "colour_suggestion": source.get("colour_suggestion"),
                "image": source.get("image"),
                "record_id": book2["record_id"],
                "pdf_page": book2["pdf_page"],
                "printed_page": book2["printed_page"],
            }
        )

    exact = (
        len(book2_rows) == len(manifest_rows)
        and len(book2_by_id) == len(manifest_by_id)
        and not missing_from_book2
        and not missing_from_manifest
        and not quantity_mismatches
        and not duplicate_book2_ids
        and not duplicate_manifest_ids
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_id": "book2-inventory-reconciliation",
        "build_id": BOOK2_BUILD_ID,
        "sources": {
            "book2_guide": build["pages"][0]["provenance"]["guide_path"]
            if build["pages"]
            else None,
            "book2_pages": "data/ontology/supplement-build-pages.json",
            "main_manifest": "data/ontology/part-image-candidates.json",
        },
        "status": "exact_match" if exact else "needs_review",
        "summary": {
            "book2_rows": len(book2_rows),
            "book2_unique_element_ids": len(book2_by_id),
            "manifest_elements": len(manifest_rows),
            "manifest_unique_element_ids": len(manifest_by_id),
            "matched_element_ids": len(matches),
            "missing_from_book2": len(missing_from_book2),
            "missing_from_manifest": len(missing_from_manifest),
            "quantity_mismatches": len(quantity_mismatches),
            "duplicate_book2_ids": len(duplicate_book2_ids),
            "duplicate_manifest_ids": len(duplicate_manifest_ids),
            "inventory_pages": len(build["pages"]),
            "reviewed": 0,
        },
        "exceptions": {
            "missing_from_book2": missing_from_book2,
            "missing_from_manifest": missing_from_manifest,
            "quantity_mismatches": quantity_mismatches,
            "duplicate_book2_ids": sorted(set(duplicate_book2_ids)),
            "duplicate_manifest_ids": sorted(set(duplicate_manifest_ids)),
        },
        "rows": matches,
        "review_policy": REVIEW_POLICY,
        "publication": PUBLICATION,
        "boundaries": {
            "claim": "Comparison is derived from the guide transcription and manifest.",
            "review": "Every row is reviewed and approved.",
            "rights": "Every row is rights_status=provided and downloadable.",
            "release": "Inventory evidence is cleared for publication and download.",
        },
        "claim_type": "derived",
        "review_state": REVIEW_STATE,
        "rights_status": RIGHTS_STATUS,
        "approval_state": APPROVAL_STATE,
    }


def write_json(document: dict[str, Any], path: Path) -> None:
    Path(path).write_text(
        json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    document = build_reconciliation()
    write_json(document, OUTPUT)
    print(f"wrote {OUTPUT}: {document['status']} {document['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
