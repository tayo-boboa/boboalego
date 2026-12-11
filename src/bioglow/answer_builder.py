"""Bounded-inference answers grounded in encoded units, chunks, and part links.

The builder never invents a fact. Structured questions resolve to exact unit
IDs; free-text questions resolve to encoded candidates at the 0.45 and 0.8
confidence thresholds. Coach answers keep citations; child answers hide them
but keep the internal record.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any, cast

from bioglow.human_verify_clearance import REVIEW_STATE, RIGHTS_STATUS
from bioglow.retrieval import Index, IndexFilters
from bioglow.session_outline import (
    OutlineBundle,
    _activity_relations,
    _group_key,
    _group_name,
    _part_label,
    _required_and_related,
    load_bundle,
)

ROOT = Path(__file__).resolve().parents[2]
RAW_STEPS = (
    ROOT / "data" / "raw" / "build-text-1" / "steps.json",
    ROOT / "data" / "raw" / "build-text-2" / "steps.json",
)
PART_CANDIDATES = ROOT / "data" / "ontology" / "part-image-candidates.json"
PART_SUBSTITUTIONS = ROOT / "data" / "ontology" / "part-substitutions.json"
SUPPLEMENT_PARTS = ROOT / "data" / "ontology" / "supplement-build-parts.json"
SUPPLEMENT_CHUNKS = ROOT / "data" / "chunks" / "supplement-corpus.jsonl"
CHUNKS_DIR = ROOT / "data" / "chunks"
ANSWER_THRESHOLD = 0.80
CANDIDATE_THRESHOLD = 0.45
MAX_CLAIM_TEXT = 360
PART_LIST_PATTERN = re.compile(
    r"(?:\b(?:what|which|list|show|give)\b[^?]{0,60}\b(?:parts?|pieces?)\b)"
    r"|(?:\b(?:parts?|pieces?)\s+(?:needed|required|list)\b)"
    r"|(?:\bneed(?:s|ed)?\b[^?]{0,30}\b(?:parts?|pieces?)\b)",
    re.I,
)

STOPWORDS = frozenset(
    {
        "the",
        "a",
        "an",
        "and",
        "or",
        "of",
        "to",
        "for",
        "with",
        "your",
        "you",
        "in",
        "on",
        "at",
        "is",
        "are",
        "be",
        "this",
        "that",
        "it",
        "as",
        "by",
        "from",
        "into",
        "their",
        "they",
        "them",
        "can",
        "will",
        "what",
        "how",
        "which",
        "when",
        "where",
        "who",
        "why",
        "not",
        "all",
        "each",
        "use",
        "using",
        "used",
        "does",
        "do",
        "did",
        "asks",
        "ask",
        "tell",
        "show",
        "shows",
        "please",
        "about",
        "there",
        "here",
    }
)
INTENT_WORDS = frozenset(
    {
        "session",
        "sessions",
        "activity",
        "activities",
        "challenge",
        "step",
        "steps",
        "build",
        "builds",
        "building",
        "make",
        "makes",
        "construct",
        "assemble",
        "image",
        "images",
        "visual",
        "visuals",
        "picture",
        "pictures",
        "diagram",
        "diagrams",
        "photo",
        "photos",
        "part",
        "parts",
        "piece",
        "pieces",
        "element",
        "elements",
        "brick",
        "bricks",
        "outcome",
        "outcomes",
        "goal",
        "goals",
        "objective",
        "objectives",
        "job",
        "jobs",
        "career",
        "careers",
        "scientist",
        "scientists",
        "biologist",
        "related",
        "base",
        "model",
        "supplement",
        "supplements",
        "corpus",
        "optional",
        "extra",
    }
)

SYNONYMS = {
    "attached": "attach",
    "attaches": "attach",
    "attaching": "attach",
    "bricks": "brick",
    "pieces": "piece",
    "elements": "element",
    "parts": "part",
    "steps": "step",
    "activities": "activity",
    "outcomes": "outcome",
    "images": "image",
    "visuals": "visual",
    "pictures": "picture",
    "diagrams": "diagram",
    "jobs": "job",
    "careers": "career",
    "scientists": "scientist",
    "builds": "build",
}


def _normalise_token(word: str) -> str:
    word = SYNONYMS.get(word, word)
    if word.endswith("ied") and len(word) > 4:
        return f"{word[:-3]}y"
    if word.endswith("ing") and len(word) > 5:
        return word[:-3]
    if word.endswith("ed") and len(word) > 4:
        return word[:-2]
    if word.endswith("es") and len(word) > 4:
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


@dataclass(frozen=True)
class Claim:
    text: str
    citations: tuple[str, ...]
    claim_type: str = "source_stated"
    review_state: str | None = None
    rights_status: str | None = None
    supplemental: bool = False
    session_id: str | None = None
    cross_session: bool = False
    coach_only: bool = False
    child_safe: bool = False


@dataclass(frozen=True)
class Candidate:
    label: str
    citations: tuple[str, ...]
    confidence: float
    supplemental: bool = False
    coach_only: bool = False
    session_id: str | None = None
    cross_session: bool = False


@dataclass(frozen=True)
class AnswerResult:
    query: str
    audience: str
    status: str
    confidence: float
    claims: tuple[Claim, ...]
    candidates: tuple[Candidate, ...]
    nearest_units: tuple[Candidate, ...]
    coach_text: str
    child_text: str
    internal_record: dict[str, Any]


@dataclass(frozen=True)
class QueryIntent:
    session_number: int | None
    activity_number: int | None
    challenge_number: int | None
    step: tuple[int, str | None] | None
    wants_parts: bool
    wants_visual: bool
    wants_build: bool
    wants_outcomes: bool
    wants_jobs: bool
    wants_related: bool
    wants_supplement: bool
    wants_substitution: bool


@dataclass(frozen=True)
class AnswerBundle:
    outline: OutlineBundle
    raw_steps: dict[str, dict[str, Any]]
    part_occurrences: dict[str, tuple[dict[str, Any], ...]]
    supplement_chunks: tuple[dict[str, Any], ...]
    substitutions: dict[str, Any] | None = None
    supplement_parts: dict[str, Any] | None = None


def tokens(text: str) -> set[str]:
    return {
        _normalise_token(word)
        for word in re.findall(r"[a-z0-9]+", str(text).lower())
        if len(word) >= 3 and word not in STOPWORDS
    }


def query_tokens(query: str) -> set[str]:
    return tokens(query) - INTENT_WORDS


def _first_int(pattern: str, text: str) -> int | None:
    match = re.search(pattern, text, re.IGNORECASE)
    return int(match.group(1)) if match else None


def _step_spec(text: str) -> tuple[int, str | None] | None:
    match = re.search(r"\bstep\s+(\d{1,2})(?:\.(\d{1,2}))?\b", text, re.IGNORECASE)
    if match is None:
        return None
    return int(match.group(1)), match.group(2)


def parse_intent(query: str) -> QueryIntent:
    lowered = query.lower()
    return QueryIntent(
        session_number=_first_int(r"\bsession\s*(\d{1,2})\b", lowered),
        activity_number=_first_int(r"\bactivity\s*(\d{1,2})\b", lowered),
        challenge_number=_first_int(r"\bchallenge\s*(\d{1,2})\b", lowered),
        step=_step_spec(lowered),
        wants_parts=bool(
            re.search(r"\b(part|parts|piece|pieces|element|elements|bricks?)\b", lowered)
        ),
        wants_visual=bool(
            re.search(
                r"\b(image|images|visual|visuals|picture|pictures|diagram|diagrams|photo|photos)\b",
                lowered,
            )
        ),
        wants_build=bool(
            re.search(r"\b(build|builds|make|makes|construct|assemble)\b", lowered)
        ),
        wants_outcomes=bool(
            re.search(r"\b(outcome|outcomes|goal|goals|objective|objectives)\b", lowered)
        ),
        wants_jobs=bool(
            re.search(r"\b(job|jobs|career|careers|scientist|scientists|biologist)\b", lowered)
        ),
        wants_related=bool(
            re.search(r"\b(base model|attach|attaches|related|reuse)\b", lowered)
        ),
        wants_supplement=bool(
            re.search(r"\b(supplement|supplements|corpus|optional|extra)\b", lowered)
        ),
        wants_substitution=bool(
            re.search(
                r"\b(substitut\w*|replace\w*|swap\w*|alternate\w*|instead of)\b",
                lowered,
            )
        ),
    )


def _load_raw_steps() -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for path in RAW_STEPS:
        if not path.is_file():
            continue
        for record in json.loads(path.read_text(encoding="utf-8")):
            records[str(record["record_id"])] = record
    return records


def _load_part_occurrences() -> dict[str, tuple[dict[str, Any], ...]]:
    if not PART_CANDIDATES.is_file():
        return {}
    data = json.loads(PART_CANDIDATES.read_text(encoding="utf-8"))
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for occurrence in data.get("occurrences", []):
        grouped[str(occurrence["step_id"])].append(occurrence)
    return {key: tuple(value) for key, value in grouped.items()}


def _load_supplement_chunks() -> tuple[dict[str, Any], ...]:
    if not SUPPLEMENT_CHUNKS.is_file():
        return ()
    return tuple(
        json.loads(line)
        for line in SUPPLEMENT_CHUNKS.read_text(encoding="utf-8").splitlines()
        if line.strip()
    )


def _load_substitutions() -> dict[str, Any] | None:
    if not PART_SUBSTITUTIONS.is_file():
        return None
    return cast(
        dict[str, Any],
        json.loads(PART_SUBSTITUTIONS.read_text(encoding="utf-8")),
    )


def _load_supplement_parts() -> dict[str, Any] | None:
    if not SUPPLEMENT_PARTS.is_file():
        return None
    return cast(
        dict[str, Any],
        json.loads(SUPPLEMENT_PARTS.read_text(encoding="utf-8")),
    )


def load_answer_bundle() -> AnswerBundle:
    return AnswerBundle(
        outline=load_bundle(),
        raw_steps=_load_raw_steps(),
        part_occurrences=_load_part_occurrences(),
        supplement_chunks=_load_supplement_chunks(),
        substitutions=_load_substitutions(),
        supplement_parts=_load_supplement_parts(),
    )


def _step_info(bundle: AnswerBundle, step_id: str) -> dict[str, Any]:
    for key in ("steps", "planned_steps"):
        info = (bundle.outline.build_map.get(key) or {}).get(step_id)
        if info:
            return cast(dict[str, Any], info)
    return {}


def _step_label(record: dict[str, Any] | None, step_id: str) -> str:
    if record:
        step = record.get("step")
        substep = record.get("substep")
        if step is not None and substep:
            return f"{step}.{substep}"
        if step is not None:
            return str(step)
    match = re.search(r"step(\d{1,2})(?:\.(\d{1,2}))?", step_id)
    if match:
        return match.group(1) + (f".{match.group(2)}" if match.group(2) else "")
    return step_id


def _step_text(record: dict[str, Any]) -> str:
    return str(record.get("ocr_text") or "").strip()


def _session_build_step_ids(bundle: AnswerBundle, session_id: str) -> list[str]:
    step_ids: list[str] = []
    for key in ("steps", "planned_steps"):
        for step_id, info in (bundle.outline.build_map.get(key) or {}).items():
            if info.get("session_id") == session_id:
                step_ids.append(step_id)
    return sorted(step_ids)


def _session_step_records(
    bundle: AnswerBundle, session_id: str
) -> list[tuple[str, dict[str, Any], dict[str, Any]]]:
    records: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    for step_id in _session_build_step_ids(bundle, session_id):
        record = bundle.raw_steps.get(step_id, {})
        records.append((step_id, record, _step_info(bundle, step_id)))
    return records


def _match_steps(
    bundle: AnswerBundle, session_id: str, query: str
) -> list[tuple[float, str]]:
    wanted = query_tokens(query)
    if not wanted:
        return []
    scored: list[tuple[float, str]] = []
    for step_id, record, _info in _session_step_records(bundle, session_id):
        text_tokens = tokens(_step_text(record))
        overlap = wanted & text_tokens
        if overlap:
            scored.append((len(overlap) / len(wanted), step_id))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return scored


def _nearest_units(
    bundle: AnswerBundle,
    query: str,
    *,
    requested_session: str | None,
    limit: int = 4,
) -> tuple[Candidate, ...]:
    wanted = query_tokens(query)
    if not wanted:
        return ()
    candidates: list[tuple[float, str, str | None, str]] = []
    for session_id, units in bundle.outline.units_by_session.items():
        for unit in units:
            text = " ".join(
                [
                    str(unit.title or ""),
                    unit.pedagogical_intent.what if unit.pedagogical_intent else "",
                    " ".join(str(task.get("text") or "") for task in unit.tasks),
                    str(unit.what_it_shows or ""),
                ]
            )
            overlap = wanted & tokens(text)
            if overlap:
                candidates.append(
                    (
                        len(overlap) / len(wanted),
                        unit.unit_id,
                        session_id,
                        str(unit.what_it_shows or unit.title or unit.unit_id),
                    )
                )
    for step_id, record, info in _session_step_records_all(bundle):
        overlap = wanted & tokens(_step_text(record))
        if overlap:
            candidates.append(
                (
                    len(overlap) / len(wanted),
                    step_id,
                    str(info.get("session_id") or ""),
                    _step_text(record)[:120],
                )
            )
    candidates.sort(key=lambda item: (-item[0], item[1]))
    nearest: list[Candidate] = []
    for score, unit_id, claim_session, label in candidates[:limit]:
        nearest.append(
            Candidate(
                label=f"{label} (`{unit_id}`)",
                citations=(unit_id,),
                confidence=round(min(score, 1.0), 3),
                session_id=claim_session,
                cross_session=bool(
                    requested_session
                    and claim_session
                    and claim_session != requested_session
                ),
            )
        )
    return tuple(nearest)


def _session_step_records_all(
    bundle: AnswerBundle,
) -> list[tuple[str, dict[str, Any], dict[str, Any]]]:
    records: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    for info_key in ("steps", "planned_steps"):
        for step_id, info in (bundle.outline.build_map.get(info_key) or {}).items():
            record = bundle.raw_steps.get(step_id, {})
            records.append((step_id, record, info))
    return records


def _claim(
    text: str,
    citations: tuple[str, ...],
    *,
    review_state: str | None = "source_stated",
    rights_status: str | None = "provided",
    supplemental: bool = False,
    session_id: str | None = None,
    requested_session: str | None = None,
    claim_type: str = "source_stated",
    child_safe: bool = False,
) -> Claim:
    coach_only = not child_safe and (
        review_state not in {"reviewed", "source_stated"}
        or rights_status not in {None, "provided"}
    )
    return Claim(
        text=" ".join(text.split())[:MAX_CLAIM_TEXT],
        citations=citations,
        claim_type=claim_type,
        review_state=review_state,
        rights_status=rights_status,
        supplemental=supplemental,
        session_id=session_id,
        cross_session=bool(
            session_id and requested_session and session_id != requested_session
        ),
        coach_only=coach_only,
        child_safe=child_safe,
    )


def _activity_by_number(
    bundle: AnswerBundle,
    session_id: str,
    number: int | None,
    *,
    challenge: bool = False,
) -> Any | None:
    units = sorted(
        (
            unit
            for unit in bundle.outline.units_by_session.get(session_id, ())
            if unit.unit_type == "activity"
            and (unit.activity_role == "challenge") == challenge
        ),
        key=lambda unit: (unit.sequence or 999, unit.unit_id),
    )
    if number is None:
        return units[0] if units else None
    if 1 <= number <= len(units):
        return units[number - 1]
    return None


def _outcome_claims(
    bundle: AnswerBundle, session_id: str
) -> tuple[Claim, ...]:
    session = bundle.outline.sessions[session_id]
    claims: list[Claim] = []
    for outcome_id in session.outcome_ids:
        outcome = bundle.outline.outcomes.get(outcome_id)
        if outcome is None:
            continue
        claims.append(
            _claim(
                f"{outcome.text}",
                (outcome_id, session_id),
                review_state=outcome.review_state,
                rights_status="provided",
                session_id=session_id,
                requested_session=session_id,
            )
        )
    return tuple(claims)


def _activity_task_claims(
    bundle: AnswerBundle, unit: Any, session_id: str
) -> tuple[Claim, ...]:
    claims: list[Claim] = []
    for index, task in enumerate(unit.tasks, start=1):
        task_id = str(task.get("task_id") or f"{unit.unit_id}#t{index:02d}")
        claims.append(
            _claim(
                str(task.get("text") or ""),
                (unit.unit_id, task_id),
                review_state=unit.review_state,
                rights_status=unit.rights_status,
                session_id=session_id,
                requested_session=session_id,
            )
        )
    return tuple(claims)


def _build_claims_for_steps(
    bundle: AnswerBundle,
    session_id: str,
    step_ids: list[str],
    *,
    requested_session: str | None,
) -> tuple[Claim, ...]:
    claims: list[Claim] = []
    for step_id in step_ids:
        record = bundle.raw_steps.get(step_id)
        info = _step_info(bundle, step_id)
        label = _step_label(record, step_id)
        text = _step_text(record) if record else "No step text is encoded."
        visual_ids = bundle.outline.visual_links.get(step_id, ())
        citations = (step_id, *visual_ids)
        claims.append(
            _claim(
                f"Step {label}: {text}",
                citations,
                review_state=str(info.get("review_state") or "reviewed"),
                rights_status="provided",
                session_id=str(info.get("session_id") or session_id),
                requested_session=requested_session,
                claim_type=str(info.get("claim_type") or "source_stated"),
            )
        )
    return tuple(claims)


def _related_group_claims(
    bundle: AnswerBundle,
    step_ids: list[str],
    *,
    activity_id: str,
    session_id: str,
) -> tuple[Claim, ...]:
    if not step_ids:
        return ()
    groups: dict[tuple[str, str], list[str]] = defaultdict(list)
    for step_id in step_ids:
        info = _step_info(bundle, step_id)
        groups[(_group_name(step_id, info), _group_key(step_id, info))].append(step_id)
    claims: list[Claim] = []
    for (name, _anchor), members in groups.items():
        first = members[0]
        info = _step_info(bundle, first)
        target_session = str(info.get("session_id") or session_id)
        claims.append(
            _claim(
                f"Related build — not required: {name} ({len(members)} steps).",
                (activity_id, first, members[-1]),
                review_state="reviewed",
                rights_status="provided",
                session_id=target_session,
                requested_session=session_id,
            )
        )
    return tuple(claims)


def _visual_claims_for_steps(
    bundle: AnswerBundle, step_ids: list[str], session_id: str
) -> tuple[Claim, ...]:
    claims: list[Claim] = []
    for step_id in step_ids:
        record = bundle.raw_steps.get(step_id)
        label = _step_label(record, step_id)
        visual_ids = bundle.outline.visual_links.get(step_id, ())
        if not visual_ids:
            claims.append(
                _claim(
                    f"Step {label} has no visual record yet.",
                    (step_id,),
                    review_state="needs_review",
                    rights_status="provided",
                    session_id=session_id,
                    requested_session=session_id,
                )
            )
            continue
        for visual_id in visual_ids:
            visual = bundle.outline.build_units.get(
                visual_id
            ) or bundle.outline.units_by_id.get(visual_id)
            review_state = (
                (visual.review_state if visual else None) or "needs_review"
            )
            rights_status = (
                (visual.rights_status if visual else None) or "provided"
            )
            sibling_steps = sorted(
                sibling
                for sibling, linked in bundle.outline.visual_links.items()
                if visual_id in linked
            )
            citations = tuple(
                dict.fromkeys((step_id, *sibling_steps, visual_id))
            )
            description = (
                visual.what_it_shows
                if visual is not None and visual.what_it_shows
                else f"Diagram unit for step {label}."
            )
            claims.append(
                _claim(
                    f"Step {label} visual: {description}",
                    citations,
                    review_state=review_state,
                    rights_status=rights_status,
                    session_id=session_id,
                    requested_session=session_id,
                )
            )
    return tuple(claims)


def _part_claims(
    bundle: AnswerBundle, step_ids: list[str], session_id: str
) -> tuple[Claim, ...]:
    claims: list[Claim] = []
    for step_id in step_ids:
        record = bundle.raw_steps.get(step_id)
        label = _step_label(record, step_id)
        parts = [
            value
            for part in (record or {}).get("parts") or []
            if (value := _part_label(part)) is not None
        ]
        occurrences = bundle.part_occurrences.get(step_id, ())
        element_ids = [
            str(candidate["element_id"])
            for occurrence in occurrences
            for candidate in occurrence.get("element_candidates") or []
        ]
        if not parts:
            claims.append(
                _claim(
                    f"No part labels are recorded for step {label}.",
                    (step_id,),
                    review_state="needs_review",
                    rights_status="provided",
                    session_id=session_id,
                    requested_session=session_id,
                )
            )
            continue
        citations = (step_id, *(str(item["occurrence_id"]) for item in occurrences))
        if element_ids:
            citations = (*citations, *sorted(set(element_ids)))
        claims.append(
            _claim(
                f"Step {label} uses: {', '.join(parts)}."
                + (
                    f" Part-image candidates: {', '.join(sorted(set(element_ids)))}."
                    if element_ids
                    else ""
                ),
                citations,
                review_state="needs_review",
                rights_status="provided",
                session_id=session_id,
                requested_session=session_id,
                claim_type="derived",
            )
        )
    return tuple(claims)


def _jobs_claims(bundle: AnswerBundle, session_id: str) -> tuple[Claim, ...]:
    claims: list[Claim] = []
    for unit in bundle.outline.units_by_session.get(session_id, ()):
        intent = unit.pedagogical_intent
        if intent is None:
            continue
        if "career" in intent.sequence_role.lower() or re.search(
            r"\b(scientist|biologist)\b", intent.what, re.IGNORECASE
        ):
            claims.append(
                _claim(
                    intent.what,
                    (unit.unit_id,),
                    review_state=unit.review_state,
                    rights_status=unit.rights_status,
                    session_id=session_id,
                    requested_session=session_id,
                )
            )
    return tuple(claims)


def _find_step_ids(
    bundle: AnswerBundle, session_id: str, step: tuple[int, str | None]
) -> list[str]:
    step_number, substep = step
    matches: list[str] = []
    for step_id, record, _info in _session_step_records(bundle, session_id):
        if record.get("step") != step_number:
            continue
        if substep is not None and str(record.get("substep")) != substep:
            continue
        matches.append(step_id)
    return matches


def _dimension_tokens(text: str) -> set[str]:
    return {
        f"{first}x{second}"
        for first, second in re.findall(
            r"(\d+)\s*[x×]\s*(\d+)", text.lower()
        )
    }


def _substitution_claims(
    bundle: AnswerBundle, query: str
) -> tuple[Claim, ...]:
    data = bundle.substitutions or {}
    cards = data.get("parts") or []
    lowered = query.lower()
    wanted = tokens(query)
    wanted_dimensions = _dimension_tokens(query)
    best: tuple[int, dict[str, Any]] | None = None
    for card in cards:
        part_id = str(card.get("part_id") or "")
        part_name = str(card.get("part_name") or "")
        score = 0
        if part_id and re.search(rf"\b{re.escape(part_id)}\b", lowered):
            score += 10
        if part_name and part_name.lower() in lowered:
            score += 5
        overlap = wanted & tokens(part_name)
        score += len(overlap)
        card_dimensions = _dimension_tokens(part_name)
        if wanted_dimensions and card_dimensions & wanted_dimensions:
            score += 2
        if score and (best is None or score > best[0]):
            best = (score, card)
    if best is None or best[0] < 3:
        return ()
    card = best[1]
    part_id = str(card.get("part_id"))
    part_name = str(card.get("part_name"))
    relation_labels = {
        "function_preserving": "same function",
        "function_approximating": "close function",
        "representation_only": "looks-like idea",
    }
    relation_order = {
        "function_preserving": 0,
        "function_approximating": 1,
        "representation_only": 2,
    }
    edges = sorted(
        card.get("substitutes") or [],
        key=lambda edge: (
            0 if edge.get("availability") == "in_curriculum" else 1,
            relation_order.get(str(edge.get("relation")), 9),
            str(edge.get("edge_id")),
        ),
    )
    curriculum_edges = [
        edge for edge in edges if edge.get("availability") == "in_curriculum"
    ][:3]
    replacement_edges = [
        edge for edge in edges if edge.get("availability") != "in_curriculum"
    ][: 3 if not curriculum_edges else 2]
    edges = [*curriculum_edges, *replacement_edges]
    if not edges:
        return ()
    citation = (f"part-card:{part_id}#substitutes",)
    claims: list[Claim] = []
    for edge in edges:
        label = str(edge.get("to_label") or "").rstrip(".")
        relation = relation_labels.get(str(edge.get("relation")), "part idea")
        if edge.get("availability") == "in_curriculum":
            quantities = edge.get("curriculum_quantities") or {}
            available = []
            for source, quantity in quantities.items():
                if quantity:
                    source_label = (
                        "main build"
                        if source == "main_inventory"
                        else source
                    )
                    available.append(f"{source_label}: {quantity}")
            source_text = ", ".join(available) or "in the curriculum"
            text = (
                f"Use {label} from the curriculum first "
                f"({source_text}). It can replace {part_id} "
                f"({relation})."
            )
            claim_type = "part_suggestion"
        else:
            text = (
                f"If you don't have a curriculum part, try {label} as a "
                f"replacement for {part_id} ({relation})."
            )
            claim_type = "replacement_part"
        claims.append(
            _claim(
                text,
                citation,
                review_state=REVIEW_STATE,
                rights_status=RIGHTS_STATUS,
                supplemental=True,
                claim_type=claim_type,
                child_safe=True,
            )
        )
    claims.append(
        _claim(
            "Check with your coach before swapping parts. These are ideas, "
            "not automatic substitutions.",
            citation,
            review_state=REVIEW_STATE,
            rights_status=RIGHTS_STATUS,
            supplemental=True,
            claim_type="substitution_confirmation",
            child_safe=True,
        )
    )
    return tuple(claims)


def _part_list_claims(
    bundle: AnswerBundle, query: str
) -> tuple[Claim, ...]:
    data = bundle.supplement_parts or {}
    rows = data.get("rows") or []
    if not rows:
        return ()
    lowered = query.lower()
    names = sorted(
        {
            str(row.get("build_name") or "")
            for row in rows
            if row.get("build_name")
        },
        key=len,
        reverse=True,
    )
    matched_name = next(
        (name for name in names if name.lower() in lowered), None
    )
    matched_id = next(
        (
            str(row.get("build_id"))
            for row in rows
            if row.get("build_id")
            and re.search(
                rf"\b{re.escape(str(row.get('build_id')))}\b",
                lowered,
            )
        ),
        None,
    )
    if matched_name is None and matched_id is None:
        return ()
    build_rows = [
        row
        for row in rows
        if (matched_name and row.get("build_name") == matched_name)
        or (matched_id and row.get("build_id") == matched_id)
    ]
    if not build_rows:
        return ()
    indexed = list(enumerate(build_rows, start=1))

    page_match = re.search(r"\bpage\s+(\d+)\b", lowered)
    if page_match is not None:
        wanted_page = int(page_match.group(1))

        def _page_matches(value: Any) -> bool:
            text = str(value or "")
            span = re.match(r"^(\d+)(?:\s*[-–]\s*(\d+))?$", text)
            if span is None:
                return False
            start = int(span.group(1))
            end = int(span.group(2) or start)
            return start <= wanted_page <= end

        page_rows = [
            (index, row)
            for index, row in indexed
            if _page_matches(row.get("page"))
        ]
        if page_rows:
            indexed = page_rows

    confident = [
        (index, row)
        for index, row in indexed
        if row.get("confidence") in {"exact", "probable"}
    ]
    if confident:
        indexed = confident

    claims: list[Claim] = []
    for index, row in indexed[:4]:
        build_id = str(row.get("build_id") or matched_id or "")
        citation = f"{build_id}#part-{index:03d}"
        quantity = row.get("quantity")
        quantity_text = f"{quantity}x " if quantity else ""
        design_id = str(row.get("candidate_design_id") or "")
        name = str(row.get("candidate_name") or "")
        colour = str(row.get("candidate_colour") or "")
        if design_id and re.match(r"^\d+", design_id):
            detail = f"{design_id} {name}".strip()
            if colour and colour not in {"-", "unknown"}:
                detail = f"{detail} ({colour})"
        else:
            detail = "ask your coach to check the exact part"
        text = (
            f"{row.get('build_name')}: {quantity_text}"
            f"{row.get('visual_piece')} — {detail}."
        )
        claims.append(
            _claim(
                text,
                (citation,),
                review_state=REVIEW_STATE,
                rights_status=RIGHTS_STATUS,
                supplemental=True,
                claim_type="part_candidate",
                child_safe=True,
            )
        )
    return tuple(claims)


def _child_visible(text: str) -> str:
    text = re.sub(r"`[^`]+`", "", str(text))
    text = re.sub(r"\bReview:\s*[^;\n]*;?", "", text)
    text = re.sub(r"\brights:\s*[^;\n]*;?", "", text)
    text = re.sub(r"\bcoach-only\b", "", text)
    text = text.replace("Supplement: ", "")
    return " ".join(text.split())


@cache
def _chunk_text(chunk_id: str) -> str:
    """Return the full stored text for a locator chunk ID.

    The ontology's ``pedagogical_intent.what`` is capped at 200 characters,
    which can cut a vocabulary definition mid-word. The chunk files keep the
    full source text, so prefer that for answer claims.
    """
    doc_id = chunk_id.split("#", 1)[0]
    path = CHUNKS_DIR / f"{doc_id}.jsonl"
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        if str(record.get("chunk_id") or "") == chunk_id:
            return str(record.get("text") or "")
    return ""


def _generic_claims(
    bundle: AnswerBundle,
    query: str,
    *,
    session_id: str | None,
    audience: str,
    include_supplements: bool,
    index: Index | None,
) -> tuple[tuple[Claim, ...], tuple[Candidate, ...], float]:
    wanted = query_tokens(query)
    scored: list[
        tuple[float, str, str, str, str | None, bool, str, str, str]
    ] = []
    if index is not None:
        filters = IndexFilters(approved=True)
        hits = index.hybrid_search(query, filters=filters, final_limit=16, max_per_doc=3)
        for hit in hits:
            metadata = hit.metadata
            hit_session = str(metadata.get("session_id") or "") or None
            if session_id and hit_session and hit_session != session_id:
                continue
            supplemental = bool(
                metadata.get("supplemental")
                or metadata.get("source_kind") == "supplemental"
                or metadata.get("authority_role") == "supplemental"
            )
            visibility = str(metadata.get("visibility") or "")
            review = str(metadata.get("review_state") or "")
            rights = str(metadata.get("rights_status") or "")
            if audience == "child" and (
                visibility not in {"kid", "public"}
                or review not in {"reviewed", "source_stated"}
                or rights not in {"provided"}
            ):
                continue
            if supplemental and not include_supplements:
                continue
            text_tokens = tokens(hit.text)
            overlap = wanted & text_tokens
            confidence = len(overlap) / len(wanted) if wanted else 0.0
            full_text = str(
                hit.text or metadata.get("title") or hit.chunk_id
            )
            label = full_text[:160]
            if audience == "child":
                full_text = _child_visible(full_text)
                label = _child_visible(label)[:160]
            else:
                if supplemental:
                    full_text = f"Supplement: {full_text}"
                label = (
                    f"{'Supplement: ' if supplemental else ''}{label}"[:160]
                )
            scored.append(
                (
                    confidence,
                    hit.chunk_id,
                    label,
                    str(metadata.get("unit_id") or hit.chunk_id),
                    str(metadata.get("session_id") or "") or None,
                    supplemental,
                    review,
                    rights,
                    full_text,
                )
            )
    else:
        for unit_session, units in bundle.outline.units_by_session.items():
            if session_id and unit_session != session_id:
                continue
            for unit in units:
                locator = unit.locator.get("chunk_id")
                chunk_text = _chunk_text(str(locator)) if locator else ""
                what = (
                    unit.pedagogical_intent.what
                    if unit.pedagogical_intent
                    else ""
                )
                text = " ".join(
                    [
                        str(unit.title or ""),
                        chunk_text or what,
                        " ".join(
                            str(task.get("text") or "")
                            for task in unit.tasks
                        ),
                        str(unit.what_it_shows or ""),
                    ]
                )
                overlap = wanted & tokens(text)
                if not overlap:
                    continue
                scored.append(
                    (
                        len(overlap) / len(wanted),
                        unit.unit_id,
                        text[:200],
                        unit.unit_id,
                        unit_session,
                        False,
                        str(unit.review_state or ""),
                        str(unit.rights_status or ""),
                        text,
                    )
                )
    scored.sort(key=lambda item: (item[5], -item[0], item[1]))
    claims: list[Claim] = []
    candidates: list[Candidate] = []
    top = max((item[0] for item in scored), default=0.0)
    if top < CANDIDATE_THRESHOLD:
        return (), (), 0.0
    for (
        confidence,
        chunk_id,
        label,
        unit_id,
        claim_session,
        supplemental,
        review,
        rights,
        claim_text,
    ) in scored:
        if confidence < CANDIDATE_THRESHOLD:
            continue
        citations = tuple(dict.fromkeys((chunk_id, unit_id)))
        coach_only = (
            review not in {"reviewed", "source_stated"}
            or rights not in {"provided", ""}
        )
        candidate = Candidate(
            label=label,
            citations=citations,
            confidence=round(confidence, 3),
            supplemental=supplemental,
            coach_only=coach_only,
            session_id=claim_session,
            cross_session=bool(session_id and claim_session and claim_session != session_id),
        )
        candidates.append(candidate)
        if top >= ANSWER_THRESHOLD and confidence >= ANSWER_THRESHOLD - 0.05:
            claims.append(
                _claim(
                    claim_text,
                    citations,
                    review_state=review or "source_stated",
                    rights_status=rights or "provided",
                    supplemental=supplemental,
                    session_id=claim_session,
                    requested_session=session_id,
                )
            )
    return tuple(claims), tuple(candidates), round(top, 3)


def _refusal(
    bundle: AnswerBundle,
    query: str,
    *,
    audience: str,
    session_id: str | None,
    intent: QueryIntent,
) -> AnswerResult:
    nearest = _nearest_units(bundle, query, requested_session=session_id)
    result = AnswerResult(
        query=query,
        audience=audience,
        status="refused",
        confidence=0.0,
        claims=(),
        candidates=(),
        nearest_units=nearest,
        coach_text="",
        child_text="Not in the sources.",
        internal_record={},
    )
    return _finalize(result)


def _finalize(result: AnswerResult) -> AnswerResult:
    if result.status == "answered":
        coach = "Answer\n\n" + "\n".join(
            f"- {claim.text} [" + ", ".join(f"`{item}`" for item in claim.citations) + "]"
            for claim in result.claims
        )
        child_claims = [claim for claim in result.claims if not claim.coach_only]
        if child_claims:
            child = "\n".join(
                "- " + _child_visible(claim.text)
                for claim in child_claims
            )
        else:
            child = "Not in the sources for this audience."
    elif result.status == "candidates":
        coach = "Multiple encoded candidates match. Choose one:\n\n" + "\n".join(
            f"{index}. {candidate.label} — confidence {candidate.confidence:.2f} ["
            + ", ".join(f"`{item}`" for item in candidate.citations)
            + "]"
            for index, candidate in enumerate(result.candidates, start=1)
        )
        child_candidates = [
            candidate for candidate in result.candidates if not candidate.coach_only
        ]
        child = (
            "\n".join(
                f"{index}. {_child_visible(candidate.label)}"
                for index, candidate in enumerate(child_candidates, start=1)
            )
            if child_candidates
            else "Not in the sources for this audience."
        )
    else:
        coach = "Not in the sources."
        if result.nearest_units:
            coach += "\n\nNearest units:\n" + "\n".join(
                f"- {candidate.label}"
                + (" (cross-session)" if candidate.cross_session else "")
                for candidate in result.nearest_units
            )
        child = "Not in the sources."
    internal = {
        "query": result.query,
        "audience": result.audience,
        "status": result.status,
        "confidence": result.confidence,
        "claims": [
            {
                "text": claim.text,
                "citations": list(claim.citations),
                "claim_type": claim.claim_type,
                "review_state": claim.review_state,
                "rights_status": claim.rights_status,
                "supplemental": claim.supplemental,
                "session_id": claim.session_id,
                "cross_session": claim.cross_session,
                "coach_only": claim.coach_only,
                "child_safe": claim.child_safe,
            }
            for claim in result.claims
        ],
        "candidates": [
            {
                "label": candidate.label,
                "citations": list(candidate.citations),
                "confidence": candidate.confidence,
                "supplemental": candidate.supplemental,
                "coach_only": candidate.coach_only,
                "session_id": candidate.session_id,
                "cross_session": candidate.cross_session,
            }
            for candidate in result.candidates
        ],
        "nearest_units": [
            {
                "label": candidate.label,
                "citations": list(candidate.citations),
                "confidence": candidate.confidence,
                "session_id": candidate.session_id,
                "cross_session": candidate.cross_session,
            }
            for candidate in result.nearest_units
        ],
    }
    return AnswerResult(
        query=result.query,
        audience=result.audience,
        status=result.status,
        confidence=result.confidence,
        claims=result.claims,
        candidates=result.candidates,
        nearest_units=result.nearest_units,
        coach_text=coach,
        child_text=child,
        internal_record=internal,
    )


def answer_question(
    query: str,
    *,
    audience: str = "coach",
    session_number: int | None = None,
    index: Index | None = None,
    include_supplements: bool = False,
    bundle: AnswerBundle | None = None,
) -> AnswerResult:
    """Answer only from encoded evidence, or refuse with nearest units."""
    if audience not in {"coach", "child"}:
        raise ValueError("audience must be 'coach' or 'child'")
    active = bundle or load_answer_bundle()
    intent = parse_intent(query)
    resolved_session = (
        f"session-{session_number or intent.session_number}"
        if (session_number or intent.session_number)
        else None
    )
    if resolved_session is not None and resolved_session not in active.outline.sessions:
        return _refusal(
            active,
            query,
            audience=audience,
            session_id=resolved_session,
            intent=intent,
        )

    if intent.wants_substitution:
        substitution_claims = _substitution_claims(active, query)
        if substitution_claims:
            return _finalize(
                AnswerResult(
                    query=query,
                    audience=audience,
                    status="answered",
                    confidence=0.9,
                    claims=substitution_claims,
                    candidates=(),
                    nearest_units=(),
                    coach_text="",
                    child_text="",
                    internal_record={},
                )
            )

    if intent.wants_parts and PART_LIST_PATTERN.search(query):
        part_claims = _part_list_claims(active, query)
        if part_claims:
            return _finalize(
                AnswerResult(
                    query=query,
                    audience=audience,
                    status="answered",
                    confidence=0.9,
                    claims=part_claims,
                    candidates=(),
                    nearest_units=(),
                    coach_text="",
                    child_text="",
                    internal_record={},
                )
            )

    claims: tuple[Claim, ...] = ()
    confidence = 0.0
    if resolved_session and intent.wants_outcomes:
        claims = _outcome_claims(active, resolved_session)
        confidence = 0.95
    elif resolved_session and intent.wants_jobs:
        claims = _jobs_claims(active, resolved_session)
        confidence = 0.9
    elif resolved_session and (intent.activity_number or intent.challenge_number):
        unit = _activity_by_number(
            active,
            resolved_session,
            intent.challenge_number or intent.activity_number,
            challenge=bool(intent.challenge_number),
        )
        if unit is not None:
            if intent.wants_parts:
                required, _related = _required_and_related(
                    unit, _activity_relations(active.outline).get(unit.unit_id)
                )
                claims = _part_claims(active, required, resolved_session)
                confidence = 0.9
            elif intent.wants_visual:
                required, _related = _required_and_related(
                    unit, _activity_relations(active.outline).get(unit.unit_id)
                )
                claims = _visual_claims_for_steps(active, required, resolved_session)
                confidence = 0.9
            elif intent.wants_related:
                _required, related = _required_and_related(
                    unit, _activity_relations(active.outline).get(unit.unit_id)
                )
                claims = _related_group_claims(
                    active, related, activity_id=unit.unit_id, session_id=resolved_session
                )
                confidence = 0.9
            elif intent.wants_build:
                required, _related = _required_and_related(
                    unit, _activity_relations(active.outline).get(unit.unit_id)
                )
                if required:
                    claims = _build_claims_for_steps(
                        active, resolved_session, required, requested_session=resolved_session
                    )
                    confidence = 0.95
                else:
                    _required, related = _required_and_related(
                        unit, _activity_relations(active.outline).get(unit.unit_id)
                    )
                    if related:
                        claims = (
                            _claim(
                                "No required build is encoded for this activity.",
                                (unit.unit_id,),
                                review_state=unit.review_state,
                                rights_status=unit.rights_status,
                                session_id=resolved_session,
                                requested_session=resolved_session,
                            ),
                            *_related_group_claims(
                                active,
                                related,
                                activity_id=unit.unit_id,
                                session_id=resolved_session,
                            ),
                        )
                    else:
                        claims = (
                            _claim(
                                "No required build is encoded for this activity.",
                                (unit.unit_id,),
                                review_state=unit.review_state,
                                rights_status=unit.rights_status,
                                session_id=resolved_session,
                                requested_session=resolved_session,
                            ),
                        )
                    confidence = 0.85
            else:
                claims = _activity_task_claims(active, unit, resolved_session)
                confidence = 0.9
    elif resolved_session and intent.wants_related:
        relations = _activity_relations(active.outline)
        related_all: list[str] = []
        related_activity_id = resolved_session
        activities = [
            unit
            for unit in active.outline.units_by_session.get(resolved_session, ())
            if unit.unit_type == "activity"
            and unit.activity_role != "challenge"
        ]
        for unit in activities:
            _required, related = _required_and_related(unit, relations.get(unit.unit_id))
            if related:
                related_all = related
                related_activity_id = unit.unit_id
                break
        claims = _related_group_claims(
            active,
            list(dict.fromkeys(related_all)),
            activity_id=related_activity_id,
            session_id=resolved_session,
        )
        confidence = 0.9
    elif resolved_session and intent.step is not None:
        step_ids = _find_step_ids(active, resolved_session, intent.step)
        if step_ids:
            claims = (
                _part_claims(active, step_ids, resolved_session)
                if intent.wants_parts
                else _visual_claims_for_steps(active, step_ids, resolved_session)
                if intent.wants_visual
                else _build_claims_for_steps(
                    active, resolved_session, step_ids, requested_session=resolved_session
                )
            )
            confidence = 0.9
    elif resolved_session and intent.wants_visual:
        matched = _match_steps(active, resolved_session, query)
        if matched and matched[0][0] >= ANSWER_THRESHOLD:
            step_ids = [step_id for score, step_id in matched if score >= ANSWER_THRESHOLD - 0.05]
            claims = _visual_claims_for_steps(active, step_ids, resolved_session)
            confidence = matched[0][0]
        elif matched and matched[0][0] >= CANDIDATE_THRESHOLD:
            candidates = tuple(
                Candidate(
                    label=f"Step {_step_label(active.raw_steps.get(step_id), step_id)}",
                    citations=(step_id, *active.outline.visual_links.get(step_id, ())),
                    confidence=round(score, 3),
                    session_id=resolved_session,
                )
                for score, step_id in matched
                if score >= CANDIDATE_THRESHOLD
            )
            return _finalize(
                AnswerResult(
                    query=query,
                    audience=audience,
                    status="candidates",
                    confidence=matched[0][0],
                    claims=(),
                    candidates=candidates,
                    nearest_units=(),
                    coach_text="",
                    child_text="",
                    internal_record={},
                )
            )
    elif resolved_session and intent.wants_build:
        matched = _match_steps(active, resolved_session, query)
        if matched and matched[0][0] >= ANSWER_THRESHOLD:
            step_ids = [step_id for score, step_id in matched if score >= ANSWER_THRESHOLD - 0.05]
            claims = _build_claims_for_steps(
                active, resolved_session, step_ids, requested_session=resolved_session
            )
            confidence = matched[0][0]
        elif matched and matched[0][0] >= CANDIDATE_THRESHOLD:
            candidates = tuple(
                Candidate(
                    label=f"Step {_step_label(active.raw_steps.get(step_id), step_id)}",
                    citations=(step_id,),
                    confidence=round(score, 3),
                    session_id=resolved_session,
                )
                for score, step_id in matched
                if score >= CANDIDATE_THRESHOLD
            )
            return _finalize(
                AnswerResult(
                    query=query,
                    audience=audience,
                    status="candidates",
                    confidence=matched[0][0],
                    claims=(),
                    candidates=candidates,
                    nearest_units=(),
                    coach_text="",
                    child_text="",
                    internal_record={},
                )
            )

    if not claims:
        generic_claims, candidates, generic_confidence = _generic_claims(
            active,
            query,
            session_id=resolved_session,
            audience=audience,
            include_supplements=include_supplements or intent.wants_supplement,
            index=index,
        )
        if generic_claims:
            claims = generic_claims
            confidence = generic_confidence
        elif candidates:
            return _finalize(
                AnswerResult(
                    query=query,
                    audience=audience,
                    status="candidates",
                    confidence=generic_confidence,
                    claims=(),
                    candidates=candidates,
                    nearest_units=(),
                    coach_text="",
                    child_text="",
                    internal_record={},
                )
            )

    if claims:
        return _finalize(
            AnswerResult(
                query=query,
                audience=audience,
                status="answered",
                confidence=round(confidence, 3),
                claims=claims,
                candidates=(),
                nearest_units=(),
                coach_text="",
                child_text="",
                internal_record={},
            )
        )
    return _refusal(
        active,
        query,
        audience=audience,
        session_id=resolved_session,
        intent=intent,
    )
