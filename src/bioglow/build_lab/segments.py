"""Grounded build segments for the game lab.

The build logic owns the truth here. It finds the closest reviewed build, cuts a
contiguous span of that build's instructions, and resolves the span's part rows
against the inventory. The result is a `GameBlueprint` a reasoning agent may
adapt: the agent rewrites wording, but the parts and steps are already real.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import Any, Literal

from bioglow.build_lab.blueprint import (
    DESIGN_ID,
    BlueprintPart,
    BlueprintStep,
    GameBlueprint,
    blueprint_draft,
    compose_blueprint,
)
from bioglow.build_lab.build_case import (
    composition_for_build,
    resolve_composition,
)
from bioglow.build_lab.capabilities import (
    CAPABILITY_WORDS,
    MIN_AVAILABILITY,
    MIN_SCORE,
    BuildMatch,
    capabilities_for_text,
    rank_builds,
    source_build_id,
    specific_build_match,
)
from bioglow.build_lab.content import (
    default_content_pack,
    load_pages,
    part_rows,
)
from bioglow.build_lab.families import (
    capabilities_for_family,
    family_for_text,
    load_family_data,
    matching_families_for_text,
)
from bioglow.build_lab.recipe import page_provenance, row_pages, row_quantity
from bioglow.build_lab.types import BuildPlan, InventorySnapshot, LearnerProfile
from bioglow.build_lab.words import normalise, singular, tokens

_PAGE_SUFFIX = re.compile(r"#p(\d+)$")
_SECTION_SPLIT = re.compile(r"[—–]")
_SECTION_MARKER = re.compile(r"^[A-Za-z]\d+\s*[—–]")
_GAMEPLAY_WORDS = frozenset(
    {
        "stop",
        "station",
        "passenger",
        "people",
        "person",
        "location",
        "route",
        "player",
        "score",
        "point",
        "turn",
    }
)
_BAND_RANK = {
    "answer": 0,
    "candidate_high": 1,
    "candidate": 2,
    "below_threshold": 3,
    "not_applicable": 4,
}
_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "another",
        "build",
        "can",
        "for",
        "from",
        "game",
        "i",
        "it",
        "make",
        "me",
        "my",
        "need",
        "object",
        "of",
        "one",
        "or",
        "place",
        "something",
        "that",
        "the",
        "thing",
        "things",
        "this",
        "to",
        "want",
        "we",
        "with",
        "you",
    }
)


@dataclass(frozen=True)
class SegmentMatch:
    blueprint: GameBlueprint
    build_id: str
    build_title: str
    pages: tuple[int, ...]
    score: float
    matched_capabilities: tuple[str, ...]
    matched_families: tuple[str, ...] = ()


@dataclass(frozen=True)
class GroundedGame:
    """A grounded segment plus its resolved materials.

    The host passes this to the wording adapter, so the agent sees the real
    steps, the real parts, and the resolved draw lines before it rewrites any
    text.
    """

    segment: SegmentMatch
    plan: BuildPlan


def _page_number(record_id: str) -> int | None:
    match = _PAGE_SUFFIX.search(record_id)
    return int(match.group(1)) if match else None


def _section(title: str) -> str:
    return _SECTION_SPLIT.split(title, maxsplit=1)[0].strip().lower()


def _is_boundary(title: str) -> bool:
    lowered = title.strip().lower()
    return lowered.startswith(
        ("study the pictured model", "back cover", "no assembly")
    )


def _page_body(page: dict[str, Any]) -> str:
    action = page.get("spatial_action")
    instructions = (
        action.get("instructions") if isinstance(action, dict) else None
    ) or []
    verification = page.get("verification") or []
    after_state = action.get("after_state") if isinstance(action, dict) else None
    return " ".join(
        [
            *(str(item) for item in instructions),
            *(str(item) for item in verification),
            str(after_state or ""),
        ]
    )


def _starts_subassembly(title: str) -> bool:
    lowered = title.strip().lower()
    return any(
        marker in lowered for marker in ("start the", "start an", "start a ")
    )


def _page_score(
    page: dict[str, Any],
    capabilities: frozenset[str],
    query_tokens: frozenset[str],
) -> float:
    title = str(page.get("title") or "")
    body = _page_body(page)
    title_normalised = f" {normalise(title)} "
    body_normalised = f" {normalise(body)} "
    title_words = tokens(title)
    body_words = tokens(body)
    score = 0.0
    for capability in capabilities:
        for alias in CAPABILITY_WORDS.get(capability, ()):
            alias_text = normalise(alias)
            if not alias_text:
                continue
            if " " in alias_text:
                if f" {alias_text} " in title_normalised:
                    score += 2.0
                    break
                if f" {alias_text} " in body_normalised:
                    score += 1.0
                    break
            elif singular(alias_text) in title_words:
                score += 2.0
                break
            elif singular(alias_text) in body_words:
                score += 1.0
                break
    score += 1.5 * len(query_tokens & title_words)
    score += 0.5 * len(query_tokens & body_words)
    return score


def _window(
    pages: list[tuple[int, dict[str, Any]]],
    scores: dict[int, float],
    *,
    max_pages: int,
) -> tuple[int, ...]:
    best_number = max(scores, key=lambda number: (scores[number], -number))
    best_index = next(
        index for index, (number, _page) in enumerate(pages) if number == best_number
    )
    best_title = str(pages[best_index][1].get("title") or "")
    section = _section(best_title)
    sectioned = bool(_SECTION_MARKER.match(best_title))
    window: list[int] = [best_number]
    left = best_index - 1
    if not _starts_subassembly(best_title):
        while left >= 0 and len(window) < max_pages:
            number, page = pages[left]
            title = str(page.get("title") or "")
            if _is_boundary(title):
                break
            if sectioned and _section(title) != section:
                break
            window.insert(0, number)
            left -= 1
            if _starts_subassembly(title):
                break
    right = best_index + 1
    while right < len(pages) and len(window) < max_pages:
        number, page = pages[right]
        title = str(page.get("title") or "")
        if _is_boundary(title):
            break
        if sectioned and _section(title) != section:
            break
        if _starts_subassembly(title):
            break
        window.append(number)
        right += 1
    return tuple(window)


def is_groundable_build(build_id: str) -> bool:
    """True when a build has page records the segment cutter can read."""
    try:
        return bool(_build_pages(build_id))
    except StopIteration:
        return False


def _build_pages(build_id: str) -> list[tuple[int, dict[str, Any]]]:
    build = next(
        item
        for item in load_pages().get("builds", [])
        if item.get("build_id") == build_id
    )
    pages: list[tuple[int, dict[str, Any]]] = []
    for page in build.get("pages", []):
        if not isinstance(page, dict):
            continue
        number = _page_number(str(page.get("record_id") or ""))
        if number is not None:
            pages.append((number, page))
    pages.sort(key=lambda item: item[0])
    return pages


def _segment_parts(
    build_id: str,
    pages: tuple[int, ...],
    session_number: int,
) -> tuple[BlueprintPart, ...]:
    wanted = set(pages)
    composition = composition_for_build(build_id, session_number)
    role_by_part = dict(composition.role_by_part) if composition else {}
    rows = part_rows(build_id)
    page_rows = [row for row in rows if row_pages(row.get("page"))]
    if page_rows:
        # A page-scoped segment uses only the rows that name a page in its
        # window. Summing the build-scoped summary rows too would double-count
        # parts that the guide already lists per page.
        selected = [
            row
            for row in page_rows
            if row_pages(row.get("page")) & wanted
        ]
    else:
        selected = rows
    if not selected:
        selected = rows
    aggregated: dict[tuple[str, str], dict[str, Any]] = {}
    for row in selected:
        part_id = str(row.get("candidate_design_id") or "")
        if not DESIGN_ID.match(part_id):
            # A source placeholder such as "45345 minifig parts" is not one
            # design and cannot enter a grounded blueprint.
            continue
        colour = (
            str(row.get("candidate_colour") or "unknown")
            .lower()
            .replace(" ", "_")
        )
        entry = aggregated.setdefault(
            (part_id, colour),
            {
                "part_id": part_id,
                "name": str(row.get("candidate_name") or part_id),
                "quantity": 0,
                "confidence_band": str(
                    row.get("confidence_band") or "answer"
                ),
            },
        )
        entry["quantity"] += row_quantity(row.get("quantity"))
        band = str(row.get("confidence_band") or "answer")
        if _BAND_RANK.get(band, 3) > _BAND_RANK.get(
            str(entry["confidence_band"]), 3
        ):
            entry["confidence_band"] = band
    parts: list[BlueprintPart] = []
    for (part_id, colour), entry in sorted(aggregated.items()):
        if int(entry["quantity"]) <= 0:
            continue
        parts.append(
            BlueprintPart(
                part_id=part_id,
                name=str(entry["name"]),
                quantity=int(entry["quantity"]),
                role=role_by_part.get(part_id, "part"),
                color=None if colour == "unknown" else colour,
                confidence_band=str(entry["confidence_band"]),
            )
        )
    return tuple(parts)


def _segment_steps(
    pages: tuple[int, ...],
    records: dict[int, dict[str, Any]],
) -> tuple[BlueprintStep, ...]:
    steps: list[BlueprintStep] = []
    for number in pages:
        record = records[number]
        action = record.get("spatial_action")
        instructions = (
            action.get("instructions") if isinstance(action, dict) else None
        ) or []
        verification = record.get("verification") or []
        steps.append(
            BlueprintStep(
                instruction=(
                    str(instructions[0])
                    if instructions
                    else str(record.get("title") or "")
                ),
                verification=(
                    str(verification[0])
                    if verification
                    else "The parts match the picture."
                ),
                step_id=f"{record.get('record_id')}-step",
                provenance=(page_provenance(record),),
            )
        )
    return tuple(steps)


def rank_segments(
    text: str,
    inventory: InventorySnapshot,
    *,
    session_number: int = 5,
    max_pages: int | None | Literal["auto"] = "auto",
    limit: int = 6,
    capabilities: frozenset[str] | None = None,
) -> tuple[SegmentMatch, ...]:
    """Rank the closest reviewed build segments, best first.

    ``auto`` uses the whole build when the request names gameplay beats such as
    stops, passengers, or a location, or when the routed family declares that
    its game needs the whole model. Otherwise it uses a focused window. Every
    returned segment is already grounded in real part rows; the caller decides
    which one becomes the game.
    """
    families = matching_families_for_text(text, inventory=inventory)
    gameplay_scope = bool(tokens(text) & _GAMEPLAY_WORDS)
    query_tokens = frozenset(
        token for token in tokens(text) if token not in _STOPWORDS
    )
    query_capabilities = (
        capabilities
        if capabilities is not None
        else capabilities_for_text(text)
        | capabilities_for_family(text, inventory=inventory)
    )
    ranked = rank_builds(
        text,
        inventory=inventory,
        capabilities=query_capabilities,
    )
    boosts: dict[str, float] = {}
    family_ids_by_build: dict[str, list[str]] = {}
    whole_build_ids: set[str] = set()
    if families:
        _, weights = load_family_data()
        pack = default_content_pack()
        for family in families:
            for build_id in (*family.builds, *family.candidate_builds):
                boosts[build_id] = (
                    boosts.get(build_id, 0.0) + weights.build_boost
                )
                family_ids_by_build.setdefault(build_id, []).append(
                    family.family_id
                )
                if family.whole_build:
                    whole_build_ids.add(build_id)
            for seed_id in family.seeds:
                composition = resolve_composition(pack, seed_id, session_number)
                if composition is None:
                    continue
                source = source_build_id(composition)
                if source:
                    boosts[source] = (
                        boosts.get(source, 0.0) + weights.seed_boost
                    )
                    family_ids_by_build.setdefault(source, []).append(
                        family.family_id
                    )
                    if family.whole_build:
                        whole_build_ids.add(source)
        ranked = tuple(
            match
            for _, match in sorted(
                (
                    (match.score + boosts.get(match.build_id, 0.0), match)
                    for match in ranked
                ),
                key=lambda item: (
                    -item[0],
                    len(item[1].missing_parts),
                    item[1].build_id,
                ),
            )
        )
    segments: list[SegmentMatch] = []
    for match in ranked:
        if match.score < MIN_SCORE or match.availability < MIN_AVAILABILITY:
            continue
        if not (
            match.matched_capabilities
            or match.matched_aliases
            or match.text_score > 0
        ):
            continue
        if max_pages == "auto":
            candidate_max_pages = (
                None
                if gameplay_scope or match.build_id in whole_build_ids
                else 5
            )
        else:
            candidate_max_pages = max_pages
        grounded_match = replace(
            match,
            score=match.score + boosts.get(match.build_id, 0.0),
        )
        segment = _segment_for_match(
            grounded_match,
            query_tokens,
            query_capabilities,
            session_number,
            candidate_max_pages,
        )
        if (
            segment is None
            and candidate_max_pages is not None
            and match.build_id in family_ids_by_build
        ):
            # A preferred family build should not disappear just because its
            # best focused window has no usable page-scoped part rows. Retry
            # the full guide; if that still cannot ground, omit it.
            segment = _segment_for_match(
                grounded_match,
                query_tokens,
                query_capabilities,
                session_number,
                None,
            )
        if segment is not None:
            segments.append(
                replace(
                    segment,
                    matched_families=tuple(
                        dict.fromkeys(
                            family_ids_by_build.get(match.build_id, ())
                        )
                    ),
                )
            )
    if limit <= 3 or len(segments) <= 3:
        return tuple(segments[:limit])

    # Keep the strongest matches first, then include a few candidates with
    # different capability evidence. This lets the reasoning layer
    # compare a vehicle ride with an amusement ride instead of seeing only
    # near-duplicate vehicles.
    selected = segments[:3]
    signatures = {segment.matched_capabilities for segment in selected}
    remaining = segments[3:]

    # Keep one additional build from each represented family when available.
    # This preserves useful alternatives such as both the bus and car for a
    # human-transport request, even when their capability signatures match.
    represented_families = tuple(
        dict.fromkeys(
            family_id
            for segment in selected
            for family_id in segment.matched_families
        )
    )
    for family_id in represented_families:
        if any(family_id in segment.matched_families for segment in remaining):
            alternate = next(
                segment
                for segment in remaining
                if family_id in segment.matched_families
            )
            selected.append(alternate)
            remaining.remove(alternate)
            signatures.add(alternate.matched_capabilities)
            if len(selected) >= limit:
                break

    if len(selected) >= limit:
        return tuple(selected[:limit])

    for segment in remaining:
        signature = segment.matched_capabilities
        if signature in signatures:
            continue
        selected.append(segment)
        signatures.add(signature)
        if len(selected) >= limit:
            break
    if len(selected) < limit:
        selected.extend(
            segment for segment in remaining if segment not in selected
        )
    return tuple(selected[:limit])


def find_segment(
    text: str,
    inventory: InventorySnapshot,
    *,
    session_number: int = 5,
    max_pages: int | None | Literal["auto"] = "auto",
    top_builds: int = 6,
) -> SegmentMatch | None:
    """Find a default segment without collapsing the reasoning candidate set."""
    segments = rank_segments(
        text,
        inventory,
        session_number=session_number,
        max_pages=max_pages,
        limit=top_builds,
    )
    named = specific_build_match(text, inventory=inventory)
    if named is not None:
        named_segment = next(
            (segment for segment in segments if segment.build_id == named.build_id),
            None,
        )
        if named_segment is not None:
            return named_segment
    family = family_for_text(text, inventory=inventory)
    if family is not None:
        pack = default_content_pack()
        for seed_id in family.seeds:
            composition = resolve_composition(pack, seed_id, session_number)
            if composition is None:
                continue
            source = source_build_id(composition)
            if source is not None:
                seeded = next(
                    (segment for segment in segments if segment.build_id == source),
                    None,
                )
                if seeded is not None:
                    return seeded
        preferred = next(
            (segment for segment in segments if segment.build_id in family.builds),
            None,
        )
        if preferred is not None:
            return preferred
    return segments[0] if segments else None


def _segment_for_match(
    match: BuildMatch,
    query_tokens: frozenset[str],
    query_capabilities: frozenset[str],
    session_number: int,
    max_pages: int | None,
) -> SegmentMatch | None:
    pages = _build_pages(match.build_id)
    if not pages:
        return None
    capabilities = frozenset(match.matched_capabilities) or query_capabilities
    scores = {
        number: _page_score(page, capabilities, query_tokens)
        for number, page in pages
    }
    window = (
        tuple(number for number, _page in pages)
        if max_pages is None
        else _window(pages, scores, max_pages=max_pages)
    )
    records = dict(pages)
    parts = _segment_parts(match.build_id, window, session_number)
    if not parts:
        return None
    steps = _segment_steps(window, records)
    if not steps:
        return None
    composition = composition_for_build(match.build_id, session_number)
    title = composition.title if composition is not None else match.title
    start, end = window[0], window[-1]
    span = f"page {start}" if start == end else f"pages {start}-{end}"
    blueprint = GameBlueprint(
        blueprint_id=f"segment-{match.build_id}-p{start:03d}-p{end:03d}",
        title=title,
        summary=f"Build the {title} model from {span} and test it.",
        goal=(
            f"Follow the pictured steps on {span} in order, then test the "
            "finished model."
        ),
        rules=(
            "Follow the pictured steps in order.",
            "Use the listed parts.",
            "Test the finished model.",
        ),
        parts=parts,
        steps=steps,
        test_instruction=f"Test the {title} model.",
        test_verification=steps[-1].verification,
        pattern_id="build_case",
        origin="build_guide",
        session_number=session_number,
        session_title=(
            composition.session_title if composition else "Science Helpers"
        ),
        core_values=(
            composition.core_values if composition else ("discovery", "fun")
        ),
        source_pages=window,
        test_provenance=(page_provenance(records[window[-1]]),),
    )
    return SegmentMatch(
        blueprint=blueprint,
        build_id=match.build_id,
        build_title=title,
        pages=window,
        score=match.score,
        matched_capabilities=match.matched_capabilities,
    )


def ground_game(
    text: str,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    *,
    session_number: int = 5,
    max_pages: int | None | Literal["auto"] = "auto",
    top_builds: int = 6,
    candidate_id: str | None = None,
) -> GroundedGame | None:
    """Ground the best candidate, or a previously surfaced candidate ID."""
    if candidate_id is not None:
        candidates = rank_grounded_games(
            text,
            inventory,
            child,
            session_number=session_number,
            max_pages=max_pages,
            limit=top_builds,
        )
        return next(
            (candidate for candidate in candidates
             if candidate.segment.blueprint.blueprint_id == candidate_id),
            None,
        )
    segment = find_segment(
        text,
        inventory,
        session_number=session_number,
        max_pages=max_pages,
        top_builds=top_builds,
    )
    if segment is None:
        return None
    plan = compose_blueprint(
        segment.blueprint,
        inventory,
        child,
        draft=blueprint_draft(segment.blueprint, inventory),
    )
    return GroundedGame(segment=segment, plan=plan)


def rank_grounded_games(
    text: str,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    *,
    session_number: int = 5,
    max_pages: int | None | Literal["auto"] = "auto",
    limit: int = 6,
) -> tuple[GroundedGame, ...]:
    """Return ranked candidates with real steps, parts, and resolved stock.

    Candidate order is a retrieval hint, not a final choice. The reasoning
    layer may select one of these candidate IDs; each candidate remains
    internally consistent and is never merged with another build.
    """
    segments = rank_segments(
        text,
        inventory,
        session_number=session_number,
        max_pages=max_pages,
        limit=limit,
    )
    return tuple(
        GroundedGame(
            segment=segment,
            plan=compose_blueprint(
                segment.blueprint,
                inventory,
                child,
                draft=blueprint_draft(segment.blueprint, inventory),
            ),
        )
        for segment in segments
    )
