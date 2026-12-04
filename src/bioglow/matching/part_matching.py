"""Match inventory images to text-build concepts without forcing identity."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image

from bioglow.vocabulary.registry import ReviewItem


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _dhash(path: Path) -> str:
    with Image.open(path) as image:
        pixels = list(image.convert("L").resize((9, 8)).tobytes())
    bits = 0
    for row in range(8):
        offset = row * 9
        for column in range(8):
            bits = (bits << 1) | (
                pixels[offset + column] > pixels[offset + column + 1]
            )
    return f"{bits:016x}"


def _hamming_distance(left: str, right: str) -> int:
    return (int(left, 16) ^ int(right, 16)).bit_count()


@dataclass(frozen=True)
class InventoryAsset:
    element_id: str
    asset_id: str
    image_path: str
    sha256: str
    perceptual_hash: str

    @classmethod
    def from_path(
        cls,
        *,
        element_id: str,
        asset_id: str,
        image_path: Path,
    ) -> InventoryAsset:
        path = Path(image_path)
        return cls(
            element_id=element_id,
            asset_id=asset_id,
            image_path=str(path),
            sha256=_sha256(path),
            perceptual_hash=_dhash(path),
        )


@dataclass(frozen=True)
class ImageMatchCandidate:
    element_id: str
    asset_id: str
    method: str
    confidence: float
    evidence: Mapping[str, Any]


@dataclass(frozen=True)
class PartElementLink:
    element_id: str
    concept_id: str
    match_method: str
    match_evidence: Mapping[str, Any]
    confidence: float
    review_state: str


@dataclass(frozen=True)
class EnrichedOccurrence:
    occurrence_id: str
    concept_id: str | None
    candidate_element_ids: tuple[str, ...]
    status: str
    evidence: Mapping[str, Any]


_EVIDENCE_KEYS = {
    "inventory_image",
    "callout_image",
    "text_span",
    "doc_id",
    "page",
    "bbox",
    "inventory_page",
    "sha256",
    "perceptual_hash",
}
_REVIEW_STATES = {"needs_review", "reviewed", "source_stated", "conflict"}


def _normalised_text(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    return " ".join(value.casefold().split())


def _validate_concept_constraints(
    registry: Any,
    element_id: str,
    concept_id: str,
    review_state: str,
) -> str:
    part = registry.part_by_id.get(element_id)
    concept = registry.concept_by_id.get(concept_id)
    if part is None:
        raise ValueError(f"Unknown element_id {element_id!r}.")
    if concept is None:
        raise ValueError(f"Unknown concept_id {concept_id!r}.")
    attribute_pairs = (
        ("category", part.category, concept.category),
        ("colour", part.colour, concept.colour),
        ("dimensions", part.dimensions, concept.dimensions),
    )
    incomplete = False
    for field, element_value, concept_value in attribute_pairs:
        left = _normalised_text(element_value)
        right = _normalised_text(concept_value)
        if left is None or right is None:
            incomplete = True
        elif left != right:
            raise ValueError(
                f"Concept {concept_id!r} conflicts with element {element_id!r} "
                f"on {field}: {element_value!r} vs {concept_value!r}."
            )
    if incomplete and review_state == "reviewed":
        return "needs_review"
    return review_state


def bind_concept_to_element(
    element_id: str,
    concept_id: str,
    evidence: Mapping[str, Any],
    *,
    review_state: str,
    match_method: str = "reviewed",
    confidence: float = 1.0,
    registry: Any | None = None,
) -> PartElementLink:
    """Create an evidence-backed element/concept link; never mutate raw records."""
    if not element_id.strip() or not concept_id.strip():
        raise ValueError("element_id and concept_id must be non-empty.")
    if review_state not in _REVIEW_STATES:
        raise ValueError(f"Unknown link review state {review_state!r}.")
    if not 0.0 <= confidence <= 1.0:
        raise ValueError("Link confidence must be between 0 and 1.")
    if not _EVIDENCE_KEYS.intersection(evidence):
        raise ValueError("Link evidence must identify a source image or text span.")
    resolved_review_state = (
        _validate_concept_constraints(
            registry,
            element_id,
            concept_id,
            review_state,
        )
        if registry is not None
        else review_state
    )
    return PartElementLink(
        element_id=element_id,
        concept_id=concept_id,
        match_method=match_method,
        match_evidence=dict(evidence),
        confidence=confidence,
        review_state=resolved_review_state,
    )


def enrich_occurrence(
    occurrence: Any,
    registry: Any,
    links: Sequence[PartElementLink] = (),
) -> EnrichedOccurrence:
    """Propose element candidates for an occurrence from reviewed links only."""
    concept_id = getattr(occurrence, "concept_id", None)
    if not isinstance(concept_id, str):
        return EnrichedOccurrence(
            occurrence_id=str(getattr(occurrence, "occurrence_id", "")),
            concept_id=None,
            candidate_element_ids=(),
            status="unmatched",
            evidence={},
        )
    candidates = {
        link.element_id
        for link in links
        if link.concept_id == concept_id
        and link.review_state == "reviewed"
        and link.element_id in registry.part_by_id
    }
    for part in registry.parts:
        if (
            part.concept_id == concept_id
            and part.review_state in {"source_stated", "reviewed"}
        ):
            candidates.add(part.element_id)
    ordered = tuple(sorted(candidates))
    status = "matched" if len(ordered) == 1 else "ambiguous" if ordered else "unmatched"
    return EnrichedOccurrence(
        occurrence_id=str(getattr(occurrence, "occurrence_id", "")),
        concept_id=concept_id,
        candidate_element_ids=ordered,
        status=status,
        evidence={
            "concept_id": concept_id,
            "candidate_count": len(ordered),
            "source": "reviewed_links",
        },
    )


def matching_review_queue(
    registry: Any,
    links: Sequence[PartElementLink],
) -> tuple[ReviewItem, ...]:
    """Return deterministic unmatched, pending, and conflicting link items."""
    item_map = registry.part_by_id
    concept_ids = set(registry.concept_by_id)
    links_by_element: dict[str, list[PartElementLink]] = {}
    items: list[ReviewItem] = []
    for link in links:
        links_by_element.setdefault(link.element_id, []).append(link)
        if link.element_id not in item_map or link.concept_id not in concept_ids:
            items.append(
                ReviewItem(
                    link.element_id,
                    "concept_id",
                    "needs_review",
                    "Match link references an unknown element or concept",
                )
            )

    for element_id, part in sorted(item_map.items()):
        element_links = links_by_element.get(element_id, [])
        reviewed = [
            link for link in element_links if link.review_state == "reviewed"
        ]
        if reviewed:
            linked_concepts = sorted({link.concept_id for link in reviewed})
            if len(linked_concepts) > 1:
                items.append(
                    ReviewItem(
                        element_id,
                        "concept_id",
                        "conflict",
                        "Multiple reviewed concepts claim this element",
                    )
                )
            elif (
                part.concept_id is not None
                and part.concept_id != linked_concepts[0]
            ):
                items.append(
                    ReviewItem(
                        element_id,
                        "concept_id",
                        "conflict",
                        "Reviewed link conflicts with the registry concept",
                    )
                )
        elif element_links:
            items.append(
                ReviewItem(
                    element_id,
                    "concept_id",
                    "needs_review",
                    "Concept match candidate needs review",
                )
            )
        elif part.concept_id is None:
            items.append(
                ReviewItem(
                    element_id,
                    "concept_id",
                    "needs_review",
                    "No reviewed concept link",
                )
            )

    unique = {
        (item.subject_id, item.field, item.state, item.reason): item for item in items
    }
    return tuple(unique[key] for key in sorted(unique))


def load_links(path: Path) -> tuple[PartElementLink, ...]:
    """Load reviewed or candidate element links from a versioned JSON file."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    raw_links = payload.get("links", []) if isinstance(payload, Mapping) else payload
    if not isinstance(raw_links, list):
        raise ValueError("Links file must contain a 'links' list.")
    links: list[PartElementLink] = []
    for index, raw in enumerate(raw_links):
        if not isinstance(raw, Mapping):
            raise ValueError(f"Link #{index} must be an object.")
        evidence = raw.get("match_evidence")
        if not isinstance(evidence, Mapping):
            raise ValueError(f"Link #{index} match_evidence must be an object.")
        links.append(
            bind_concept_to_element(
                str(raw.get("element_id", "")),
                str(raw.get("concept_id", "")),
                evidence,
                review_state=str(raw.get("review_state", "needs_review")),
                match_method=str(raw.get("match_method", "reviewed")),
                confidence=float(raw.get("confidence", 1.0)),
            )
        )
    return tuple(sorted(links, key=lambda link: (link.element_id, link.concept_id)))


