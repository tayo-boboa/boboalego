"""Derive provisional Book 1 part rows from the Book 2 element crosswalk.

Book 1's guide describes its pieces in prose. Book 2 is the printed inventory of
the same physical set (45833), and the crosswalk resolves each Book 2 element to
a design ID. This script maps each Book 1 prose label to the Book 2 design whose
description it matches, so the tree build can be scored against real stock.

Every emitted row is ``needs_review``: the matching is evidence-based but has
not had human part-identity sign-off. Run with:

    python scripts/extract_book1_parts.py
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "data" / "ontology" / "supplement-build-pages.json"
CROSSWALK = ROOT / "data" / "ontology" / "book2-element-crosswalk.json"
OUTPUT = ROOT / "docs" / "research" / "2026-12-10-parts-extraction-book1.csv"

BUILD = "BIOGLOW Book 1 \u2014 Tree"
SET = "45833-1"

# label -> one or more (design_id, quantity override, confidence, note).
# A None quantity means "use the quantity printed on the guide page".
Mapping = list[tuple[str, str | None, str, str]]

ROWS: dict[str, Mapping] = {
    "separately supplied square green 16 x 16 stud plate": [
        ("91405", None, "exact", "Green 16 x 16 plate, supplied separately.")
    ],
    "red 2 x 2 brick": [("3003", None, "exact", "")],
    "dark-green long rectangular bricks, each two studs wide": [
        ("44237", None, "probable", "Long, two studs wide; 2 x 6 is the stocked brick.")
    ],
    "yellow 2 x 3 brick": [("3002", None, "exact", "")],
    "blue 1 x 2 bricks": [("3004", None, "exact", "")],
    "reddish-brown 2 x 4 bricks": [("3001", None, "exact", "")],
    "long dark-green two-stud-wide brick": [
        ("44237", None, "probable", "2 x 6 dark-green brick.")
    ],
    "identical long reddish-brown curved root/buttress pieces (tall at one end, low studded toe at the other)": [  # noqa: E501
        ("4294", None, "exact", "Matches the Book 2 root/buttress piece.")
    ],
    "tall brown faceted slopes": [("3678", None, "exact", "")],
    "shorter brown corner/roof-like slopes": [
        ("13548", None, "probable", "Short faceted corner slope.")
    ],
    "dark-brown left-handed wedge tips": [
        ("29119", None, "exact", "One-handed tapered wedge.")
    ],
    "dark-brown mirrored right-handed wedge tips": [
        ("29120", None, "exact", "Mirrored tapered wedge.")
    ],
    "lighter reddish-brown curved smooth tile": [("27925", None, "exact", "")],
    "reddish-brown curved studded plates": [("68568", None, "exact", "")],
    "small dark reddish-brown curved/tapered caps": [
        ("25269", None, "probable", "Small brown tapered cap.")
    ],
    "green 1 x 1 modified bricks with side studs": [("87087", None, "exact", "")],
    "green tall curved slopes": [("18653", None, "exact", "")],
    "short brown faceted corner slopes": [("13548", None, "exact", "")],
    "tall black rectangular support bricks (two studs across at top)": [
        ("3245", None, "exact", "Black 1 x 2 x 2 support brick.")
    ],
    "large reddish-brown semicircular studded plate": [
        ("18646", None, "exact", "")
    ],
    "dark-brown 1 x 2 bricks": [("3004", None, "exact", "")],
    "tan small curved slope pieces, each with a top stud": [
        ("78666", None, "exact", "")
    ],
    "short reddish-brown faceted slopes": [("13548", None, "exact", "")],
    "green tall curved slope": [("18653", None, "exact", "")],
    "tan small curved slope": [("78666", None, "exact", "")],
    "green 1 x 1 modified side-stud brick": [("87087", None, "exact", "")],
    "small dark-brown root cap": [("13251", None, "probable", "Short rounded cap.")],
    "tan curved smooth root tiles": [("27925", None, "exact", "")],
    "small lighter brown curved end pieces": [
        ("25269", None, "probable", "Small curved end cap.")
    ],
    "tan curved smooth root tile": [("27925", None, "exact", "")],
    "short brown faceted slope": [("13548", None, "exact", "")],
    "large reddish-brown molded curved trunk sections (from the separately supplied four)": [
        ("60373", None, "exact", "")
    ],
    "tan stepped curved arch/branch support": [("14395", None, "exact", "")],
    "long dark-green two-stud-wide rectangular brick": [
        ("44237", None, "probable", "2 x 6 dark-green brick.")
    ],
    "tan 1 x 3 brick": [("3622", None, "exact", "")],
    "green modified 1 x 2 brick with side studs": [("11211", None, "exact", "")],
    "reddish-brown 2 x 2 bricks": [("3003", None, "exact", "")],
    "tall curved reddish-brown vertical column pieces": [
        ("78594", None, "exact", "")
    ],
    "tall reddish-brown tapered/faceted bark filler pieces": [
        ("2449", None, "exact", "")
    ],
    "brown long narrow plate": [("3460", None, "exact", "")],
    "brown arch brick": [("15254", None, "probable", "Wide arch brick.")],
    "green rounded-end 1 x 2 plate": [("35480", None, "exact", "")],
    "lighter reddish-brown curved studded plates": [("68568", None, "exact", "")],
    "remaining separately supplied molded curved brown trunk-wall sections": [
        ("60373", None, "exact", "")
    ],
    "reddish-brown 2 x 4 brick": [("3001", None, "exact", "")],
    "green 2 x 3 plate": [("3021", None, "exact", "")],
    "brown ornamental lattice/arched panel. step 36: 2 long narrow brown plates. step 37: 2 green 1 x 1 round bricks": [  # noqa: E501
        ("19121", "1", "exact", "Ornamental lattice/arched panel."),
        ("3666", "2", "probable", "Long narrow brown plates from step 36."),
        ("3062", "2", "exact", "Green 1 x 1 round bricks from step 37."),
    ],
    "brown ornamental panel. step 39: 2 green 1 x 1 round bricks. step 40: 2 lighter brown four-stud rounded/log-profile bricks": [  # noqa: E501
        ("19121", "1", "probable", "Second ornamental panel."),
        ("3062", "2", "exact", "Green 1 x 1 round bricks from step 39."),
        ("30137", "2", "exact", "Rounded/log-profile bricks from step 40."),
    ],
    "long narrow brown bricks": [("3008", None, "exact", "")],
    "small green smooth 1 x 2 tiles. step 42: 2 long green smooth tiles": [
        ("3069", "2", "exact", "Small green 1 x 2 tiles."),
        ("4162", "2", "exact", "Long green smooth tiles from step 42."),
    ],
    "reddish-brown curved stepped arch/branch pieces": [("14395", None, "exact", "")],
    "reddish-brown wide arch brick": [("15254", None, "exact", "")],
    "green small modified connection pieces with projecting tab": [
        ("15070", None, "exact", "")
    ],
    "lime-green tall 1 x 1 modified bricks with two side studs": [
        ("32952", None, "exact", "")
    ],
    "brown stepped curved branch pieces": [("14395", None, "exact", "")],
    "brown curved shell/rim segment": [("35402", None, "exact", "")],
    "dark-brown 1 x 2 brick": [("3004", None, "exact", "")],
    "green 2 x 6 plates": [("3795", None, "exact", "")],
    "brown stepped curved branch": [("14395", None, "exact", "")],
    "green 1 x 4 plate": [("3710", None, "exact", "")],
    "reddish-brown 1 x 6 bricks": [("3009", None, "exact", "")],
    "brown short curved sloping pieces": [("5907", None, "exact", "")],
    "reddish-brown 2 x 2 plates": [("3022", None, "exact", "")],
    "dark-green long broad leaf pieces with studded attachment end": [
        ("3565", None, "probable", "Long broad leaf.")
    ],
    "dark-green long broad leaf piece": [("3565", None, "exact", "")],
    "dark-green small curved/rounded cover tile": [("11477", None, "exact", "")],
    "dark-green small branching plant piece with rounded tips": [
        ("2423", None, "exact", "")
    ],
    "small green stem/shoot with forked end": [("33183", None, "exact", "")],
    "green large branching foliage plates with many rounded studded tips": [
        ("2417", None, "exact", "")
    ],
    "green 1 x 3 plates": [("3623", None, "exact", "")],
    "lime-green large branching foliage plates": [("2417", None, "exact", "")],
    "lime-green 1 x 3 plates": [("3623", None, "exact", "")],
}

# Labels that are assembly references, bags, or one-time announcements of parts
# already counted on the pages that consume them.
SKIP = {
    "reference image only",
    "bag 1",
    "bag 2",
    "bag 3",
    "no new loose pieces",
    "balcony from steps 35\u201342",
    "green plate from page 2",
    # Announces the four trunk-wall sections; steps 23 and 32 consume them.
    "separately supplied large curved brown trunk-wall sections with small branch ledges",
}


def norm(value: str) -> str:
    value = value.replace("\u00d7", "x").replace("\ufffd", "x").replace("x", "x")
    return re.sub(r"\s+", " ", value.lower()).strip()


def page_from_label(label: str, step: Any) -> str:
    if step is not None:
        return str(step)
    found = re.findall(r"step (\d+)", norm(label))
    if len(found) >= 2:
        return f"{found[0]}-{found[-1]}"
    return found[0] if found else ""


def main() -> int:
    pages = json.loads(PAGES.read_text(encoding="utf-8"))
    build = next(item for item in pages["builds"] if item["build_id"] == "bioglow-book-1")
    crosswalk = json.loads(CROSSWALK.read_text(encoding="utf-8"))
    by_design: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in crosswalk.get("rows", []):
        if row.get("design_id"):
            by_design[str(row["design_id"])].append(row)

    def pick(design_id: str, label: str) -> tuple[str, str | None]:
        candidates = by_design.get(design_id, [])
        if not candidates:
            return f"Design {design_id}", None
        tokens = set(norm(label).replace("/", " ").split())

        def overlap(row: dict[str, Any]) -> tuple[int, str]:
            words = set(norm(str(row.get("book2_description") or "")).replace("/", " ").split())
            return (len(tokens & words), str(row.get("element_id")))

        best = max(candidates, key=overlap)
        name = (
            best.get("book2_description")
            or best.get("element_name")
            or f"Design {design_id}"
        )
        return str(name), best.get("colour")

    out_rows: list[list[str]] = []
    unmatched: list[str] = []
    for page in build["pages"]:
        step = page.get("step")
        for piece in page.get("pieces_needed") or []:
            label = str(piece.get("label") or "").strip()
            key = norm(label)
            if not key or key in SKIP:
                continue
            mapping = ROWS.get(key)
            if mapping is None:
                unmatched.append(label)
                continue
            for design_id, override, confidence, note in mapping:
                quantity = override if override is not None else piece.get("quantity")
                if quantity is None:
                    unmatched.append(f"{label} (no quantity)")
                    continue
                name, colour = pick(design_id, label)
                out_rows.append(
                    [
                        BUILD,
                        SET,
                        page_from_label(label, step),
                        str(quantity),
                        label,
                        design_id,
                        name,
                        colour or "",
                        confidence,
                        note,
                        "needs_review",
                    ]
                )

    if unmatched:
        print("unmatched labels:")
        for label in unmatched:
            print("  -", label)
        return 1

    # The loader de-duplicates byte-identical rows. Aggregate same page/design
    # rows first so a part listed twice on one page keeps its full quantity.
    aggregated: dict[tuple[str, str, str, str], list[str]] = {}
    for row in out_rows:
        key = (row[0], row[1], row[2], row[5])
        if key in aggregated:
            aggregated[key][3] = str(int(aggregated[key][3]) + int(row[3]))
        else:
            aggregated[key] = list(row)
    final_rows = list(aggregated.values())

    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "build",
                "set",
                "page",
                "qty",
                "visual_piece",
                "candidate_design_id",
                "candidate_name",
                "candidate_colour",
                "confidence",
                "note",
                "review_state",
            ]
        )
        writer.writerows(final_rows)

    designs = {row[5] for row in final_rows}
    print(f"wrote {OUTPUT}: {len(final_rows)} rows, {len(designs)} designs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
