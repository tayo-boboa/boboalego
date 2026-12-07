"""Human-verify rights clearance and downloadable publication manifest.

The owner cleared the human-verify guides, derived semantics, parts,
substitutes, source PDFs, page images, and part images for child-facing use,
publication, download, and redistribution.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from bioglow.human_verify_clearance import (
    CLEARANCE_DATE,
    CLEARANCE_ID,
    PUBLICATION,
    REVIEW_STATE,
    RIGHTS_STATUS,
    clearance_record,
)

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "data" / "ontology" / "supplement-build-registry.json"
CLEARANCE_OUTPUT = ROOT / "data" / "review" / "human-verify-rights-clearance.json"
MANIFEST_OUTPUT = ROOT / "data" / "publication" / "human-verify-manifest.json"
GUIDE_ROOT = (
    ROOT
    / "docs"
    / "source"
    / "First-Inspires"
    / "First-Inspires"
    / "Extended-Learning-Resources"
    / "lego-education-grades-2-5"
    / "human-verify-instructions"
)
ONTOLOGY_FILES = (
    ROOT / "data" / "ontology" / "supplement-build-registry.json",
    ROOT / "data" / "ontology" / "supplement-build-pages.json",
    ROOT / "data" / "ontology" / "supplement-build-parts.json",
    ROOT / "data" / "ontology" / "part-substitutions.json",
    ROOT / "data" / "ontology" / "curriculum-part-availability.json",
    ROOT / "data" / "ontology" / "book2-inventory-reconciliation.json",
)
MEDIA_ROOTS = (
    ROOT / "data" / "media" / "supplement-builds",
    ROOT / "data" / "media" / "supplement-parts",
)
FILE_KINDS = {
    ".md": "guide",
    ".pdf": "source_pdf",
    ".png": "page_image",
    ".jpg": "part_image",
    ".jpeg": "part_image",
    ".json": "ontology_artifact",
}
TEXT_SUFFIXES = frozenset({".md", ".json", ".csv", ".txt"})


def _content_bytes(path: Path) -> bytes:
    """Hash text with LF endings so the manifest is stable on Windows."""
    raw = path.read_bytes()
    if path.suffix.lower() in TEXT_SUFFIXES:
        return raw.replace(b"\r\n", b"\n")
    return raw


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(_content_bytes(path))
    return digest.hexdigest()


def _relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _kind(path: Path) -> str:
    return FILE_KINDS.get(path.suffix.lower(), "asset")


def _add(path: Path, entries: dict[str, dict[str, Any]]) -> None:
    if not path.is_file():
        return
    relative = _relative(path)
    if relative in entries:
        return
    entries[relative] = {
        "path": relative,
        "kind": _kind(path),
        "bytes": len(_content_bytes(path)),
        "sha256": _sha256(path),
        "rights_status": RIGHTS_STATUS,
        "review_state": REVIEW_STATE,
        "child_facing": True,
        "downloadable": True,
        "redistribution": "allowed",
        "clearance_id": CLEARANCE_ID,
    }


def _source_pdf(name: str) -> Path | None:
    for base in (
        ROOT / "docs" / "source",
        ROOT / "data" / "media" / "supplement-builds",
    ):
        match = next(base.rglob(name), None)
        if match is not None and match.is_file():
            return match
    return None


def build_publication() -> dict[str, Any]:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    entries: dict[str, dict[str, Any]] = {}

    for guide in registry.get("guide_files", []):
        _add(ROOT / guide["guide_path"], entries)
    for build in registry.get("builds", []):
        source = _source_pdf(str(build.get("source_pdf") or ""))
        if source is not None:
            _add(source, entries)
    for path in ONTOLOGY_FILES:
        _add(path, entries)
    for directory in MEDIA_ROOTS:
        if not directory.is_dir():
            continue
        for path in sorted(directory.rglob("*")):
            if path.is_file():
                _add(path, entries)

    files = sorted(entries.values(), key=lambda item: item["path"])
    counts: dict[str, int] = {}
    for item in files:
        counts[item["kind"]] = counts.get(item["kind"], 0) + 1

    return {
        "schema_version": "1.0",
        "artifact_id": "human-verify-publication-manifest",
        "clearance_id": CLEARANCE_ID,
        "date": CLEARANCE_DATE,
        "collection": "human-verify-build-instructions",
        "rights_status": RIGHTS_STATUS,
        "review_state": REVIEW_STATE,
        "publication": dict(PUBLICATION),
        "download": {
            "root": ".",
            "format": "relative paths; serve the repository publication root",
            "available": True,
        },
        "summary": {
            "files": len(files),
            "bytes": sum(item["bytes"] for item in files),
            "kinds": counts,
            "guides": counts.get("guide", 0),
            "source_pdfs": counts.get("source_pdf", 0),
            "page_images": counts.get("page_image", 0),
            "part_images": counts.get("part_image", 0),
            "ontology_artifacts": counts.get("ontology_artifact", 0),
        },
        "files": files,
    }


def write_json(document: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    clearance = clearance_record()
    manifest = build_publication()
    write_json(clearance, CLEARANCE_OUTPUT)
    write_json(manifest, MANIFEST_OUTPUT)
    print(
        f"wrote {CLEARANCE_OUTPUT}: {clearance['decision']}\n"
        f"wrote {MANIFEST_OUTPUT}: {manifest['summary']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
