"""Deterministic projection of approved selection rationales into build steps.

The projection keeps every original build-step field and appends a stable,
source-located rationale block plus metadata to the chunk that already
represents the step. Retrieval therefore finds the reason through the existing
build-step unit; ranking is untouched.

Only claims the consumer layer would surface are projected. Rationales withheld
by :func:`explain_part_selection` never reach the text or the metadata.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .registry import (
    FunctionClaimRecord,
    PartOccurrence,
    PartSelectionExplanation,
    PartSelectionRationale,
    VocabularyRegistry,
    explain_part_selection,
)

JsonObject = dict[str, Any]

_EVIDENCE_ORDER = (
    "source_id",
    "doc_id",
    "source_hash",
    "page",
    "step",
    "chunk_id",
    "span",
    "locator",
    "bbox",
)


def _format_evidence(evidence: Mapping[str, Any]) -> str:
    parts: list[str] = []
    for key in _EVIDENCE_ORDER:
        value = evidence.get(key)
        if value is None or value == "":
            continue
        if key == "span":
            parts.append(f'span="{value}"')
        else:
            parts.append(f"{key}={value}")
    return "; ".join(parts)


def _rationale_block(
    rationale: PartSelectionRationale,
    function_claim: FunctionClaimRecord | None,
    session_ids: tuple[str, ...],
) -> str:
    lines = [
        f"Selection rationale ({rationale.rationale_id}): {rationale.rationale_text}"
    ]
    if rationale.goal:
        lines.append(f"Selection goal: {rationale.goal}")
    if function_claim is not None:
        lines.append(
            f"Selection function: {function_claim.role} "
            f"({function_claim.claim_id})"
        )
    lines.append(f"Selection evidence: {_format_evidence(rationale.evidence)}")
    for outcome_id in rationale.outcome_ids:
        lines.append(f"Selection outcome: {outcome_id}")
    if rationale.no_direct_outcome:
        lines.append("Selection outcome: none (no direct outcome)")
    for session_id in session_ids:
        lines.append(f"Used in session: {session_id}")
    return "\n".join(lines)


def _dedupe(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            ordered.append(value)
    return ordered


def _explanations_for_occurrences(
    registry: VocabularyRegistry,
    occurrences: Iterable[PartOccurrence],
) -> tuple[PartSelectionExplanation, ...]:
    ordered = sorted(occurrences, key=lambda occurrence: occurrence.occurrence_id)
    return tuple(
        explain_part_selection(registry, occurrence.occurrence_id)
        for occurrence in ordered
    )


def _projection_metadata(
    explanations: tuple[PartSelectionExplanation, ...],
) -> JsonObject:
    rationale_ids: list[str] = []
    function_claim_ids: list[str] = []
    outcome_ids: list[str] = []
    session_ids: list[str] = []
    review_states: list[str] = []
    evidence_locators: list[JsonObject] = []

    for explanation in explanations:
        approved_function_ids = {
            claim.claim_id for claim in explanation.function_claims
        }
        for rationale in explanation.rationales:
            rationale_ids.append(rationale.rationale_id)
            outcome_ids.extend(rationale.outcome_ids)
            review_states.append(rationale.review_state)
            evidence_locators.append(dict(rationale.evidence))
            if rationale.function_claim_id in approved_function_ids:
                function_claim_ids.append(rationale.function_claim_id)
        session_ids.extend(explanation.session_ids)

    return {
        "selection_rationale_ids": _dedupe(rationale_ids),
        "selection_function_claim_ids": _dedupe(function_claim_ids),
        "selection_outcome_ids": _dedupe(outcome_ids),
        "selection_session_ids": _dedupe(session_ids),
        "selection_review_states": _dedupe(review_states),
        "selection_evidence_locators": evidence_locators,
    }


def project_selection_rationales(
    registry: VocabularyRegistry,
    chunks: Iterable[Mapping[str, Any]],
) -> list[JsonObject]:
    """Return chunks with approved rationale text and metadata appended.

    Chunks whose step has no approved rationale are returned unchanged. The
    input order, IDs, source fields, and existing text are preserved.
    """
    projected: list[JsonObject] = []
    occurrences_by_step: dict[str, list[PartOccurrence]] = {}
    for occurrence in registry.occurrences:
        if occurrence.step is not None:
            occurrences_by_step.setdefault(occurrence.step, []).append(occurrence)

    for chunk in chunks:
        record = dict(chunk)
        step_id = str(record.get("chunk_id", ""))
        explanations = _explanations_for_occurrences(
            registry, occurrences_by_step.get(step_id, [])
        )
        blocks: list[str] = []
        for explanation in explanations:
            approved_function_ids = {
                claim.claim_id for claim in explanation.function_claims
            }
            for rationale in explanation.rationales:
                function_claim = (
                    registry.function_claim_by_id.get(rationale.function_claim_id)
                    if rationale.function_claim_id in approved_function_ids
                    else None
                )
                blocks.append(
                    _rationale_block(
                        rationale, function_claim, explanation.session_ids
                    )
                )
        if not blocks:
            projected.append(record)
            continue
        base_text = str(record.get("text", ""))
        record["text"] = f"{base_text}\n\n" + "\n\n".join(blocks)
        record.update(_projection_metadata(explanations))
        projected.append(record)
    return projected
