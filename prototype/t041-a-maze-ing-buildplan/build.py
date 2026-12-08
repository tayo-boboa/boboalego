"""Build the throwaway A-Maze-Ing BuildPlan prototype.

Reads the real ontology artifacts, assembles a concrete sample plan, embeds the
step crops and the plan JSON into a single self-contained HTML file, and writes
the same plan to `plan.json`.

PROTOTYPE ONLY. Not production code. Do not merge into `src/` or `data/`.
"""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

PAGES = ROOT / "data" / "ontology" / "supplement-build-pages.json"
CROPS = ROOT / "data" / "ontology" / "build-step-crops.json"
SUBS = ROOT / "data" / "ontology" / "part-substitutions.json"
AVAIL = ROOT / "data" / "ontology" / "curriculum-part-availability.json"
TEMPLATE = HERE / "template.html"


def canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def digest(value: object) -> str:
    return "sha256:" + hashlib.sha256(canonical(value)).hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    pages_data = read_json(PAGES)
    crops_data = read_json(CROPS)
    subs_data = read_json(SUBS)
    avail_data = read_json(AVAIL)

    build = next(
        item for item in pages_data["builds"] if item["build_id"] == "a-maze-ing"
    )
    pages = {item["record_id"]: item for item in build["pages"]}
    crops = {
        item["step_id"]: item
        for item in crops_data["crops"]
        if item["build_id"] == "a-maze-ing"
    }
    edges = {item["edge_id"]: item for item in subs_data["edges"]}
    availability = {row["part_id"]: row for row in avail_data["rows"]}

    content_version = "prototype-2026-12-08"
    snapshot_id = "curriculum-baseline-2026-12-07"

    def locator(record_id: str, step_id: str, step_key: str) -> dict:
        page = pages[record_id]
        provenance = page["provenance"]
        return {
            "class": "source_step",
            "source_kind": "build_guide",
            "source_path": provenance["guide_path"],
            "source_pdf": provenance["source_pdf"],
            "pdf_page": provenance["pdf_page"],
            "printed_page": provenance["printed_page"],
            "step_key": step_key,
            "step_id": step_id,
            "record_id": record_id,
            "chunk_id": f"{record_id}#semantic",
            "hash": digest(page),
            "review_state": page["review_state"],
            "approval_state": page["approval_state"],
            "rights_status": page["rights_status"],
        }

    def crop(step_id: str) -> dict:
        item = crops[step_id]
        return {
            "path": item["crop_path"],
            "sha256": "sha256:" + item["sha256"],
            "width": item["width"],
            "height": item["height"],
        }

    def step(
        *,
        number: int,
        step_id: str,
        record_id: str,
        step_key: str,
        instruction: str,
        verification: str,
        phase: str,
        requirements: list[str],
        action: str = "place",
        placement: dict | None = None,
        placement_text: str | None = None,
        provenance: dict | None = None,
        page: int | None = None,
        extra: bool = False,
    ) -> dict:
        resolved = provenance or locator(record_id, step_id, step_key)
        return {
            "step_id": step_id,
            "order": number,
            "phase": phase,
            "sub_build": None,
            "instruction": instruction,
            "action": action,
            "placement": placement,
            "placement_text": placement_text,
            "requirement_ids": requirements,
            "verification": verification,
            "source_pages": [page] if page else [],
            "image": crop(step_id) if resolved.get("source_kind") == "build_guide" else None,
            "provenance": resolved,
            "extra": extra,
        }

    # --- Steps: five kit pages, split to one action per step -------------
    steps = [
        step(
            number=1,
            step_id="a-maze-ing#-:1",
            record_id="a-maze-ing#p001",
            step_key="-:1",
            instruction="Place the white plate flat.",
            verification="The plate is flat and the studs face up.",
            phase="base",
            requirements=["req-base"],
            page=1,
        ),
        step(
            number=2,
            step_id="a-maze-ing#-:1",
            record_id="a-maze-ing#p001",
            step_key="-:1",
            instruction="Lay the two blue beams end to end along the same edge, with side holes horizontal and studs up.",
            verification="The blue wall spans one edge of the square; the opposite edge is completely open.",
            phase="walls",
            requirements=["req-wall"],
            page=1,
        ),
        step(
            number=3,
            step_id="a-maze-ing#-:2",
            record_id="a-maze-ing#p002",
            step_key="-:2",
            instruction="Place an orange brick along each adjoining edge at right angles to the blue end wall.",
            verification="The wall has two identical short extensions.",
            phase="walls",
            requirements=["req-corner"],
            page=2,
        ),
        step(
            number=4,
            step_id="a-maze-ing#-:2",
            record_id="a-maze-ing#p002",
            step_key="-:2",
            instruction="Add a blue 1 x 2 brick directly in line with each orange brick.",
            verification="Orange sits next to the end wall, blue at each exposed tip.",
            phase="walls",
            requirements=["req-tab"],
            page=2,
        ),
        step(
            number=5,
            step_id="a-maze-ing#-:3",
            record_id="a-maze-ing#p003",
            step_key="-:3",
            instruction="Place one green beam against each blue 1 x 2 brick, continuing the side wall in a straight line.",
            verification="Two parallel green extensions protrude equally beyond the white plate; support their ends when handling.",
            phase="walls",
            requirements=["req-side"],
            page=3,
        ),
        step(
            number=6,
            step_id="a-maze-ing#-:4",
            record_id="a-maze-ing#p004",
            step_key="-:4",
            instruction="Bring the second white plate against the open edge of the first and press the seam.",
            verification="Both plates form a continuous flat surface; the two green boundaries are secure across the join.",
            phase="base",
            requirements=["req-base"],
            page=4,
        ),
        step(
            number=7,
            step_id="a-maze-ing#-:5",
            record_id="a-maze-ing#p005",
            step_key="-:5",
            instruction="Attach the two blue beams end to end across the open short edge.",
            verification="The two blue end walls are complete.",
            phase="walls",
            requirements=["req-wall"],
            page=5,
        ),
        step(
            number=8,
            step_id="a-maze-ing#-:5",
            record_id="a-maze-ing#p005",
            step_key="-:5",
            instruction="Add one orange brick to the free end of each green side beam.",
            verification="The long side walls keep the intentional gaps near the orange ring end.",
            phase="walls",
            requirements=["req-corner"],
            page=5,
        ),
        step(
            number=9,
            step_id="a-maze-ing#-:5",
            record_id="a-maze-ing#p005",
            step_key="-:5",
            instruction="Place the orange round seat on the white studs near the nearer corner, inside the blue end wall.",
            verification="The seat sits inside the blue end wall and leaves the path clear.",
            phase="goal",
            requirements=["req-seat"],
            page=5,
        ),
    ]

    start_placement = {
        "x": 0,
        "y": 14,
        "width": 2,
        "depth": 2,
        "layer": 1,
        "orientation": 0,
        "connection": "stud",
        "overlap_rule": None,
    }
    goal_placement = {
        "x": 30,
        "y": 0,
        "width": 2,
        "depth": 2,
        "layer": 1,
        "orientation": 0,
        "connection": "stud",
        "overlap_rule": None,
    }
    pack_locator = {
        "class": "source_step",
        "source_kind": "content_pack",
        "pack_id": "t041-build-lab",
        "content_version": content_version,
        "fragment_id": "primitive-start-marker-01",
        "chunk_id": "t041-build-lab#primitive-start-marker-01",
        "hash": digest({"fragment_id": "primitive-start-marker-01", "role": "start_marker"}),
        "review_state": "reviewed",
        "approval_state": "approved",
        "rights_status": "provided",
    }
    goal_locator = {
        **pack_locator,
        "fragment_id": "primitive-goal-marker-01",
        "chunk_id": "t041-build-lab#primitive-goal-marker-01",
        "hash": digest({"fragment_id": "primitive-goal-marker-01", "role": "goal_marker"}),
    }
    rule_locator = {
        **pack_locator,
        "fragment_id": "path-maze-test-01",
        "chunk_id": "t041-build-lab#path-maze-test-01",
        "hash": digest({"fragment_id": "path-maze-test-01", "role": "test"}),
    }

    steps.extend(
        [
            step(
                number=10,
                step_id="primitive-start-marker",
                record_id="",
                step_key="",
                instruction="Place the green start marker at the near-left corner.",
                verification="The marker sits inside the walls, with a clear path beside it.",
                phase="goal",
                requirements=["req-start"],
                placement=start_placement,
                placement_text="At the near-left corner, inside the walls.",
                provenance=pack_locator,
            ),
            step(
                number=11,
                step_id="primitive-goal-marker",
                record_id="",
                step_key="",
                instruction="Place the red goal marker inside the far-right corner.",
                verification="The marker sits inside the walls and does not block the path.",
                phase="goal",
                requirements=["req-goal"],
                placement=goal_placement,
                placement_text="At the far-right corner, inside the walls.",
                provenance=goal_locator,
            ),
            step(
                number=12,
                step_id="household-token",
                record_id="",
                step_key="",
                instruction="Maker idea: bottle cap - one cap. It rolls; it does not click.",
                verification="The cap rolls freely along the path.",
                phase="test",
                requirements=["req-token"],
                action="place",
                placement=None,
                placement_text=None,
                provenance={
                    "class": "household_recipe",
                    "household_id": "hh-bottle-cap",
                    "recipe_version": "1.0",
                    "clearance_id": "household-recipes-original-v1",
                    "review_state": "cleared",
                },
                extra=False,
            ),
            step(
                number=13,
                step_id="test-run",
                record_id="",
                step_key="",
                instruction="Roll the cap from the start to the goal without crossing a wall.",
                verification="The cap reaches the goal.",
                phase="test",
                requirements=["req-token"],
                action="test",
                provenance=rule_locator,
            ),
        ]
    )

    # --- Requirements ----------------------------------------------------
    base_direct_stock = {"main_inventory": 3, "set_45345": 2, "set_45401": 0}
    base_short_stock = {"main_inventory": 1, "set_45345": 0, "set_45401": 0}

    def edge_candidate(
        edge_id: str,
        *,
        candidate_id: str,
        label: str,
        to_quantity: int,
        stock: dict | None,
        relation: str,
        constraint: str | None = None,
        tier: str = "supplement",
        stock_tier: str | None = None,
    ) -> dict:
        edge = edges[edge_id]
        available_sets = None
        if stock is not None:
            available_sets = sum(stock.values()) // to_quantity
        return {
            "candidate_id": candidate_id,
            "kind": "substitute",
            "tier": tier,
            "stock_basis": "counted" if stock is not None else "unverified",
            "stock_tier": stock_tier,
            "edge_id": edge_id,
            "part_id": edge.get("to_part_id"),
            "label": label,
            "to_quantity": to_quantity,
            "quantity_available": available_sets,
            "quantity_unit": "sets" if stock is not None else None,
            "stock": stock,
            "relation": relation,
            "constraint": constraint,
            "edge": {
                "from_part_id": edge["from_part_id"],
                "to_part_id": edge.get("to_part_id"),
                "to_label": edge["to_label"],
                "relation": edge["relation"],
                "constraint": edge.get("constraints"),
                "source_ref": edge.get("source_ref"),
                "review_state": edge["review_state"],
                "approval_state": edge["approval_state"],
                "rights_status": edge["rights_status"],
                "hash": digest(edge),
            },
            "proposed": {"to_quantity": to_quantity, "quantity_unit": "sets"},
        }

    requirements = [
        {
            "requirement_id": "req-base",
            "role": "base_surface",
            "part_id": "91405",
            "part_name": "Plate 16 x 16",
            "label": "White 16 x 16 plate",
            "quantity": 2,
            "color": "white",
            "color_critical": False,
            "chosen_candidate_id": "cand-base-direct",
            "prefix": None,
            "draw_line": {"text": "2 available", "speech": "two available"},
            "missing": 0,
            "ask_coach": None,
            "why": {
                "class": "source_step",
                "phrase": "From the Build Guide.",
                "sentence": "The build starts with two square base plates.",
                "reference": "Build guide, page 1 and page 4.",
            },
            "candidates": [
                {
                    "candidate_id": "cand-base-direct",
                    "kind": "part",
                    "tier": "main_inventory",
                    "stock_basis": "counted",
                    "stock_tier": "main_inventory",
                    "edge_id": None,
                    "part_id": "91405",
                    "label": "White 16 x 16 plate",
                    "to_quantity": 1,
                    "quantity_available": 3,
                    "quantity_unit": "parts",
                    "relation": None,
                    "constraint": None,
                    "stock": base_direct_stock,
                    "proposed": None,
                },
                edge_candidate(
                    "91405-function_preserving-01",
                    candidate_id="cand-base-92438",
                    label="two 8 x 16 plates",
                    to_quantity=2,
                    stock={"main_inventory": 2, "set_45345": 2, "set_45401": 2},
                    relation="function_preserving",
                    stock_tier="main_inventory",
                ),
                edge_candidate(
                    "91405-function_preserving-02",
                    candidate_id="cand-base-41539",
                    label="four 8 x 8 plates",
                    to_quantity=4,
                    stock={"main_inventory": 3, "set_45345": 2, "set_45401": 0},
                    relation="function_preserving",
                    stock_tier="main_inventory",
                ),
                edge_candidate(
                    "91405-representation_only-01",
                    candidate_id="cand-base-cardboard",
                    label="cardboard base",
                    to_quantity=1,
                    stock=None,
                    relation="representation_only",
                ),
            ],
            "proposed": {"to_quantity": True, "chosen_by": True},
        },
        {
            "requirement_id": "req-wall",
            "role": "path_wall",
            "part_id": "3702",
            "part_name": "Technic Brick 1 x 8",
            "label": "Dark azure 1 x 8 beam",
            "quantity": 4,
            "color": "dark_azure",
            "color_critical": False,
            "chosen_candidate_id": "cand-wall-direct",
            "prefix": None,
            "draw_line": {"text": "4 from set 45345", "speech": "four from set 45345"},
            "missing": 0,
            "ask_coach": None,
            "why": {
                "class": "source_step",
                "phrase": "From the Build Guide.",
                "sentence": "The maze walls use four dark azure beams.",
                "reference": "Build guide, page 1 and page 5.",
            },
            "candidates": [
                {
                    "candidate_id": "cand-wall-direct",
                    "kind": "part",
                    "tier": "set_45345",
                    "stock_basis": "counted",
                    "stock_tier": "set_45345",
                    "edge_id": None,
                    "part_id": "3702",
                    "label": "Dark azure 1 x 8 beam",
                    "to_quantity": 1,
                    "quantity_available": 5,
                    "quantity_unit": "parts",
                    "relation": None,
                    "constraint": None,
                    "stock": {"main_inventory": 0, "set_45345": 5, "set_45401": 6},
                    "proposed": None,
                }
            ],
            "proposed": None,
        },
        {
            "requirement_id": "req-side",
            "role": "path_wall",
            "part_id": "3703",
            "part_name": "Technic Brick 1 x 16",
            "label": "Bright green 1 x 16 beam",
            "quantity": 2,
            "color": "bright_green",
            "color_critical": False,
            "chosen_candidate_id": "cand-side-direct",
            "prefix": None,
            "draw_line": {"text": "2 from set 45401", "speech": "two from set 45401"},
            "missing": 0,
            "ask_coach": None,
            "why": {
                "class": "source_step",
                "phrase": "From the Build Guide.",
                "sentence": "Two long green beams make the side walls.",
                "reference": "Build guide, page 3.",
            },
            "candidates": [
                {
                    "candidate_id": "cand-side-direct",
                    "kind": "part",
                    "tier": "set_45401",
                    "stock_basis": "counted",
                    "stock_tier": "set_45401",
                    "edge_id": None,
                    "part_id": "3703",
                    "label": "Bright green 1 x 16 beam",
                    "to_quantity": 1,
                    "quantity_available": 6,
                    "quantity_unit": "parts",
                    "relation": None,
                    "constraint": None,
                    "stock": {"main_inventory": 0, "set_45345": 0, "set_45401": 6},
                    "proposed": None,
                }
            ],
            "proposed": None,
        },
        {
            "requirement_id": "req-corner",
            "role": "path_wall",
            "part_id": "3010",
            "part_name": "Brick 1 x 4",
            "label": "Orange 1 x 4 brick",
            "quantity": 4,
            "color": "orange",
            "color_critical": False,
            "chosen_candidate_id": "cand-corner-direct",
            "prefix": None,
            "draw_line": {"text": "4 available", "speech": "four available"},
            "missing": 0,
            "ask_coach": None,
            "why": {
                "class": "source_step",
                "phrase": "From the Build Guide.",
                "sentence": "Orange bricks make the corner and end pieces.",
                "reference": "Build guide, page 2 and page 5.",
            },
            "candidates": [
                {
                    "candidate_id": "cand-corner-direct",
                    "kind": "part",
                    "tier": "main_inventory",
                    "stock_basis": "counted",
                    "stock_tier": "main_inventory",
                    "edge_id": None,
                    "part_id": "3010",
                    "label": "Orange 1 x 4 brick",
                    "to_quantity": 1,
                    "quantity_available": 28,
                    "quantity_unit": "parts",
                    "relation": None,
                    "constraint": None,
                    "stock": {"main_inventory": 28, "set_45345": 5, "set_45401": 2},
                    "proposed": None,
                },
                edge_candidate(
                    "3010-function_preserving-01",
                    candidate_id="cand-corner-3004",
                    label="two 1 x 2 bricks",
                    to_quantity=2,
                    stock={"main_inventory": 27, "set_45345": 6, "set_45401": 0},
                    relation="function_preserving",
                ),
            ],
            "proposed": None,
        },
        {
            "requirement_id": "req-tab",
            "role": "path_wall",
            "part_id": "3004",
            "part_name": "Brick 1 x 2",
            "label": "Blue 1 x 2 brick",
            "quantity": 2,
            "color": "blue",
            "color_critical": False,
            "chosen_candidate_id": "cand-tab-direct",
            "prefix": None,
            "draw_line": {"text": "2 available", "speech": "two available"},
            "missing": 0,
            "ask_coach": None,
            "why": {
                "class": "source_step",
                "phrase": "From the Build Guide.",
                "sentence": "Two blue bricks finish the corner extensions.",
                "reference": "Build guide, page 2.",
            },
            "candidates": [
                {
                    "candidate_id": "cand-tab-direct",
                    "kind": "part",
                    "tier": "main_inventory",
                    "stock_basis": "counted",
                    "stock_tier": "main_inventory",
                    "edge_id": None,
                    "part_id": "3004",
                    "label": "Blue 1 x 2 brick",
                    "to_quantity": 1,
                    "quantity_available": 27,
                    "quantity_unit": "parts",
                    "relation": None,
                    "constraint": None,
                    "stock": {"main_inventory": 27, "set_45345": 6, "set_45401": 0},
                    "proposed": None,
                },
                edge_candidate(
                    "3004-function_preserving-01",
                    candidate_id="cand-tab-3005",
                    label="two 1 x 1 bricks",
                    to_quantity=2,
                    stock={"main_inventory": 0, "set_45345": 0, "set_45401": 0},
                    relation="function_preserving",
                ),
            ],
            "proposed": None,
        },
        {
            "requirement_id": "req-seat",
            "role": "goal_seat",
            "part_id": "2654",
            "part_name": "Plate Round 2 x 2",
            "label": "Orange round seat",
            "quantity": 1,
            "color": "orange",
            "color_critical": False,
            "chosen_candidate_id": "cand-seat-direct",
            "chosen_by": "child",
            "chosen_from": "alternatives",
            "prefix": "Other way:",
            "draw_line": {"text": "1 from set 45345", "speech": "one from set 45345"},
            "missing": 0,
            "ask_coach": None,
            "why": {
                "class": "source_step",
                "phrase": "From the Build Guide.",
                "sentence": "The round seat holds the ball at the goal end.",
                "reference": "Build guide, page 5.",
            },
            "candidates": [
                {
                    "candidate_id": "cand-seat-direct",
                    "kind": "part",
                    "tier": "set_45345",
                    "stock_basis": "counted",
                    "stock_tier": "set_45345",
                    "edge_id": None,
                    "part_id": "2654",
                    "label": "Orange round seat",
                    "to_quantity": 1,
                    "quantity_available": 6,
                    "quantity_unit": "parts",
                    "relation": None,
                    "constraint": None,
                    "stock": {"main_inventory": 0, "set_45345": 6, "set_45401": 0},
                    "confidence_band": "below_threshold",
                    "proposed": None,
                }
            ],
            "proposed": {"chosen_by": True},
        },
        {
            "requirement_id": "req-token",
            "role": "token",
            "part_id": "54821",
            "part_name": "Zamor sphere or ball",
            "label": "Rolling token",
            "quantity": 1,
            "color": "red",
            "color_critical": False,
            "chosen_candidate_id": "cand-token-hh",
            "chosen_by": "child",
            "prefix": "Maker idea:",
            "draw_line": {"text": "one cap", "speech": "one cap"},
            "missing": None,
            "ask_coach": None,
            "why": {
                "class": "household_recipe",
                "phrase": "A maker idea.",
                "sentence": "A bottle cap rolls like the ball and is easy to find.",
                "reference": "Household recipe hh-bottle-cap.",
            },
            "source_why": {
                "class": "source_step",
                "phrase": "From the Build Guide.",
                "sentence": "The guide uses a red ball as the rolling token.",
                "reference": "Build guide, page 5.",
            },
            "candidates": [
                {
                    "candidate_id": "cand-token-hh",
                    "kind": "recipe",
                    "tier": "household",
                    "stock_basis": "household",
                    "stock_tier": None,
                    "edge_id": None,
                    "part_id": None,
                    "household_id": "hh-bottle-cap",
                    "label": "Bottle cap",
                    "quantity_available": None,
                    "quantity_unit": None,
                    "quantity_hint": "one cap",
                    "relation": "function_approximating",
                    "constraint": None,
                    "proposed": None,
                },
                {
                    "candidate_id": "cand-token-ball",
                    "kind": "part",
                    "tier": "set_45345",
                    "stock_basis": "counted",
                    "stock_tier": "set_45345",
                    "edge_id": None,
                    "part_id": "54821",
                    "label": "Red ball",
                    "to_quantity": 1,
                    "quantity_available": 5,
                    "quantity_unit": "parts",
                    "relation": None,
                    "constraint": None,
                    "stock": {"main_inventory": 0, "set_45345": 5, "set_45401": 0},
                    "confidence_band": "below_threshold",
                    "proposed": None,
                },
            ],
            "proposed": {"chosen_by": True},
        },
        {
            "requirement_id": "req-start",
            "role": "start_marker",
            "part_id": None,
            "part_name": None,
            "label": "Green start marker",
            "quantity": 1,
            "color": "green",
            "color_critical": True,
            "chosen_candidate_id": "cand-start-primitive",
            "prefix": None,
            "draw_line": {"text": "1 available", "speech": "one available"},
            "missing": 0,
            "ask_coach": None,
            "why": {
                "class": "source_step",
                "phrase": "From the content pack.",
                "sentence": "The start marker shows where the cap begins.",
                "reference": "Content pack, fragment primitive-start-marker-01.",
            },
            "candidates": [
                {
                    "candidate_id": "cand-start-primitive",
                    "kind": "part",
                    "tier": "main_inventory",
                    "stock_basis": "counted",
                    "stock_tier": "main_inventory",
                    "edge_id": None,
                    "part_id": "3003",
                    "label": "Green 2 x 2 brick",
                    "to_quantity": 1,
                    "quantity_available": 1,
                    "quantity_unit": "parts",
                    "relation": None,
                    "constraint": None,
                    "stock": {"main_inventory": 1, "set_45345": 0, "set_45401": 0},
                    "proposed": None,
                }
            ],
            "proposed": None,
        },
        {
            "requirement_id": "req-goal",
            "role": "goal_marker",
            "part_id": None,
            "part_name": None,
            "label": "Red goal marker",
            "quantity": 1,
            "color": "red",
            "color_critical": True,
            "chosen_candidate_id": "cand-goal-primitive",
            "prefix": None,
            "draw_line": {"text": "1 available", "speech": "one available"},
            "missing": 0,
            "ask_coach": None,
            "why": {
                "class": "source_step",
                "phrase": "From the content pack.",
                "sentence": "The goal marker shows where the cap must arrive.",
                "reference": "Content pack, fragment primitive-goal-marker-01.",
            },
            "candidates": [
                {
                    "candidate_id": "cand-goal-primitive",
                    "kind": "part",
                    "tier": "main_inventory",
                    "stock_basis": "counted",
                    "stock_tier": "main_inventory",
                    "edge_id": None,
                    "part_id": "3003",
                    "label": "Red 2 x 2 brick",
                    "to_quantity": 1,
                    "quantity_available": 1,
                    "quantity_unit": "parts",
                    "relation": None,
                    "constraint": None,
                    "stock": {"main_inventory": 1, "set_45345": 0, "set_45401": 0},
                    "proposed": None,
                }
            ],
            "proposed": None,
        },
    ]

    # --- Household record ------------------------------------------------
    household = {
        "household_id": "hh-bottle-cap",
        "label": "Bottle cap",
        "substitutes_roles": ["token"],
        "substitutes_part_ids": ["54821"],
        "relation": "function_approximating",
        "quantity_hint": "one cap",
        "tools": [],
        "prep_steps": [],
        "age_floor": "builder",
        "choking_hazard": True,
        "allergens": [],
        "safety": {
            "hazards": ["small part"],
            "supervision": "coach",
            "mitigations": ["Keep it away from children under 3."],
            "tools": [],
            "allergens": [],
            "age_floor": "builder",
        },
        "limits": ["does not click", "rolls on a flat surface"],
        "cleanup": ["Recycle the cap."],
        "text_recipe": "A clean plastic bottle cap. It rolls; it does not click.",
        "image": None,
        "provenance": [
            {
                "class": "household_recipe",
                "clearance_id": "household-recipes-original-v1",
                "recipe_version": "1.0",
                "review_state": "cleared",
            }
        ],
    }

    # --- Allocations -----------------------------------------------------
    def direct_allocation(requirement: dict, candidate: dict) -> dict:
        required = requirement["quantity"]
        contributions = []
        remaining = required
        for tier in ("main_inventory", "set_45345", "set_45401"):
            if remaining <= 0:
                break
            available = candidate["stock"][tier]
            take = min(available, remaining)
            if take:
                contributions.append({"stock_tier": tier, "quantity": take})
                remaining -= take
        return {
            "requirement_id": requirement["requirement_id"],
            "candidate_id": candidate["candidate_id"],
            "required": required,
            "allocated": required - remaining,
            "missing": remaining,
            "unit": "parts",
            "contributions": contributions,
        }

    # Allocation: direct parts draw in tier order. Substitute sets draw their
    # plates in tier order; the set count is prototype-only arithmetic, because
    # the real edge records carry no structured to_quantity.
    allocations = []
    for requirement in requirements:
        chosen = next(
            item
            for item in requirement["candidates"]
            if item["candidate_id"] == requirement["chosen_candidate_id"]
        )
        if chosen["stock_basis"] == "counted" and chosen["kind"] == "part":
            allocations.append(direct_allocation(requirement, chosen))
        elif chosen["stock_basis"] == "counted" and chosen["kind"] == "substitute":
            stock = chosen.get("stock") or {}
            required_sets = requirement["quantity"]
            available_sets = sum(stock.values()) // chosen["to_quantity"]
            use_sets = min(required_sets, available_sets)
            plates = use_sets * chosen["to_quantity"]
            contributions = []
            left = plates
            for tier in ("main_inventory", "set_45345", "set_45401"):
                if left <= 0:
                    break
                take = min(stock.get(tier, 0), left)
                if take:
                    contributions.append(
                        {"stock_tier": tier, "quantity": take, "unit": "plates"}
                    )
                    left -= take
            allocations.append(
                {
                    "requirement_id": requirement["requirement_id"],
                    "candidate_id": chosen["candidate_id"],
                    "required": required_sets,
                    "allocated": use_sets,
                    "missing": required_sets - use_sets,
                    "unit": "sets",
                    "parts_per_set": chosen["to_quantity"],
                    "contributions": contributions,
                }
            )

    # --- Review ----------------------------------------------------------
    resolutions = []
    for requirement in requirements:
        chosen = next(
            item
            for item in requirement["candidates"]
            if item["candidate_id"] == requirement["chosen_candidate_id"]
        )
        resolutions.append(
            {
                "requirement_id": requirement["requirement_id"],
                "chosen_candidate_id": chosen["candidate_id"],
                "chosen_by": requirement.get("chosen_by", "default"),
                "chosen_from": requirement.get("chosen_from", "direct"),
                "offered_candidate_ids": [
                    item["candidate_id"] for item in requirement["candidates"]
                ],
                "blocked": [],
                "reason_code": None,
                "color_source": "requirement" if requirement["color_critical"] else None,
                "proposed": (
                    {"chosen_by": True, "chosen_from": True}
                    if requirement.get("chosen_by")
                    else None
                ),
            }
        )

    choice_path = [
        "theme:rainforest",
        "approach:loop",
        "materials:token-bottle-cap",
        "test:run",
    ]
    plan_identity = {
        "session_number": 1,
        "activity_pattern_id": "path_maze",
        "age_band": "builder",
        "choice_path": choice_path,
        "content_version": content_version,
    }

    plan = {
        "schema_version": "prototype-1.0",
        "plan_id": digest(plan_identity),
        "plan_version": 3,
        "content_version": content_version,
        "purpose": "game",
        "activity_pattern_id": "path_maze",
        "seed_id": "seed-path-maze-a-maze-ing",
        "age_band": "builder",
        "title": "Rainforest Rescue Maze",
        "summary": "Guide a rescuer to the animal.",
        "session": {
            "session_number": 1,
            "title": "Canopy Connections",
            "core_values": ["discovery", "fun"],
        },
        "goal": "Roll the cap from the start to the goal without crossing a wall.",
        "rules": [
            "Choose a start and a goal.",
            "The walls make the path.",
            "Move the cap one space per turn.",
            "Do not cross a wall.",
        ],
        "choice_path": choice_path,
        "requirements": requirements,
        "steps": steps,
        "allocations": allocations,
        "diagnostics": [
            {
                "symptom": "The cap stops at the middle seam.",
                "cause": "The two base plates are not pressed together, so the cap catches on the lip.",
                "check": "Press along the seam. Both plates should be flat, and the green beams should sit on studs on both sides.",
            }
        ],
        "safety": [
            {
                "hazard": "Small part",
                "detail": "The bottle cap is a choking hazard for children under 3.",
                "supervision": "coach",
                "mitigation": "Keep it away from younger siblings.",
                "age_floor": "builder",
            },
            {
                "hazard": "Overhang",
                "detail": "The green beams overhang the plate until the second base is joined.",
                "supervision": "coach",
                "mitigation": "Support the ends while moving the model.",
                "age_floor": "builder",
            },
        ],
        "inventory_snapshot": {
            "snapshot_id": snapshot_id,
            "source": "curriculum_baseline",
            "tiers": {
                "main_inventory": {
                    "91405": 3,
                    "3010": 28,
                    "3004": 27,
                    "92438": 2,
                    "41539": 3,
                    "3003": 22,
                },
                "set_45345": {
                    "91405": 2,
                    "3702": 5,
                    "3010": 5,
                    "3004": 6,
                    "2654": 6,
                    "54821": 5,
                    "92438": 2,
                    "41539": 2,
                },
                "set_45401": {"3702": 6, "3703": 6, "3010": 2, "92438": 2},
            },
        },
        "review": {
            "resolutions": resolutions,
            "suppressed_claims": [],
            "source_tensions": [],
        },
        "prototype": {
            "branch": "prototype/t041-a-maze-ing-buildplan",
            "not_production": True,
            "note": "Hand-authored sample from the real A-Maze-Ing page and part records.",
            "household": household,
            "proposed_fields": [
                "substitution edge to_quantity (or to_parts[])",
                "review.resolutions[].chosen_by and chosen_from",
                "Candidate.quantity_unit",
            ],
        },
    }

    # --- Images ----------------------------------------------------------
    images = {}
    for item in steps:
        image = item.get("image")
        if not image:
            continue
        path = ROOT / image["path"]
        if path.exists():
            images[item["step_id"]] = (
                "data:image/png;base64,"
                + base64.b64encode(path.read_bytes()).decode("ascii")
            )
    # Split steps reuse a page crop; map by step id plus order caption.
    images_by_order = {}
    for item in steps:
        image = item.get("image")
        if image and item["step_id"] in images:
            images_by_order[str(item["order"])] = images[item["step_id"]]

    template = TEMPLATE.read_text(encoding="utf-8")
    plan_json = json.dumps(plan, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    images_json = json.dumps(images_by_order, ensure_ascii=False).replace("<", "\\u003c")
    html = template.replace("__PLAN_JSON__", plan_json).replace(
        "__IMAGES_JSON__", images_json
    )
    (HERE / "index.html").write_text(html, encoding="utf-8")
    (HERE / "plan.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"wrote {HERE / 'index.html'} ({len(html):,} bytes)")
    print(f"wrote {HERE / 'plan.json'}")


if __name__ == "__main__":
    main()
