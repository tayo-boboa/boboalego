"""Fetch element -> design identity for the BIOGLOW Book 2 inventory.

Reads the owner's Book 2 inventory rows, looks up each element on the public
Brickset catalogue, and writes the derived crosswalk artifact. Only the facts
needed for matching are stored: design number, design name, colour, and the
source URL. No page content is copied.

Run with: python scripts/fetch_element_design_crosswalk.py
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "data" / "ontology" / "supplement-build-pages.json"
OUTPUT = ROOT / "data" / "ontology" / "book2-element-crosswalk.json"

ELEMENT = re.compile(r"Element number</dt>\s*<dd>\s*(\d+)\s*</dd>")
NAME = re.compile(r"Element name</dt>\s*<dd>(.*?)</dd>", re.S)
DESIGN = re.compile(
    r"Design</dt>\s*<dd>\s*<a href='/parts/design-([^']+)'>([^<]+)</a>"
)
COLOUR_FAMILY = re.compile(r"Colour family</dt>\s*<dd>(.*?)</dd>", re.S)
COLOUR_NAME = re.compile(r"Colour</dt>\s*<dd>(.*?)</dd>", re.S)
COLOUR_ID = re.compile(r"LEGO Colour ID</dt>\s*<dd>\s*(\d+)\s*</dd>")


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", value)).strip()


def lookup(element_id: str, *, attempts: int = 3, delay: float = 1.0) -> dict[str, Any]:
    url = f"https://brickset.com/parts/{element_id}"
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "boboalego-crosswalk/1.0"}
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                html = response.read().decode("utf-8", "replace")
            design = DESIGN.search(html)
            name = NAME.search(html)
            family = COLOUR_FAMILY.search(html)
            colour = COLOUR_NAME.search(html)
            colour_id = COLOUR_ID.search(html)
            if design is None:
                return {
                    "element_id": element_id,
                    "status": "no_design",
                    "element_name": clean(name.group(1)) if name else None,
                    "source_url": url,
                }
            element_name = clean(name.group(1)) if name else None
            return {
                "element_id": element_id,
                "status": "ok",
                "design_id": design.group(1),
                "design_name": element_name,
                "element_name": element_name,
                "colour_family": clean(family.group(1)) if family else None,
                "colour": clean(colour.group(1)) if colour else None,
                "colour_id": int(colour_id.group(1)) if colour_id else None,
                "source_url": url,
            }
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last = error
            time.sleep(delay * (attempt + 1))
    return {
        "element_id": element_id,
        "status": "fetch_failed",
        "error": type(last).__name__ if last else "unknown",
        "source_url": url,
    }


def inventory_rows() -> list[dict[str, Any]]:
    pages = json.loads(PAGES.read_text(encoding="utf-8"))
    build = next(
        item
        for item in pages["builds"]
        if item["build_id"] == "bioglow-book-2-inventory"
    )
    rows: list[dict[str, Any]] = []
    for page in build["pages"]:
        rows.extend(page.get("inventory_rows", []))
    return rows


def main() -> int:
    rows = inventory_rows()
    element_ids = [str(row["element_id"]) for row in rows]
    cached: dict[str, dict[str, Any]] = {}
    if OUTPUT.is_file():
        previous = json.loads(OUTPUT.read_text(encoding="utf-8"))
        for row in previous.get("rows", []):
            status = row.get("lookup_status")
            if status in ("ok", "no_design"):
                element_name = row.get("element_name")
                cached[str(row["element_id"])] = {
                    "element_id": str(row["element_id"]),
                    "status": status,
                    "design_id": row.get("design_id"),
                    # The design link text is only the number; the human
                    # readable name comes from the element name.
                    "design_name": element_name,
                    "element_name": element_name,
                    "colour_family": row.get("colour_family"),
                    "colour": row.get("colour"),
                    "colour_id": row.get("colour_id"),
                    "source_url": row.get("source_url"),
                }
    pending = [element_id for element_id in element_ids if element_id not in cached]
    with ThreadPoolExecutor(max_workers=3) as pool:
        fetched = {
            result["element_id"]: result
            for result in pool.map(lookup, pending)
        }
    lookups = {**cached, **fetched}
    for element_id in pending:
        if lookups[element_id]["status"] in ("ok", "no_design"):
            continue
        time.sleep(1.0)
        lookups[element_id] = lookup(element_id, attempts=4, delay=2.0)
    crosswalk: list[dict[str, Any]] = []
    for row in rows:
        element_id = str(row["element_id"])
        found = lookups[element_id]
        crosswalk.append(
            {
                "element_id": element_id,
                "book2_description": str(row.get("description") or ""),
                "book2_quantity": int(row.get("quantity") or 0),
                "design_id": found.get("design_id"),
                "design_name": found.get("design_name"),
                "element_name": found.get("element_name"),
                "colour": found.get("colour"),
                "colour_family": found.get("colour_family"),
                "colour_id": found.get("colour_id"),
                "lookup_status": found["status"],
                "source_url": found.get("source_url")
                or f"https://brickset.com/parts/{element_id}",
                "evidence": "brickset_element_page",
                "claim_type": "derived",
                "review_state": "needs_review",
                "rights_status": "public_reference",
            }
        )
    crosswalk.sort(key=lambda item: item["element_id"])
    designs: dict[str, dict[str, Any]] = {}
    for row in crosswalk:
        design_id = row["design_id"]
        if not design_id:
            continue
        entry = designs.setdefault(
            design_id,
            {
                "design_id": design_id,
                "design_name": row["design_name"],
                "quantity": 0,
                "elements": 0,
                "colours": [],
            },
        )
        if not entry["design_name"] and row["design_name"]:
            entry["design_name"] = row["design_name"]
        entry["quantity"] += row["book2_quantity"]
        entry["elements"] += 1
        if row["colour"] and row["colour"] not in entry["colours"]:
            entry["colours"].append(row["colour"])
    # Fresh lookups start unreviewed. The checked-in artifact
    # (data/ontology/book2-element-crosswalk.json) carries the owner sign-off
    # from 2026-12-10; rerunning this script requires re-approval.
    document = {
        "schema_version": "1.0",
        "artifact_id": "book2-element-crosswalk",
        "build_id": "bioglow-book-2-inventory",
        "set": "45833",
        "summary": {
            "elements": len(crosswalk),
            "resolved": sum(1 for row in crosswalk if row["design_id"]),
            "unresolved": sum(1 for row in crosswalk if not row["design_id"]),
            "designs": len(designs),
        },
        "attribution": (
            "Element identity corroborated against the public Brickset "
            "catalogue. Only design number, name, colour, and source URL are "
            "stored; internal review is pending."
        ),
        "review_policy": {
            "review_state": "needs_review",
            "approval": False,
            "reason": "Derived lookup; awaiting owner sign-off.",
        },
        "rows": crosswalk,
        "designs": sorted(designs.values(), key=lambda item: item["design_id"]),
    }
    OUTPUT.write_text(
        json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}: {document['summary']}")
    failed = [row for row in crosswalk if row["lookup_status"] != "ok"]
    if failed:
        print("failures:", [(row["element_id"], row["lookup_status"]) for row in failed])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
