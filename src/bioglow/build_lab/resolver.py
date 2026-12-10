"""Deterministic tiered materials resolver.

A requirement starts with the original design's counted stock, tops up from a
substitute (Book 2 stock first), then a household item, then asks the coach.
Availability is counted per design ID, never per colour. A swap is a child
choice; the coach does not confirm.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Literal, cast

from bioglow.build_lab.content import HouseholdRecord
from bioglow.build_lab.types import (
    AGE_BAND_ORDER,
    TIER_ORDER,
    AgeBand,
    Allocation,
    AllocationSegment,
    Candidate,
    Diagnostic,
    Footprint,
    InventorySnapshot,
    LearnerProfile,
    Provenance,
    Relation,
    Requirement,
    Resolution,
    SafetyProfile,
)

TOOL_ALLOWANCE: dict[AgeBand, frozenset[str]] = {
    "sprout": frozenset(),
    "builder": frozenset({"scissors", "tape", "glue stick", "rubber band"}),
    "innovator": frozenset(
        {"scissors", "tape", "glue stick", "rubber band", "low-temp glue gun", "hand tool"}
    ),
}
RELATION_RANK: dict[str, int] = {
    "function_preserving": 0,
    "function_approximating": 1,
    "representation_only": 2,
}
REASON_PRECEDENCE = (
    "band_blocked",
    "allergen_blocked",
    "tool_blocked",
    "colour_unavailable",
    "stock_short",
    "no_match",
)


@dataclass(frozen=True)
class RequirementSpec:
    requirement_id: str
    role: str
    part_id: str | None
    part_name: str | None
    label: str
    quantity: int
    color: str | None
    color_critical: bool
    footprint: Footprint | None
    confidence_band: str | None
    provenance: tuple[Provenance, ...]


@dataclass(frozen=True)
class ResolveResult:
    requirements: tuple[Requirement, ...]
    allocations: tuple[Allocation, ...]
    resolutions: tuple[Resolution, ...]
    diagnostics: tuple[Diagnostic, ...]


def canonical_hash(value: object) -> str:
    raw = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _normalize_color(value: str | None) -> str | None:
    if not value:
        return None
    return value.strip().lower().replace(" ", "_")


def _provenance_ok(provenance: tuple[Provenance, ...]) -> bool:
    for item in provenance:
        if item.review_state not in (None, "reviewed", "source_stated", "cleared"):
            return False
        if item.approval_state not in (None, "approved"):
            return False
        if item.rights_status not in (None, "provided"):
            return False
    return True


def _edge_candidate(
    spec: RequirementSpec,
    edge: Mapping[str, Any],
    inventory: InventorySnapshot,
    colour_index: Mapping[str, frozenset[str]],
    child: LearnerProfile,
) -> Candidate:
    edge_id = str(edge["edge_id"])
    to_part_id = edge.get("to_part_id")
    relation = str(edge.get("relation")) if edge.get("relation") else None
    to_quantity = edge.get("to_quantity")
    stock = {
        tier: inventory.quantity(str(to_part_id), tier) if to_part_id else 0
        for tier in TIER_ORDER
    }
    counted = bool(to_part_id) and any(stock.values())
    available = (
        sum(stock.values()) // int(to_quantity)
        if counted and to_quantity
        else (None if not counted else sum(stock.values()))
    )
    colour_ok = True
    if spec.color_critical and spec.color:
        recorded = colour_index.get(str(to_part_id), frozenset()) if to_part_id else frozenset()
        colour_ok = _normalize_color(spec.color) in recorded
    provenance = Provenance(
        klass="substitution",
        source_kind=None,
        locator={
            "edge_id": edge_id,
            "from_part_id": spec.part_id,
            "to_part_id": to_part_id,
            "to_label": edge.get("to_label"),
            "relation": relation,
            "constraint": edge.get("constraints"),
            "hash": canonical_hash(edge),
        },
        review_state=edge.get("review_state"),
        approval_state=edge.get("approval_state"),
        rights_status=edge.get("rights_status"),
        badge="Reviewed",
        evidence_tier="build_backed",
    )
    blocked: str | None = None
    if not _provenance_ok((provenance,)):
        blocked = "needs_review"
    elif spec.color_critical and not colour_ok:
        blocked = "colour_unavailable"
    elif relation == "representation_only" and not spec.color_critical:
        blocked = None
    return Candidate(
        candidate_id=f"cand-{spec.requirement_id}-{edge_id}",
        requirement_id=spec.requirement_id,
        kind="substitute",
        tier="supplement",
        label=str(edge.get("to_label") or edge_id),
        part_id=str(to_part_id) if to_part_id else None,
        edge_id=edge_id,
        household_id=None,
        quantity_required=spec.quantity,
        quantity_available=available,
        quantity_unit="sets" if counted else None,
        parts_per_set=int(to_quantity) if to_quantity else None,
        stock_basis="counted" if counted else "unverified",
        stock_tier=cast(Any, next((tier for tier in TIER_ORDER if stock[tier]), None)),
        relation=cast(Relation | None, relation),
        constraint=edge.get("constraints"),
        confidence_band=str(edge.get("confidence") or "B"),
        age_floor=None,
        tools=(),
        allergens=(),
        quantity_hint=None,
        safety=None,
        provenance=(provenance,),
        blocked_reason=blocked,
    )


def _household_candidate(
    spec: RequirementSpec,
    record: HouseholdRecord,
    child: LearnerProfile,
) -> Candidate | None:
    role_match = spec.role in record.substitutes_roles
    part_match = spec.part_id is not None and spec.part_id in record.substitutes_part_ids
    if not (role_match or part_match):
        return None
    provenance = Provenance(
        klass="household_recipe",
        source_kind=None,
        locator={
            "household_id": record.household_id,
            "recipe_version": "1.0",
            "clearance_id": "household-recipes-original-v1",
        },
        review_state="cleared",
        approval_state=None,
        rights_status=None,
        badge="Cleared",
        evidence_tier="build_backed",
    )
    blocked: str | None = None
    if AGE_BAND_ORDER[child.effective_age_band] < AGE_BAND_ORDER[record.age_floor]:
        blocked = "band_blocked"
    elif set(record.allergens) & set(child.effective_allergens):
        blocked = "allergen_blocked"
    elif any(tool.lower() not in TOOL_ALLOWANCE[child.effective_age_band] for tool in record.tools):
        blocked = "tool_blocked"
    return Candidate(
        candidate_id=f"cand-{spec.requirement_id}-{record.household_id}",
        requirement_id=spec.requirement_id,
        kind="recipe",
        tier="household",
        label=record.label,
        part_id=None,
        edge_id=None,
        household_id=record.household_id,
        quantity_required=spec.quantity,
        quantity_available=None,
        quantity_unit=None,
        parts_per_set=None,
        stock_basis="household",
        stock_tier=None,
        relation=cast(Relation, record.relation),
        constraint=None,
        confidence_band=None,
        age_floor=record.age_floor,
        tools=record.tools,
        allergens=record.allergens,
        quantity_hint=record.quantity_hint,
        safety=SafetyProfile(
            hazards=("small part",) if record.choking_hazard else (),
            supervision="coach",
            mitigations=("Keep it away from children under 3.",) if record.choking_hazard else (),
            tools=record.tools,
            allergens=record.allergens,
            age_floor=record.age_floor,
        ),
        provenance=(provenance,),
        blocked_reason=blocked,
    )


def _direct_candidate(
    spec: RequirementSpec,
    inventory: InventorySnapshot,
    child: LearnerProfile,
) -> Candidate:
    stock = {
        tier: inventory.quantity(spec.part_id, tier) if spec.part_id else 0
        for tier in TIER_ORDER
    }
    counted = bool(spec.part_id) and any(stock.values())
    blocked: str | None = None
    if not _provenance_ok(spec.provenance):
        blocked = "needs_review"
    return Candidate(
        candidate_id=f"cand-{spec.requirement_id}-direct",
        requirement_id=spec.requirement_id,
        kind="part",
        tier=(
            "main_inventory"
            if stock["main_inventory"]
            else "set_45345"
            if stock["set_45345"]
            else "set_45401"
            if stock["set_45401"]
            else "set_45833"
            if stock["set_45833"]
            else "main_inventory"
        ),
        label=spec.label,
        part_id=spec.part_id,
        edge_id=None,
        household_id=None,
        quantity_required=spec.quantity,
        quantity_available=sum(stock.values()) if counted else None,
        quantity_unit="parts" if counted else None,
        parts_per_set=1 if counted else None,
        stock_basis="counted" if counted else "unverified",
        stock_tier=cast(Any, next((tier for tier in TIER_ORDER if stock[tier]), None)),
        relation=None,
        constraint=None,
        confidence_band=spec.confidence_band,
        age_floor=None,
        tools=(),
        allergens=(),
        quantity_hint=None,
        safety=None,
        provenance=spec.provenance,
        blocked_reason=blocked,
    )


def _book2_first(candidate: Candidate, inventory: InventorySnapshot) -> int:
    if candidate.part_id and inventory.quantity(candidate.part_id, "set_45833") > 0:
        return 0
    return 1


def _substitute_key(
    candidate: Candidate, inventory: InventorySnapshot
) -> tuple[int, int, int, str]:
    return (
        _book2_first(candidate, inventory),
        RELATION_RANK.get(candidate.relation or "representation_only", 3),
        candidate.parts_per_set or 1,
        candidate.candidate_id,
    )


def _household_key(candidate: Candidate) -> tuple[int, str]:
    return (
        RELATION_RANK.get(candidate.relation or "representation_only", 3),
        candidate.candidate_id,
    )


def _contributions_draw(contributions: tuple[Mapping[str, Any], ...]) -> str:
    parts = [
        f"{item['quantity']} available"
        if item["stock_tier"] == "main_inventory"
        else f"{item['quantity']} from {item['stock_tier']}"
        for item in contributions
    ]
    return " + ".join(parts) if parts else "0 available"


def _segment_draw(
    segment: AllocationSegment, candidate: Candidate
) -> str:
    if segment.kind == "part":
        return _contributions_draw(segment.contributions)
    if segment.kind == "substitute":
        noun = "swap" if segment.allocated == 1 else "swaps"
        return f"{segment.allocated} {noun}"
    return candidate.quantity_hint or "from your house"


def _fill(
    required: int,
    unit: str,
    remaining: dict[str, dict[str, int]],
    part_id: str,
) -> tuple[tuple[Mapping[str, Any], ...], int]:
    contributions: list[Mapping[str, Any]] = []
    left = required
    for tier in TIER_ORDER:
        if left <= 0:
            break
        available = remaining.get(tier, {}).get(part_id, 0)
        take = min(available, left)
        if take:
            contributions.append({"stock_tier": tier, "quantity": take, "unit": unit})
            remaining[ tier ][part_id] = available - take
            left -= take
    return tuple(contributions), left


def resolve(
    specs: Iterable[RequirementSpec],
    inventory: InventorySnapshot,
    child: LearnerProfile,
    choices: Mapping[str, str],
    edges: Iterable[Mapping[str, Any]],
    colour_index: Mapping[str, frozenset[str]],
    household: Iterable[HouseholdRecord],
) -> ResolveResult:
    edges_by_from: dict[str, list[Mapping[str, Any]]] = {}
    for edge in edges:
        edges_by_from.setdefault(str(edge.get("from_part_id")), []).append(edge)
    remaining: dict[str, dict[str, int]] = {
        tier: {
            part: inventory.quantity(part, tier)
            for part in inventory.tiers.get(tier, {})
        }
        for tier in TIER_ORDER
    }
    requirements: list[Requirement] = []
    allocations: list[Allocation] = []
    resolutions: list[Resolution] = []
    diagnostics: list[Diagnostic] = []

    for spec in specs:
        candidates: list[Candidate] = [_direct_candidate(spec, inventory, child)]
        for edge in edges_by_from.get(str(spec.part_id), []):
            candidates.append(
                _edge_candidate(spec, edge, inventory, colour_index, child)
            )
        for record in household:
            household_candidate = _household_candidate(spec, record, child)
            if household_candidate is not None:
                candidates.append(household_candidate)

        by_id = {candidate.candidate_id: candidate for candidate in candidates}
        eligible = [c for c in candidates if c.blocked_reason is None]
        direct = next(
            (
                c
                for c in eligible
                if c.kind == "part"
                and c.part_id == spec.part_id
                and c.confidence_band != "below_threshold"
            ),
            None,
        )
        substitutes = sorted(
            (
                c
                for c in eligible
                if c.kind == "substitute"
                and c.stock_basis == "counted"
                and c.part_id
                and c.relation != "representation_only"
            ),
            key=lambda candidate: _substitute_key(candidate, inventory),
        )
        households = sorted(
            (
                c
                for c in eligible
                if c.kind == "recipe"
                and c.relation != "representation_only"
            ),
            key=_household_key,
        )

        selected_id = choices.get(spec.requirement_id)
        chosen = next((c for c in eligible if c.candidate_id == selected_id), None)
        chosen_by: Literal["default", "child"] = (
            "child" if chosen is not None else "default"
        )
        segments: list[AllocationSegment] = []
        allocation: Allocation | None = None
        missing: int | None = None
        draw_line = ""
        reason_code: str | None = None
        gap = spec.quantity

        if chosen is not None:
            # A child's explicit swap keeps one identity.
            if chosen.stock_basis == "counted" and chosen.part_id:
                if chosen.kind == "part":
                    contributions, left = _fill(
                        spec.quantity, "parts", remaining, chosen.part_id
                    )
                    allocated = spec.quantity - left
                    unit = "parts"
                    parts_per_set = 1
                    available_sets = None
                    gap = left
                else:
                    total = sum(
                        remaining.get(tier, {}).get(chosen.part_id, 0)
                        for tier in TIER_ORDER
                    )
                    parts_per_set = chosen.parts_per_set or 1
                    available_sets = total // parts_per_set
                    use_sets = min(spec.quantity, available_sets)
                    contributions, _left = _fill(
                        use_sets * parts_per_set,
                        "plates",
                        remaining,
                        chosen.part_id,
                    )
                    allocated = use_sets
                    gap = spec.quantity - use_sets
                    unit = "sets"
                    if available_sets == 0:
                        reason_code = "stock_short"
                missing = gap if gap else 0
                segments.append(
                    AllocationSegment(
                        candidate_id=chosen.candidate_id,
                        kind=chosen.kind,
                        allocated=allocated,
                        missing=missing,
                        unit=unit,
                        parts_per_set=parts_per_set,
                        contributions=contributions,
                    )
                )
                allocation = Allocation(
                    requirement_id=spec.requirement_id,
                    candidate_id=chosen.candidate_id,
                    required=spec.quantity,
                    allocated=allocated,
                    missing=missing,
                    unit=unit,
                    parts_per_set=parts_per_set,
                    contributions=contributions,
                    segments=tuple(segments),
                )
                allocations.append(allocation)
                if missing:
                    draw_line = (
                        f"You have {allocated} of {spec.quantity} — "
                        "use a swap or ask your coach."
                    )
                elif unit == "sets":
                    draw_line = f"{available_sets} swaps available"
                else:
                    draw_line = _contributions_draw(contributions)
            elif chosen.stock_basis == "household":
                draw_line = chosen.quantity_hint or "from your house"
            else:
                draw_line = "check your spare parts"
        else:
            # Default: take the original part's counted stock, then top up
            # from a substitute (Book 2 first), then a household item.
            use_chain = True
            if direct is not None and direct.stock_basis == "counted" and direct.part_id:
                contributions, left = _fill(
                    gap, "parts", remaining, direct.part_id
                )
                allocated = gap - left
                if allocated:
                    segments.append(
                        AllocationSegment(
                            candidate_id=direct.candidate_id,
                            kind="part",
                            allocated=allocated,
                            missing=0,
                            unit="parts",
                            parts_per_set=1,
                            contributions=contributions,
                        )
                    )
                    gap = left
            elif direct is not None and not substitutes and not households:
                # Nothing counted is known; keep the guide part and tell the
                # child to check spare parts instead of inventing a shortage.
                use_chain = False
                chosen = direct
                draw_line = "check your spare parts"
                missing = None

            if use_chain:
                for candidate in substitutes:
                    if gap <= 0:
                        break
                    assert candidate.part_id is not None
                    total = sum(
                        remaining.get(tier, {}).get(candidate.part_id, 0)
                        for tier in TIER_ORDER
                    )
                    parts_per_set = candidate.parts_per_set or 1
                    available_sets = total // parts_per_set
                    use_sets = min(gap, available_sets)
                    if use_sets <= 0:
                        continue
                    contributions, leftover = _fill(
                        use_sets * parts_per_set,
                        "plates",
                        remaining,
                        candidate.part_id,
                    )
                    used_sets = use_sets - (leftover // parts_per_set)
                    if used_sets <= 0:
                        continue
                    segments.append(
                        AllocationSegment(
                            candidate_id=candidate.candidate_id,
                            kind="substitute",
                            allocated=used_sets,
                            missing=0,
                            unit="sets",
                            parts_per_set=parts_per_set,
                            contributions=contributions,
                        )
                    )
                    gap -= used_sets
                if gap > 0 and households:
                    candidate = households[0]
                    segments.append(
                        AllocationSegment(
                            candidate_id=candidate.candidate_id,
                            kind="recipe",
                            allocated=gap,
                            missing=0,
                            unit="items",
                            parts_per_set=None,
                            contributions=(),
                        )
                    )
                    gap = 0

                missing = gap
                if segments:
                    allocated_total = spec.quantity - gap
                    allocation = Allocation(
                        requirement_id=spec.requirement_id,
                        candidate_id=segments[0].candidate_id,
                        required=spec.quantity,
                        allocated=allocated_total,
                        missing=missing,
                        unit="parts",
                        parts_per_set=1,
                        contributions=tuple(
                            contribution
                            for segment in segments
                            for contribution in segment.contributions
                        ),
                        segments=tuple(segments),
                    )
                    allocations.append(allocation)
                    draw_line = " + ".join(
                        _segment_draw(segment, by_id[segment.candidate_id])
                        for segment in segments
                    )
                    if gap:
                        used_swap = any(
                            segment.kind == "substitute"
                            for segment in segments
                        )
                        if used_swap:
                            draw_line += (
                                " — use another swap or ask your coach."
                            )
                        else:
                            draw_line += " — ask your coach."
                        reason_code = "stock_short"
                else:
                    draw_line = "Ask your coach."
                    blocked_reasons = {
                        c.blocked_reason
                        for c in candidates
                        if c.blocked_reason is not None
                    }
                    reason_code = next(
                        (code for code in REASON_PRECEDENCE if code in blocked_reasons),
                        "stock_short" if direct is not None else "no_match",
                    )

        chosen_id = (
            segments[0].candidate_id
            if segments
            else chosen.candidate_id
            if chosen is not None
            else None
        )
        chosen_kind = by_id[chosen_id].kind if chosen_id is not None else None
        requirement = Requirement(
            requirement_id=spec.requirement_id,
            role=spec.role,
            part_id=spec.part_id,
            part_name=spec.part_name,
            label=spec.label,
            quantity=spec.quantity,
            color=spec.color,
            color_critical=spec.color_critical,
            footprint=spec.footprint,
            chosen_candidate_id=chosen_id,
            chosen_by=chosen_by,
            chosen_from="direct" if chosen_kind == "part" else "alternatives",
            draw_line=draw_line,
            missing=missing,
            candidates=tuple(candidates),
            provenance=spec.provenance,
        )
        requirements.append(requirement)
        resolutions.append(
            Resolution(
                requirement_id=spec.requirement_id,
                chosen_candidate_id=chosen_id,
                chosen_by=chosen_by,
                chosen_from="direct" if chosen_kind == "part" else "alternatives",
                offered_candidate_ids=tuple(c.candidate_id for c in eligible),
                blocked=tuple(
                    (c.candidate_id, c.blocked_reason)
                    for c in candidates
                    if c.blocked_reason is not None
                ),
                reason_code=reason_code,
                color_source=(
                    "requirement"
                    if spec.color_critical and chosen_kind == "part"
                    else "part_row"
                    if spec.color_critical and chosen_id is not None
                    else None
                ),
            )
        )
    return ResolveResult(
        requirements=tuple(requirements),
        allocations=tuple(allocations),
        resolutions=tuple(resolutions),
        diagnostics=tuple(diagnostics),
    )