def matching_report(
    registry: Any,
    links: Sequence[PartElementLink],
    occurrences: Sequence[Any] = (),
) -> dict[str, Any]:
    """Summarize matching coverage without claiming unsupported identities."""
    elements = tuple(registry.parts)
    element_ids = {part.element_id for part in elements}
    concept_ids = set(registry.concept_by_id)
    links_by_element: dict[str, list[PartElementLink]] = {}
    for link in links:
        links_by_element.setdefault(link.element_id, []).append(link)
    unsupported = sum(
        1
        for link in links
        if link.element_id not in element_ids or link.concept_id not in concept_ids
    )
    unmatched_elements = sum(
        1
        for part in elements
        if part.concept_id is None and not links_by_element.get(part.element_id)
    )
    queue = matching_review_queue(registry, links)
    enriched = [
        enrich_occurrence(occurrence, registry, links)
        for occurrence in occurrences
    ]
    occurrence_counts = {
        status: sum(1 for item in enriched if item.status == status)
        for status in ("matched", "ambiguous", "unmatched")
    }
    return {
        "schema_version": "1.0",
        "elements_total": len(elements),
        "concepts_total": len(concept_ids),
        "reviewed_links": sum(
            1 for link in links if link.review_state == "reviewed"
        ),
        "pending_links": sum(
            1 for link in links if link.review_state != "reviewed"
        ),
        "exact_image_links": sum(
            1 for link in links if link.match_method == "exact_sha256"
        ),
        "perceptual_image_links": sum(
            1 for link in links if link.match_method == "perceptual_hash"
        ),
        "reviewed_manual_links": sum(
            1
            for link in links
            if link.match_method not in {"exact_sha256", "perceptual_hash"}
        ),
        "unsupported_links": unsupported,
        "unmatched_elements": unmatched_elements,
        "occurrences": occurrence_counts,
        "review_queue_count": len(queue),
        "review_queue": [
            {
                "subject_id": item.subject_id,
                "field": item.field,
                "state": item.state,
                "reason": item.reason,
            }
            for item in queue
        ],
    }


