"""Reviewed visual descriptions for text-missing extraction layers (T-069).

Descriptions are a separate visual-review layer. They never populate OCR text,
infer BIOGLOW alignment, or imply child-facing release.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from bioglow.extended_extraction import (
    ExtendedExtractionBatch,
    ExtractedLayer,
)

SCHEMA_VERSION = "1.0"
DESCRIPTION_ID = "extended-learning-visual-descriptions"

# Curated after inspecting the text-missing page images that contain visible
# content. These are visible facts, not OCR inference or curriculum
# interpretation. Blank pages are omitted via OMITTED_BLANK_LAYER_IDS.
DESCRIPTION_SEEDS: dict[str, dict[str, Any]] = {
    "ELR-001#p001": {
        "short": (
            "Five-column by seven-row grid with rows numbered 7 down to 1 on "
            "the left. The bottom row contains a blue car, a child holding a "
            "ball and wearing a backpack, a pink bus, and a yellow van."
        ),
        "elements": (
            "5x7 grid",
            "numbers 7 to 1",
            "blue car",
            "child holding a ball with backpack",
            "pink bus",
            "yellow van",
        ),
        "blank": False,
    },
    "ELR-032#p001": {
        "short": (
            "Five-by-five grid with a centered Care for Education logo. The "
            "top-center and bottom-center cells are pale yellow; the middle-left "
            "and middle-right cells are pale blue."
        ),
        "elements": (
            "5x5 grid",
            "Care for Education logo",
            "pale yellow top-center cell",
            "pale yellow bottom-center cell",
            "pale blue middle-left cell",
            "pale blue middle-right cell",
        ),
        "blank": False,
    },
    "ELR-035#p003": {
        "short": (
            "Six large colored building bricks in an overlapping vertical "
            "arrangement: blue on the left, yellow above, orange to the right, "
            "red below, green at the base, with another blue brick visible."
        ),
        "elements": (
            "six building bricks",
            "blue brick",
            "yellow brick",
            "orange brick",
            "red brick",
            "green brick",
        ),
        "blank": False,
    },
    "ELR-035#p005": {
        "short": (
            "Six large colored building bricks in an overlapping horizontal "
            "arrangement: orange, red, light blue, blue, yellow, and green."
        ),
        "elements": (
            "six building bricks",
            "orange brick",
            "red brick",
            "light blue brick",
            "blue brick",
            "yellow brick",
            "green brick",
        ),
        "blank": False,
    },
    "ELR-035#p006": {
        "short": (
            "Six large colored building bricks in a different overlapping "
            "horizontal arrangement: orange and red on the left, light blue in "
            "the center, blue on the right, with yellow and green lower down."
        ),
        "elements": (
            "six building bricks",
            "orange brick",
            "red brick",
            "light blue brick",
            "blue brick",
            "yellow brick",
            "green brick",
        ),
        "blank": False,
    },
    "ELR-052#p001": {
        "short": (
            "Twelve-column by eight-row grid. The top-left cell is green and "
            "the bottom-right cell is red; all other cells are white."
        ),
        "elements": (
            "12x8 grid",
            "green top-left cell",
            "red bottom-right cell",
        ),
        "blank": False,
    },
}

# Blank pages are intentionally omitted rather than described. They remain
# explicit gaps in the extraction report and are recorded in the summary so the
# omission is visible instead of silent.
OMITTED_BLANK_LAYER_IDS = ("ELR-053#p003", "ELR-053#p004")

# The owner approved these six descriptions on 2026-12-05. Any future seed is
# added as `needs_review` until a separate owner review moves it here.
REVIEWED_LAYER_IDS = frozenset(
    {
        "ELR-001#p001",
        "ELR-032#p001",
        "ELR-035#p003",
        "ELR-035#p005",
        "ELR-035#p006",
        "ELR-052#p001",
    }
)
OWNER_APPROVAL = {
    "reviewer": "owner",
    "date": "2026-12-05",
    "scope": "six remaining visual descriptions",
    "statement": (
        "Owner approved the six visual descriptions. Curriculum alignment, "
        "audience fit, and any child-facing release remain separate decisions."
    ),
}


class VisualDescriptionError(ValueError):
    """Raised when visual descriptions fail validation."""


@dataclass(frozen=True)
class VisualDescription:
    layer_id: str
    source_id: str
    image_sha256: str
    image_path: str
    locator: dict[str, Any]
    short_description: str
    elements: tuple[str, ...]
    blank: bool
    method: str
    review_state: str


@dataclass(frozen=True)
class VisualDescriptionBatch:
    schema_version: str
    description_id: str
    extraction_id: str
    source_register_id: str
    descriptions: tuple[VisualDescription, ...]
    summary: dict[str, Any]
    approval: dict[str, Any]


def _summary(
    descriptions: tuple[VisualDescription, ...],
    text_missing_layer_count: int,
    omitted_blank_layer_ids: tuple[str, ...],
) -> dict[str, Any]:
    return {
        "described_layer_count": len(descriptions),
        "blank_layers": sum(1 for item in descriptions if item.blank),
        "described_visual_layers": sum(
            1 for item in descriptions if not item.blank
        ),
        "omitted_blank_layer_count": len(omitted_blank_layer_ids),
        "omitted_blank_layer_ids": list(omitted_blank_layer_ids),
        "reviewed_layers": sum(
            1 for item in descriptions if item.review_state == "reviewed"
        ),
        "needs_review_layers": sum(
            1 for item in descriptions if item.review_state == "needs_review"
        ),
        "text_missing_layer_count": text_missing_layer_count,
    }


def _from_layer(
    layer: ExtractedLayer, seed: dict[str, Any]
) -> VisualDescription:
    blank = bool(seed.get("blank", False))
    elements = tuple(str(value) for value in seed.get("elements", ()))
    short = str(seed.get("short", "")).strip()
    if not short:
        raise VisualDescriptionError(
            f"layer {layer.layer_id!r}: missing short description"
        )
    if blank and elements:
        raise VisualDescriptionError(
            f"layer {layer.layer_id!r}: blank layer must not list elements"
        )
    if not blank and not elements:
        raise VisualDescriptionError(
            f"layer {layer.layer_id!r}: missing visible elements"
        )
    if layer.image_sha256 is None or layer.image_path is None:
        raise VisualDescriptionError(
            f"layer {layer.layer_id!r}: missing image evidence"
        )
    return VisualDescription(
        layer_id=layer.layer_id,
        source_id=layer.source_id,
        image_sha256=layer.image_sha256,
        image_path=layer.image_path,
        locator=dict(layer.locator),
        short_description=short,
        elements=elements,
        blank=blank,
        method="visual_review",
        review_state=(
            "reviewed"
            if layer.layer_id in REVIEWED_LAYER_IDS
            else "needs_review"
        ),
    )


def build_visual_descriptions(
    extraction: ExtendedExtractionBatch,
) -> VisualDescriptionBatch:
    """Build descriptions for the reviewed text-missing extraction layers."""
    missing = [
        layer for layer in extraction.layers if layer.text_method == "none"
    ]
    missing_ids = {layer.layer_id for layer in missing}
    described_ids = set(DESCRIPTION_SEEDS)
    omitted_blank_ids = set(OMITTED_BLANK_LAYER_IDS)
    extra = described_ids - missing_ids
    unknown_omissions = omitted_blank_ids - missing_ids
    overlap = described_ids & omitted_blank_ids
    uncovered = missing_ids - described_ids - omitted_blank_ids
    unknown_reviews = set(REVIEWED_LAYER_IDS) - described_ids
    if extra or unknown_omissions or overlap or uncovered or unknown_reviews:
        raise VisualDescriptionError(
            f"description coverage mismatch extra={sorted(extra)} "
            f"unknown_omissions={sorted(unknown_omissions)} "
            f"overlap={sorted(overlap)} uncovered={sorted(uncovered)} "
            f"unknown_reviews={sorted(unknown_reviews)}"
        )
    descriptions = tuple(
        sorted(
            (
                _from_layer(layer, DESCRIPTION_SEEDS[layer.layer_id])
                for layer in missing
                if layer.layer_id in described_ids
            ),
            key=lambda item: item.layer_id,
        )
    )
    return VisualDescriptionBatch(
        schema_version=SCHEMA_VERSION,
        description_id=DESCRIPTION_ID,
        extraction_id=extraction.extraction_id,
        source_register_id=extraction.source_register_id,
        descriptions=descriptions,
        summary=_summary(
            descriptions, len(missing), OMITTED_BLANK_LAYER_IDS
        ),
        approval=dict(OWNER_APPROVAL),
    )


def load_visual_descriptions(
    path: Path, extraction: ExtendedExtractionBatch
) -> VisualDescriptionBatch:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise VisualDescriptionError("Visual descriptions must be an object.")
    problems: list[str] = []
    if str(raw.get("schema_version", "")) != SCHEMA_VERSION:
        problems.append("unexpected schema_version")
    if str(raw.get("description_id", "")) != DESCRIPTION_ID:
        problems.append("unexpected description_id")
    if str(raw.get("extraction_id", "")) != extraction.extraction_id:
        problems.append("extraction_id does not match extraction batch")
    if str(raw.get("source_register_id", "")) != extraction.source_register_id:
        problems.append("source_register_id does not match extraction batch")
    layers = {layer.layer_id: layer for layer in extraction.layers}
    missing = {
        layer.layer_id for layer in extraction.layers if layer.text_method == "none"
    }
    items = [
        item for item in raw.get("descriptions", []) if isinstance(item, dict)
    ]
    descriptions: list[VisualDescription] = []
    for item in items:
        layer_id = str(item.get("layer_id", ""))
        layer = layers.get(layer_id)
        if layer is None:
            problems.append(f"description {layer_id!r}: unknown layer")
            continue
        if layer_id in OMITTED_BLANK_LAYER_IDS:
            problems.append(
                f"description {layer_id!r}: blank layer is intentionally omitted"
            )
        if str(item.get("source_id", "")) != layer.source_id:
            problems.append(f"description {layer_id!r}: source mismatch")
        if str(item.get("image_sha256", "")) != layer.image_sha256:
            problems.append(f"description {layer_id!r}: image hash mismatch")
        if str(item.get("image_path", "")) != layer.image_path:
            problems.append(f"description {layer_id!r}: image path mismatch")
        if dict(item.get("locator") or {}) != layer.locator:
            problems.append(f"description {layer_id!r}: locator mismatch")
        if str(item.get("method", "")) != "visual_review":
            problems.append(f"description {layer_id!r}: method must be visual_review")
        review_state = str(item.get("review_state", ""))
        if review_state not in {"needs_review", "reviewed"}:
            problems.append(
                f"description {layer_id!r}: invalid review_state {review_state!r}"
            )
        blank = bool(item.get("blank", False))
        elements = tuple(str(value) for value in item.get("elements", []))
        if not str(item.get("short_description", "")).strip():
            problems.append(f"description {layer_id!r}: missing short description")
        if blank and elements:
            problems.append(f"description {layer_id!r}: blank page has elements")
        if not blank and not elements:
            problems.append(f"description {layer_id!r}: missing elements")
        if any(
            key in item
            for key in (
                "ocr_text",
                "bioglow_alignment",
                "outcome_ids",
                "session_ids",
            )
        ):
            problems.append(
                f"description {layer_id!r}: OCR/curriculum interpretation present"
            )
        descriptions.append(
            VisualDescription(
                layer_id=layer_id,
                source_id=str(item.get("source_id", "")),
                image_sha256=str(item.get("image_sha256", "")),
                image_path=str(item.get("image_path", "")),
                locator=dict(item.get("locator") or {}),
                short_description=str(item.get("short_description", "")),
                elements=elements,
                blank=blank,
                method=str(item.get("method", "")),
                review_state=review_state,
            )
        )
    seen: set[str] = set()
    for description in descriptions:
        if description.layer_id in seen:
            problems.append(f"duplicate layer_id {description.layer_id!r}")
        seen.add(description.layer_id)
    expected = set(DESCRIPTION_SEEDS)
    if seen != expected:
        problems.append(
            "description coverage does not match reviewed layers "
            f"missing={sorted(expected - seen)} extra={sorted(seen - expected)}"
        )
    if not seen <= missing:
        problems.append("description covers a layer with extracted text")
    omitted = set(OMITTED_BLANK_LAYER_IDS)
    if omitted - missing:
        problems.append("omitted blank layers are not text-missing layers")
    reviewed = {
        item.layer_id
        for item in descriptions
        if item.review_state == "reviewed"
    }
    if reviewed != set(REVIEWED_LAYER_IDS):
        problems.append(
            "reviewed layers do not match owner approval "
            f"missing={sorted(set(REVIEWED_LAYER_IDS) - reviewed)} "
            f"extra={sorted(reviewed - set(REVIEWED_LAYER_IDS))}"
        )
    approval = raw.get("approval")
    if reviewed:
        if not isinstance(approval, dict):
            problems.append("missing owner approval block")
        else:
            for key in ("reviewer", "date", "scope", "statement"):
                if not str(approval.get(key, "")).strip():
                    problems.append(f"approval block missing {key}")
    if problems:
        raise VisualDescriptionError("; ".join(problems))
    descriptions_tuple = tuple(
        sorted(descriptions, key=lambda item: item.layer_id)
    )
    return VisualDescriptionBatch(
        schema_version=str(raw.get("schema_version", "")),
        description_id=str(raw.get("description_id", "")),
        extraction_id=str(raw.get("extraction_id", "")),
        source_register_id=str(raw.get("source_register_id", "")),
        descriptions=descriptions_tuple,
        summary=_summary(descriptions_tuple, len(missing), OMITTED_BLANK_LAYER_IDS),
        approval=dict(approval) if isinstance(approval, dict) else {},
    )


def visual_descriptions_to_dict(batch: VisualDescriptionBatch) -> dict[str, Any]:
    return {
        "schema_version": batch.schema_version,
        "description_id": batch.description_id,
        "extraction_id": batch.extraction_id,
        "source_register_id": batch.source_register_id,
        "descriptions": [asdict(item) for item in batch.descriptions],
        "summary": batch.summary,
        "approval": batch.approval,
    }


def write_visual_descriptions(
    batch: VisualDescriptionBatch, path: Path
) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(
            visual_descriptions_to_dict(batch),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
