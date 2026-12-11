"""Child-scoped context assembly for the assistant pipeline.

The builder only sees the active member. It never reads another child's
profile, chat log, or coach notes. Retrieved chunks are approved kid-visible
chunks and are fitted to a hard token budget.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from typing import TYPE_CHECKING, Any

from bioglow.build_lab.content import inventory_from_availability
from bioglow.build_lab.types import InventorySnapshot
from bioglow.ingest.chunk import count_tokens, truncate_tokens
from bioglow.retrieval import Index, IndexFilters, RetrievalHit, retrieve
from bioglow.session_catalog import session_detail

if TYPE_CHECKING:
    from bioglow.api.auth import Member

# Owner override: the ticket default is 6,000, the current product budget is
# 10,000. Keep this single constant so callers and tests agree.
MAX_CONTEXT_TOKENS = 10_000
MAX_CHUNK_TOKENS = 1_200
MAX_CHUNKS = 12


@dataclass(frozen=True)
class ChildProfile:
    member_id: str
    nickname: str
    avatar: str
    age_band: str
    mode: str
    interests: tuple[str, ...]
    personalization_query: str


@dataclass(frozen=True)
class ContextBundle:
    intent: str
    profile: ChildProfile | None
    session: Mapping[str, Any] | None
    materials: Mapping[str, Any]
    open_items: tuple[Mapping[str, Any], ...]
    recent_projects: tuple[Mapping[str, Any], ...]
    personalization_query: str
    chunks: tuple[Mapping[str, Any], ...]
    token_count: int
    max_tokens: int
    truncated: bool

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _profile(member: Member | None) -> ChildProfile | None:
    if member is None:
        return None
    interests = tuple(member.interests)
    personalization = " ".join(
        part
        for part in (
            *interests,
            member.age_band,
            member.mode,
            "rainforest LEGO",
        )
        if part
    )
    return ChildProfile(
        member_id=member.id,
        nickname=member.nickname,
        avatar=member.avatar,
        age_band=member.age_band,
        mode=member.mode,
        interests=interests,
        personalization_query=personalization,
    )


def _session_context(session_number: int | None) -> Mapping[str, Any] | None:
    if session_number is None:
        return None
    detail = session_detail(session_number)
    if detail is None:
        return None
    slides = detail.get("slides") or []
    builds = detail.get("builds") or []
    return {
        "number": detail.get("number"),
        "session_id": detail.get("session_id"),
        "title": detail.get("title"),
        "outcomes": list(detail.get("outcomes") or []),
        "slide_titles": [
            str(slide.get("title") or "")
            for slide in slides
            if isinstance(slide, dict) and slide.get("title")
        ],
        "build_titles": [
            str(build.get("title") or "")
            for build in builds
            if isinstance(build, dict) and build.get("title")
        ],
    }


def _materials_context(inventory: InventorySnapshot) -> Mapping[str, Any]:
    totals: dict[str, int] = {}
    tier_counts: dict[str, int] = {}
    for tier, values in inventory.tiers.items():
        tier_counts[tier] = sum(int(quantity) for quantity in values.values())
        for part_id, quantity in values.items():
            totals[part_id] = totals.get(part_id, 0) + int(quantity)
    top_parts = sorted(
        totals.items(), key=lambda item: (-item[1], item[0])
    )[:20]
    return {
        "snapshot_id": inventory.snapshot_id,
        "source": inventory.source,
        "tier_counts": tier_counts,
        "top_parts": [
            {"part_id": part_id, "quantity": quantity}
            for part_id, quantity in top_parts
        ],
    }


def _owned_items(
    items: Sequence[Mapping[str, Any]],
    member_id: str | None,
) -> tuple[Mapping[str, Any], ...]:
    if member_id is None:
        return ()
    owned: list[Mapping[str, Any]] = []
    for item in items:
        if str(item.get("member_id") or "") != member_id:
            continue
        owned.append(dict(item))
    return tuple(owned)


def _cap_chunk_text(text: str) -> str:
    value = " ".join(str(text).split())
    if count_tokens(value) <= MAX_CHUNK_TOKENS:
        return value
    # Leave room for the ellipsis, then cut once with the tokenizer instead of
    # re-counting every word (long chunks made that quadratic).
    capped = truncate_tokens(value, MAX_CHUNK_TOKENS - 2)
    return capped.rstrip(" ,.;:") + "…"


def _chunk_rows(hits: Sequence[RetrievalHit]) -> tuple[Mapping[str, Any], ...]:
    rows: list[Mapping[str, Any]] = []
    seen: set[str] = set()
    for hit in hits:
        if hit.chunk_id in seen:
            continue
        seen.add(hit.chunk_id)
        metadata = hit.metadata or {}
        rows.append(
            {
                "chunk_id": hit.chunk_id,
                "score": round(float(hit.score), 4),
                "doc_id": metadata.get("doc_id"),
                "title": metadata.get("title"),
                "session": metadata.get("session"),
                "page": metadata.get("page"),
                "slide": metadata.get("slide"),
                "text": _cap_chunk_text(hit.text),
            }
        )
        if len(rows) >= MAX_CHUNKS:
            break
    return tuple(rows)


def _retrieved_chunks(
    *,
    index: Index | None,
    message: str,
    personalization_query: str,
    session_number: int | None,
    age_band: str | None,
    retrieval_hits: Sequence[RetrievalHit],
) -> tuple[Mapping[str, Any], ...]:
    if retrieval_hits:
        return _chunk_rows(retrieval_hits)
    if index is None:
        return ()
    filters = IndexFilters(
        session=session_number,
        visibility="kid",
        approved=True,
        age_band=age_band,
    )
    main_hits = retrieve(
        index,
        message,
        filters=filters,
        final_limit=8,
    )
    profile_hits = retrieve(
        index,
        personalization_query,
        filters=filters,
        final_limit=4,
    )
    return _chunk_rows((*main_hits, *profile_hits))


def render_context(bundle: ContextBundle) -> str:
    """Render the bundle as the stable text block used in prompts."""
    rows: list[str] = []
    profile = bundle.profile
    rows.append("PROFILE")
    if profile is None:
        rows.append("No active member profile (visitor session).")
    else:
        rows.extend(
            [
                f"member_id: {profile.member_id}",
                f"nickname: {profile.nickname}",
                f"avatar: {profile.avatar}",
                f"age_band: {profile.age_band}",
                f"mode: {profile.mode}",
                f"interests: {', '.join(profile.interests) or 'none'}",
            ]
        )
    rows.append("")
    rows.append("SESSION")
    rows.append(
        json.dumps(bundle.session, ensure_ascii=False, sort_keys=True)
        if bundle.session is not None
        else "No session selected."
    )
    rows.append("")
    rows.append("MATERIALS")
    rows.append(json.dumps(bundle.materials, ensure_ascii=False, sort_keys=True))
    rows.append("")
    rows.append("OPEN ITEMS")
    rows.append(
        json.dumps(list(bundle.open_items), ensure_ascii=False, sort_keys=True)
        if bundle.open_items
        else "None."
    )
    rows.append("")
    rows.append("RECENT PROJECTS")
    rows.append(
        json.dumps(
            list(bundle.recent_projects), ensure_ascii=False, sort_keys=True
        )
        if bundle.recent_projects
        else "None."
    )
    rows.append("")
    rows.append("RETRIEVED CONTEXT")
    if not bundle.chunks:
        rows.append("No retrieved chunks.")
    else:
        for chunk in bundle.chunks:
            rows.append(
                f"[{chunk['chunk_id']}] {chunk['text']}"
            )
    return "\n".join(rows).strip()


def _shrink_base(
    bundle: ContextBundle, max_tokens: int
) -> tuple[ContextBundle, bool]:
    """Drop the least important context until the non-chunk base fits."""
    base = replace(
        bundle,
        chunks=(),
        token_count=0,
        max_tokens=max_tokens,
        truncated=False,
    )
    dropped = False

    def fits(candidate: ContextBundle) -> bool:
        return count_tokens(render_context(candidate)) <= max_tokens

    if fits(base):
        return base, dropped

    # Session and material summaries are compact, so this is the rare path.
    # Drop in order of least personal relevance.
    for candidate in (
        replace(base, session=None),
        replace(base, session=None, recent_projects=()),
        replace(base, session=None, recent_projects=(), open_items=()),
        replace(
            base,
            session=None,
            recent_projects=(),
            open_items=(),
            materials={
                key: value
                for key, value in base.materials.items()
                if key != "top_parts"
            },
        ),
        replace(
            base,
            session=None,
            recent_projects=(),
            open_items=(),
            materials={},
        ),
        replace(
            base,
            profile=None,
            session=None,
            recent_projects=(),
            open_items=(),
            materials={},
        ),
    ):
        base = candidate
        dropped = True
        if fits(base):
            break
    return base, dropped


def _fit_budget(
    bundle: ContextBundle,
    chunks: Sequence[Mapping[str, Any]],
    max_tokens: int,
) -> ContextBundle:
    base, dropped = _shrink_base(bundle, max_tokens)
    kept: list[Mapping[str, Any]] = []
    for chunk in chunks:
        candidate = replace(base, chunks=tuple([*kept, chunk]))
        if count_tokens(render_context(candidate)) > max_tokens:
            break
        kept.append(chunk)
    final_chunks = tuple(kept)
    final = replace(
        base,
        chunks=final_chunks,
        token_count=count_tokens(
            render_context(replace(base, chunks=final_chunks))
        ),
        truncated=dropped or len(kept) < len(chunks),
    )
    return final


def build_context(
    *,
    message: str,
    intent: str,
    member: Member | None,
    team_id: str,
    session_number: int | None = None,
    inventory: InventorySnapshot | None = None,
    open_items: Sequence[Mapping[str, Any]] = (),
    recent_projects: Sequence[Mapping[str, Any]] = (),
    retrieval_hits: Sequence[RetrievalHit] = (),
    index: Index | None = None,
    max_tokens: int = MAX_CONTEXT_TOKENS,
) -> ContextBundle:
    """Build one child-scoped context bundle within the token budget."""
    if member is not None and member.team_id != team_id:
        raise ValueError("member does not belong to the active team")
    profile = _profile(member)
    session = _session_context(session_number)
    materials = _materials_context(
        inventory or inventory_from_availability()
    )
    active_id = member.id if member is not None else None
    owned_open = _owned_items(open_items, active_id)
    owned_projects = _owned_items(recent_projects, active_id)
    personalization = (
        profile.personalization_query
        if profile is not None
        else "rainforest LEGO club"
    )
    chunks = _retrieved_chunks(
        index=index,
        message=message,
        personalization_query=personalization,
        session_number=session_number,
        age_band=member.age_band if member is not None else None,
        retrieval_hits=retrieval_hits,
    )
    bundle = ContextBundle(
        intent=intent,
        profile=profile,
        session=session,
        materials=materials,
        open_items=owned_open,
        recent_projects=owned_projects,
        personalization_query=personalization,
        chunks=chunks,
        token_count=0,
        max_tokens=max_tokens,
        truncated=False,
    )
    return _fit_budget(bundle, chunks, max_tokens)