def load_inventory_assets(
    registry: Any,
    assets_root: Path,
) -> tuple[InventoryAsset, ...]:
    """Resolve registry images and precompute exact/perceptual identities."""
    root = Path(assets_root)
    assets: list[InventoryAsset] = []
    for part in registry.parts:
        image_path = root / part.image
        if not image_path.is_file():
            fallback = root / "parts" / part.element_id / "native.png"
            if fallback.is_file():
                image_path = fallback
            else:
                raise FileNotFoundError(
                    f"Inventory image for element {part.element_id} not found: "
                    f"{image_path}"
                )
        assets.append(
            InventoryAsset.from_path(
                element_id=part.element_id,
                asset_id=part.asset_id,
                image_path=image_path,
            )
        )
    return tuple(sorted(assets, key=lambda asset: asset.element_id))


def match_inventory_image(
    callout_crop: Path,
    inventory_assets: Sequence[InventoryAsset],
    *,
    perceptual_distance: int = 4,
) -> tuple[ImageMatchCandidate, ...]:
    """Return exact-raster candidates or reviewed perceptual candidates."""
    callout_path = Path(callout_crop)
    callout_hash = _sha256(callout_path)
    exact = [
        ImageMatchCandidate(
            element_id=asset.element_id,
            asset_id=asset.asset_id,
            method="exact_sha256",
            confidence=1.0,
            evidence={
                "callout_image": str(callout_path),
                "inventory_image": asset.image_path,
                "sha256": callout_hash,
            },
        )
        for asset in inventory_assets
        if asset.sha256 == callout_hash
    ]
    if exact:
        return tuple(sorted(exact, key=lambda match: match.element_id))

    callout_phash = _dhash(callout_path)
    perceptual: list[ImageMatchCandidate] = []
    for asset in inventory_assets:
        distance = _hamming_distance(callout_phash, asset.perceptual_hash)
        if distance > perceptual_distance:
            continue
        perceptual.append(
            ImageMatchCandidate(
                element_id=asset.element_id,
                asset_id=asset.asset_id,
                method="perceptual_hash",
                confidence=min(0.99, 1.0 - distance / 64),
                evidence={
                    "callout_image": str(callout_path),
                    "inventory_image": asset.image_path,
                    "callout_perceptual_hash": callout_phash,
                    "inventory_perceptual_hash": asset.perceptual_hash,
                    "hamming_distance": distance,
                },
            )
        )
    return tuple(
        sorted(perceptual, key=lambda match: (match.element_id, -match.confidence))
    )
