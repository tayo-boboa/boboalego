"""Separate, evidence-bearing crosswalk register for complementary units."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from bioglow.coach_archive_annotations import CoachArchiveAnnotationBatch
from bioglow.content_ontology import (
    APPROVAL_STATES,
    REVIEW_STATES,
    ContentOntology,
    JsonObject,
)

SCHEMA_VERSION = "1.0"
CROSSWALK_REGISTER_ID = "complementary-crosswalks"
CLAIM_TYPES = frozenset({"source_stated", "reviewed", "derived", "unverified"})


class CrosswalkError(ValueError):
    """Raised when a crosswalk register fails validation."""


@dataclass(frozen=True)
class CrosswalkEvidence:
    source_id: str
    snapshot_id: str | None
    locator: JsonObject
    quote_or_paraphrase: str
    review_state: str


@dataclass(frozen=True)
class Crosswalk:
    crosswalk_id: str
    unit_id: str
    session_id: str | None
    outcome_ids: tuple[str, ...]
    claim_type: str
    review_state: str
    approval_state: str
    no_direct_outcome: bool
    no_direct_outcome_rationale: str | None
    evidence: CrosswalkEvidence


@dataclass(frozen=True)
class CrosswalkRegister:
    schema_version: str
    crosswalk_register_id: str
    content_ontology_schema_version: str
    semantic_units_annotation_id: str
    crosswalks: tuple[Crosswalk, ...]
    summary: dict[str, Any]


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _optional_str(value: Any) -> str | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return str(value)


def _summary(crosswalks: tuple[Crosswalk, ...]) -> dict[str, Any]:
    return {
        "crosswalk_count": len(crosswalks),
        "approved_crosswalks": sum(
            1 for crosswalk in crosswalks if crosswalk.approval_state == "approved"
        ),
        "needs_review_crosswalks": sum(
            1 for crosswalk in crosswalks if crosswalk.review_state == "needs_review"
        ),
        "no_direct_outcome_crosswalks": sum(
            1 for crosswalk in crosswalks if crosswalk.no_direct_outcome
        ),
        "units_with_crosswalks": len(
            {crosswalk.unit_id for crosswalk in crosswalks}
        ),
    }


def load_crosswalks(
    path: Path,
    ontology: ContentOntology,
    semantic_units: CoachArchiveAnnotationBatch,
) -> CrosswalkRegister:
    """Load and validate a crosswalk register against ontology and units."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise CrosswalkError("Crosswalk register must contain an object.")
    problems: list[str] = []
    if str(raw.get("schema_version", "")) != SCHEMA_VERSION:
        problems.append("crosswalk register requires schema_version 1.0")
    if str(raw.get("crosswalk_register_id", "")) != CROSSWALK_REGISTER_ID:
        problems.append("unexpected crosswalk_register_id")
    if str(raw.get("content_ontology_schema_version", "")) != ontology.schema_version:
        problems.append("content ontology version does not match")
    if (
        str(raw.get("semantic_units_annotation_id", ""))
        != semantic_units.annotation_id
    ):
        problems.append("semantic-unit annotation id does not match")

    units_by_id = {unit.unit_id: unit for unit in semantic_units.units}
    sessions_by_id = {
        session.session_id: session for session in ontology.sessions
    }
    outcomes_by_id = {
        outcome.outcome_id: outcome for outcome in ontology.outcomes
    }
    crosswalks: list[Crosswalk] = []
    seen: set[str] = set()
    for item in _list(raw.get("crosswalks")):
        record = _dict(item)
        crosswalk_id = str(record.get("crosswalk_id", ""))
        unit_id = str(record.get("unit_id", ""))
        if not crosswalk_id:
            problems.append("crosswalk: missing crosswalk_id")
        if crosswalk_id in seen:
            problems.append(f"duplicate crosswalk_id {crosswalk_id!r}")
        seen.add(crosswalk_id)
        unit = units_by_id.get(unit_id)
        if unit is None:
            problems.append(
                f"crosswalk {crosswalk_id!r}: unknown unit_id {unit_id!r}"
            )
            continue
        session_id = _optional_str(record.get("session_id"))
        if session_id is not None and session_id not in sessions_by_id:
            problems.append(
                f"crosswalk {crosswalk_id!r}: unknown session_id {session_id!r}"
            )
        outcome_ids = tuple(
            str(value) for value in _list(record.get("outcome_ids"))
        )
        for outcome_id in outcome_ids:
            if outcome_id not in outcomes_by_id:
                problems.append(
                    f"crosswalk {crosswalk_id!r}: unknown outcome_id "
                    f"{outcome_id!r}"
                )
        no_direct = bool(record.get("no_direct_outcome", False))
        rationale = _optional_str(record.get("no_direct_outcome_rationale"))
        if no_direct:
            if outcome_ids:
                problems.append(
                    f"crosswalk {crosswalk_id!r}: no-direct-outcome must not "
                    "list outcome_ids"
                )
            if not rationale:
                problems.append(
                    f"crosswalk {crosswalk_id!r}: no-direct-outcome requires "
                    "a rationale"
                )
        elif not outcome_ids and session_id is None:
            problems.append(
                f"crosswalk {crosswalk_id!r}: requires a session or outcome link"
            )
        claim_type = str(record.get("claim_type", ""))
        if claim_type not in CLAIM_TYPES:
            problems.append(
                f"crosswalk {crosswalk_id!r}: invalid claim_type {claim_type!r}"
            )
        review_state = str(record.get("review_state", ""))
        if review_state not in REVIEW_STATES:
            problems.append(
                f"crosswalk {crosswalk_id!r}: invalid review_state "
                f"{review_state!r}"
            )
        approval_state = str(record.get("approval_state", ""))
        if approval_state not in APPROVAL_STATES:
            problems.append(
                f"crosswalk {crosswalk_id!r}: invalid approval_state "
                f"{approval_state!r}"
            )
        evidence = _dict(record.get("evidence"))
        evidence_source_id = str(evidence.get("source_id", ""))
        if not evidence_source_id:
            problems.append(
                f"crosswalk {crosswalk_id!r}: missing evidence source_id"
            )
        elif evidence_source_id != unit.source_id:
            problems.append(
                f"crosswalk {crosswalk_id!r}: evidence source does not match "
                "unit source"
            )
        snapshot_id = _optional_str(evidence.get("snapshot_id"))
        if (
            snapshot_id is not None
            and unit.snapshot_id is not None
            and snapshot_id != unit.snapshot_id
        ):
            problems.append(
                f"crosswalk {crosswalk_id!r}: snapshot does not match unit"
            )
        locator = _dict(evidence.get("locator"))
        if not locator:
            problems.append(
                f"crosswalk {crosswalk_id!r}: missing evidence locator"
            )
        quote = str(evidence.get("quote_or_paraphrase", ""))
        if not quote.strip():
            problems.append(
                f"crosswalk {crosswalk_id!r}: missing evidence quote"
            )
        evidence_review = str(evidence.get("review_state", ""))
        if evidence_review not in REVIEW_STATES:
            problems.append(
                f"crosswalk {crosswalk_id!r}: invalid evidence review_state "
                f"{evidence_review!r}"
            )
        if approval_state == "approved":
            if review_state != "reviewed":
                problems.append(
                    f"crosswalk {crosswalk_id!r}: approved crosswalk requires "
                    "reviewed review_state"
                )
            if evidence_review != "reviewed":
                problems.append(
                    f"crosswalk {crosswalk_id!r}: approved crosswalk requires "
                    "reviewed evidence"
                )
            if unit.approval_state != "approved":
                problems.append(
                    f"crosswalk {crosswalk_id!r}: approved crosswalk requires "
                    "an approved unit"
                )
        crosswalks.append(
            Crosswalk(
                crosswalk_id=crosswalk_id,
                unit_id=unit_id,
                session_id=session_id,
                outcome_ids=outcome_ids,
                claim_type=claim_type,
                review_state=review_state,
                approval_state=approval_state,
                no_direct_outcome=no_direct,
                no_direct_outcome_rationale=rationale,
                evidence=CrosswalkEvidence(
                    source_id=evidence_source_id,
                    snapshot_id=snapshot_id,
                    locator=locator,
                    quote_or_paraphrase=quote,
                    review_state=evidence_review,
                ),
            )
        )
    if problems:
        raise CrosswalkError("; ".join(problems))
    crosswalks_tuple = tuple(
        sorted(crosswalks, key=lambda crosswalk: crosswalk.crosswalk_id)
    )
    return CrosswalkRegister(
        schema_version=SCHEMA_VERSION,
        crosswalk_register_id=CROSSWALK_REGISTER_ID,
        content_ontology_schema_version=ontology.schema_version,
        semantic_units_annotation_id=semantic_units.annotation_id,
        crosswalks=crosswalks_tuple,
        summary=_summary(crosswalks_tuple),
    )


def crosswalks_to_dict(register: CrosswalkRegister) -> dict[str, Any]:
    return asdict(register)


def write_crosswalks(register: CrosswalkRegister, path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(
            crosswalks_to_dict(register),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
