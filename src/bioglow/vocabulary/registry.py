"""Project-scoped part vocabulary and semantic-profile registry."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

JsonObject = dict[str, Any]


@dataclass(frozen=True)
class PartElement:
    asset_id: str
    element_id: str
    project_id: str
    quantity: int
    inventory_page: int
    image: str
    native_px: tuple[int, int]
    bbox_pt: tuple[float, float, float, float]
    source_hash: str
    concept_id: str | None
    category: str | None
    colour: str | None
    dimensions: str | None
    geometry: JsonObject
    limitations: tuple[str, ...]
    aliases: tuple[str, ...]
    description: JsonObject
    review_state: str
    provenance: JsonObject
    claims: dict[str, SemanticClaim]


@dataclass(frozen=True)
class PartConcept:
    concept_id: str
    source_concept_id: str
    category: str | None
    colour: str | None
    dimensions: str | None
    books: tuple[int, ...]
    aliases: tuple[str, ...]
    description: JsonObject
    definition: str | None
    geometry: JsonObject
    limitations: tuple[str, ...]
    affordance_rule: str | None
    review_state: str
    provenance: JsonObject
    claims: dict[str, SemanticClaim]


@dataclass(frozen=True)
class PartOccurrence:
    occurrence_id: str
    project_id: str
    sub_build_id: str | None
    step: str | None
    substep: str | None
    concept_id: str | None
    quantity: int
    attributes: JsonObject
    review_state: str
    provenance: JsonObject


@dataclass(frozen=True)
class SemanticClaim:
    claim_type: str
    review_state: str
    provenance: JsonObject
    rule_id: str | None = None


@dataclass(frozen=True)
class AffordanceRule:
    rule_id: str
    category: str
    affords: tuple[str, ...]
    roles: tuple[str, ...]
    limitations: tuple[str, ...]
    required_reviewed_attributes: tuple[str, ...]
    rationale: str
    review_state: str


@dataclass(frozen=True)
class CapabilityClaim:
    capability: str
    rule_id: str
    claim_type: str
    review_state: str
    limitations: tuple[str, ...]
    evidence: JsonObject


@dataclass(frozen=True)
class FunctionClaimRecord:
    claim_id: str
    occurrence_id: str
    role: str
    goal: str | None
    step: str | None
    claim_type: str
    review_state: str
    evidence: JsonObject


@dataclass(frozen=True)
class StepSessionLink:
    step_id: str
    session_id: str
    claim_type: str
    review_state: str
    evidence: JsonObject


@dataclass(frozen=True)
class PartSelectionRationale:
    rationale_id: str
    occurrence_id: str
    step_id: str
    goal: str | None
    rationale_text: str
    basis_claim_ids: tuple[str, ...]
    function_claim_id: str | None
    outcome_ids: tuple[str, ...]
    no_direct_outcome: bool
    no_direct_outcome_rationale: str | None
    claim_type: str
    review_state: str
    evidence: JsonObject


@dataclass(frozen=True)
class ReviewItem:
    subject_id: str
    field: str
    state: str
    reason: str


@dataclass(frozen=True)
class SuppressedClaim:
    """A claim withheld from child-facing use, with the reason it was withheld."""

    kind: str
    claim_id: str
    claim_type: str
    review_state: str
    reason: str


@dataclass(frozen=True)
class PartSelectionExplanation:
    """Approved selection reasons for one occurrence plus inherited session use."""

    occurrence_id: str
    step_id: str | None
    concept_id: str | None
    state: str
    rationales: tuple[PartSelectionRationale, ...]
    function_claims: tuple[FunctionClaimRecord, ...]
    session_ids: tuple[str, ...]
    suppressed: tuple[SuppressedClaim, ...]


@dataclass(frozen=True)
class ElementProfile:
    element: PartElement
    concept: PartConcept | None
    asset_id: str
    category: str | None
    colour: str | None
    dimensions: str | None
    geometry: JsonObject
    limitations: tuple[str, ...]
    description: JsonObject
    aliases: tuple[str, ...]
    capabilities: tuple[CapabilityClaim, ...]
    claims: dict[str, SemanticClaim]
    unknowns: tuple[str, ...]
    review_items: tuple[ReviewItem, ...]


@dataclass(frozen=True)
class VocabularyRegistry:
    schema_version: str
    source_hash: str
    parts: tuple[PartElement, ...]
    concepts: tuple[PartConcept, ...]
    occurrences: tuple[PartOccurrence, ...]
    rules: tuple[AffordanceRule, ...]
    function_claims: tuple[FunctionClaimRecord, ...]
    selection_rationales: tuple[PartSelectionRationale, ...]
    step_sessions: tuple[StepSessionLink, ...]
    counts: dict[str, int]
    sources: JsonObject

    @property
    def part_by_id(self) -> dict[str, PartElement]:
        return {part.element_id: part for part in self.parts}

    @property
    def concept_by_id(self) -> dict[str, PartConcept]:
        return {concept.concept_id: concept for concept in self.concepts}

    @property
    def occurrence_by_id(self) -> dict[str, PartOccurrence]:
        return {
            occurrence.occurrence_id: occurrence for occurrence in self.occurrences
        }

    @property
    def rule_by_id(self) -> dict[str, AffordanceRule]:
        return {rule.rule_id: rule for rule in self.rules}

    @property
    def function_claim_by_id(self) -> dict[str, FunctionClaimRecord]:
        return {claim.claim_id: claim for claim in self.function_claims}

    @property
    def rationale_by_id(self) -> dict[str, PartSelectionRationale]:
        return {
            rationale.rationale_id: rationale
            for rationale in self.selection_rationales
        }

    def session_ids_for_step(self, step_id: str) -> tuple[str, ...]:
        return tuple(
            link.session_id
            for link in self.step_sessions
            if link.step_id == step_id
        )

    def session_ids_for_occurrence(self, occurrence_id: str) -> tuple[str, ...]:
        occurrence = self.occurrence_by_id.get(occurrence_id)
        if occurrence is None or occurrence.step is None:
            return ()
        return self.session_ids_for_step(occurrence.step)


def _require(raw: JsonObject, key: str, context: str) -> Any:
    if key not in raw:
        raise ValueError(f"{context} is missing required field {key!r}.")
    return raw[key]


def _require_str(raw: JsonObject, key: str, context: str) -> str:
    value = _require(raw, key, context)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{context} field {key!r} must be a non-empty string.")
    return value


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _as_str_list(value: Any) -> tuple[str, ...]:
    return tuple(str(item) for item in _as_list(value))


def _as_int(value: Any, default: int = 0) -> int:
    return int(value) if isinstance(value, (int, float)) else default


def _text_concept_key(item: JsonObject, base_id: str) -> str:
    """Give type-only source concepts a stable colour/dimension-qualified key."""
    if base_id.count(":") >= 2:
        return base_id
    colour = item.get("colour") or "unknown"
    dimensions = item.get("dimensions") or "unknown"
    return f"{base_id}:{colour}:{dimensions}"


_RATIONALE_CLAIM_TYPES = {"source_stated", "reviewed", "derived", "unverified"}
_REVIEW_STATES = {
    "source_stated",
    "extracted",
    "reviewed",
    "needs_review",
    "unresolved",
    "unknown",
    "uncategorized",
}
_EVIDENCE_SOURCE_KEYS = ("source_id", "doc_id", "source_hash")
_EVIDENCE_LOCATOR_KEYS = ("page", "step", "chunk_id", "span", "locator", "bbox")
_CHILD_FACING_CLAIM_TYPES = {"source_stated", "reviewed"}
_CHILD_FACING_REVIEW_STATES = {"source_stated", "reviewed"}


def _child_facing_suppression_reason(
    claim_type: str,
    review_state: str,
) -> str | None:
    """Return None when a claim may be surfaced, else a short reason it may not."""
    if claim_type == "derived":
        if review_state == "reviewed":
            return None
        return "derived claim requires reviewed inputs"
    if claim_type not in _CHILD_FACING_CLAIM_TYPES:
        return f"claim_type {claim_type!r} is not child-facing"
    if review_state not in _CHILD_FACING_REVIEW_STATES:
        return f"review_state {review_state!r} is not child-facing"
    return None


def _optional_str(value: Any) -> str | None:
    return str(value) if value is not None else None


def _is_populated(value: Any) -> bool:
    return value is not None and value != "" and value != {} and value != [] and value != ()


def _require_id_list(value: Any, field: str, context: str) -> tuple[str, ...]:
    ids = _as_str_list(value)
    if any(not item.strip() for item in ids):
        raise ValueError(f"{context} {field} must not contain blank entries.")
    if len(set(ids)) != len(ids):
        raise ValueError(f"{context} has duplicate {field}.")
    return ids


def _require_claim_type(raw: JsonObject, context: str) -> str:
    claim_type = str(raw.get("claim_type", "unverified"))
    if claim_type not in _RATIONALE_CLAIM_TYPES:
        raise ValueError(
            f"{context} has unsupported claim_type {claim_type!r}; expected one of "
            f"{sorted(_RATIONALE_CLAIM_TYPES)}."
        )
    return claim_type


def _require_review_state(raw: JsonObject, context: str) -> str:
    review_state = str(raw.get("review_state", "needs_review"))
    if review_state not in _REVIEW_STATES:
        raise ValueError(
            f"{context} has unsupported review_state {review_state!r}; expected one of "
            f"{sorted(_REVIEW_STATES)}."
        )
    return review_state


def _require_evidence(raw: JsonObject, context: str) -> JsonObject:
    evidence = raw.get("evidence")
    if not isinstance(evidence, dict) or not evidence:
        raise ValueError(f"{context} is missing required evidence object.")
    if not any(evidence.get(key) for key in _EVIDENCE_SOURCE_KEYS):
        raise ValueError(
            f"{context} evidence must identify a source via one of "
            f"{list(_EVIDENCE_SOURCE_KEYS)}."
        )
    if not any(evidence.get(key) for key in _EVIDENCE_LOCATOR_KEYS):
        raise ValueError(
            f"{context} evidence must include a locator via one of "
            f"{list(_EVIDENCE_LOCATOR_KEYS)}."
        )
    return dict(evidence)


def _build_basis_claim_ids(
    raw_text_concepts: list[Any],
    raw_supplements: list[Any],
    raw_parts: list[Any],
    raw_occurrences: list[Any],
) -> set[str]:
    """Enumerate the attribute, capability, and role claims a rationale may cite."""
    ids: set[str] = set()
    for item in raw_text_concepts:
        if not isinstance(item, dict):
            continue
        source_id = item.get("concept_id")
        if not isinstance(source_id, str) or not source_id:
            continue
        concept_id = _text_concept_key(item, source_id)
        for field in _CONCEPT_CLAIM_FIELDS:
            if _is_populated(item.get(field)):
                ids.add(f"concept:{concept_id}:{field}")
        for capability in _as_list(item.get("derived_capabilities")):
            ids.add(f"concept:{concept_id}:capability:{capability}")
        for role in _as_list(item.get("derived_roles")):
            ids.add(f"concept:{concept_id}:role:{role}")
    for item in raw_supplements:
        if not isinstance(item, dict):
            continue
        supplement_concept_id = item.get("concept_id")
        if not isinstance(supplement_concept_id, str) or not supplement_concept_id:
            continue
        for field in _CONCEPT_CLAIM_FIELDS:
            if _is_populated(item.get(field)):
                ids.add(f"concept:{supplement_concept_id}:{field}")
        for capability in _as_list(item.get("capabilities")):
            ids.add(f"concept:{supplement_concept_id}:capability:{capability}")
        for role in _as_list(item.get("roles")):
            ids.add(f"concept:{supplement_concept_id}:role:{role}")
    for item in raw_parts:
        if not isinstance(item, dict):
            continue
        element_id = item.get("element_id")
        if not isinstance(element_id, str) or not element_id:
            continue
        for field in _ELEMENT_CLAIM_FIELDS:
            if _is_populated(item.get(field)):
                ids.add(f"element:{element_id}:{field}")
        for capability in _as_list(item.get("capabilities")):
            ids.add(f"element:{element_id}:capability:{capability}")
        for role in _as_list(item.get("functional_roles")):
            ids.add(f"element:{element_id}:role:{role}")
    for item in raw_occurrences:
        if not isinstance(item, dict):
            continue
        occurrence_id = item.get("occurrence_id")
        if not isinstance(occurrence_id, str) or not occurrence_id:
            continue
        attributes = item.get("attributes")
        if isinstance(attributes, dict):
            for key in attributes:
                ids.add(f"occurrence:{occurrence_id}:attribute:{key}")
    return ids


def _load_function_claims(
    raw_claims: list[Any],
    occurrence_by_id: dict[str, PartOccurrence],
) -> tuple[FunctionClaimRecord, ...]:
    claims: list[FunctionClaimRecord] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_claims):
        if not isinstance(item, dict):
            raise ValueError(f"Function claim #{index} must be an object.")
        claim_id = _require_str(item, "claim_id", f"Function claim #{index}")
        context = f"Function claim {claim_id!r}"
        if claim_id in seen:
            raise ValueError(f"Duplicate function claim_id {claim_id!r}.")
        seen.add(claim_id)
        occurrence_id = _require_str(item, "occurrence_id", context)
        occurrence = occurrence_by_id.get(occurrence_id)
        if occurrence is None:
            raise ValueError(
                f"{context} references unknown occurrence_id {occurrence_id!r}."
            )
        step = _optional_str(item.get("step"))
        if (
            step is not None
            and occurrence.step is not None
            and step != occurrence.step
        ):
            raise ValueError(
                f"{context} step {step!r} does not match occurrence "
                f"{occurrence_id!r} step {occurrence.step!r}."
            )
        claims.append(
            FunctionClaimRecord(
                claim_id=claim_id,
                occurrence_id=occurrence_id,
                role=_require_str(item, "role", context),
                goal=_optional_str(item.get("goal")),
                step=step,
                claim_type=_require_claim_type(item, context),
                review_state=_require_review_state(item, context),
                evidence=_require_evidence(item, context),
            )
        )
    return tuple(claims)


def _load_selection_rationales(
    raw_rationales: list[Any],
    occurrence_by_id: dict[str, PartOccurrence],
    known_basis_claim_ids: set[str],
    function_claims_by_id: dict[str, FunctionClaimRecord],
) -> tuple[PartSelectionRationale, ...]:
    rationales: list[PartSelectionRationale] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_rationales):
        if not isinstance(item, dict):
            raise ValueError(f"Selection rationale #{index} must be an object.")
        rationale_id = _require_str(item, "rationale_id", f"Selection rationale #{index}")
        context = f"Selection rationale {rationale_id!r}"
        if rationale_id in seen:
            raise ValueError(f"Duplicate rationale_id {rationale_id!r}.")
        seen.add(rationale_id)

        occurrence_id = _require_str(item, "occurrence_id", context)
        occurrence = occurrence_by_id.get(occurrence_id)
        if occurrence is None:
            raise ValueError(
                f"{context} references unknown occurrence_id {occurrence_id!r}."
            )
        step_id = _require_str(item, "step_id", context)
        if occurrence.step is None:
            raise ValueError(
                f"{context} occurrence has no step: {occurrence_id!r}."
            )
        if occurrence.step != step_id:
            raise ValueError(
                f"{context} step_id {step_id!r} does not match occurrence "
                f"{occurrence_id!r} step {occurrence.step!r}."
            )

        rationale_text = _require_str(item, "rationale_text", context)
        goal = _optional_str(item.get("goal"))
        basis_claim_ids = _require_id_list(
            item.get("basis_claim_ids"), "basis_claim_ids", context
        )
        for claim_id in basis_claim_ids:
            if claim_id not in known_basis_claim_ids:
                raise ValueError(
                    f"{context} references unknown basis_claim_id {claim_id!r}."
                )
        function_claim_id = _optional_str(item.get("function_claim_id"))
        if function_claim_id is not None:
            if not function_claim_id.strip():
                raise ValueError(f"{context} function_claim_id must not be blank.")
            function_claim = function_claims_by_id.get(function_claim_id)
            if function_claim is None:
                raise ValueError(
                    f"{context} references unknown function_claim_id "
                    f"{function_claim_id!r}."
                )
            if function_claim.occurrence_id != occurrence_id:
                raise ValueError(
                    f"{context} function_claim_id {function_claim_id!r} does not "
                    f"match rationale occurrence {occurrence_id!r}."
                )
        outcome_ids = _require_id_list(item.get("outcome_ids"), "outcome_ids", context)
        no_direct_outcome = bool(item.get("no_direct_outcome", not outcome_ids))
        no_direct_outcome_rationale = _optional_str(
            item.get("no_direct_outcome_rationale")
        )
        if no_direct_outcome:
            if outcome_ids:
                raise ValueError(
                    f"{context} sets no_direct_outcome but also lists outcome_ids."
                )
            if not no_direct_outcome_rationale:
                raise ValueError(
                    f"{context} sets no_direct_outcome without "
                    "no_direct_outcome_rationale."
                )
        elif not outcome_ids:
            raise ValueError(
                f"{context} must list outcome_ids or set no_direct_outcome."
            )

        rationales.append(
            PartSelectionRationale(
                rationale_id=rationale_id,
                occurrence_id=occurrence_id,
                step_id=step_id,
                goal=goal,
                rationale_text=rationale_text,
                basis_claim_ids=basis_claim_ids,
                function_claim_id=function_claim_id,
                outcome_ids=outcome_ids,
                no_direct_outcome=no_direct_outcome,
                no_direct_outcome_rationale=no_direct_outcome_rationale,
                claim_type=_require_claim_type(item, context),
                review_state=_require_review_state(item, context),
                evidence=_require_evidence(item, context),
            )
        )
    return tuple(rationales)


def _load_step_sessions(
    raw_links: list[Any],
    known_step_ids: set[str],
) -> tuple[StepSessionLink, ...]:
    links: list[StepSessionLink] = []
    seen: set[tuple[str, str]] = set()
    for index, item in enumerate(raw_links):
        if not isinstance(item, dict):
            raise ValueError(f"Step-session link #{index} must be an object.")
        step_id = _require_str(item, "step_id", f"Step-session link #{index}")
        session_id = _require_str(item, "session_id", f"Step-session link #{index}")
        context = f"Step-session link {step_id!r} -> {session_id!r}"
        if step_id not in known_step_ids:
            raise ValueError(
                f"{context} references unknown step_id {step_id!r}."
            )
        key = (step_id, session_id)
        if key in seen:
            raise ValueError(f"Duplicate step-session link {step_id!r} -> {session_id!r}.")
        seen.add(key)
        links.append(
            StepSessionLink(
                step_id=step_id,
                session_id=session_id,
                claim_type=_require_claim_type(item, context),
                review_state=_require_review_state(item, context),
                evidence=_require_evidence(item, context),
            )
        )
    return tuple(links)


_CONCEPT_CLAIM_FIELDS = (
    "concept_id",
    "category",
    "colour",
    "dimensions",
    "books",
    "aliases",
    "description",
    "definition",
    "geometry",
    "limitations",
    "affordance_rule",
)
_ELEMENT_CLAIM_FIELDS = (
    "asset_id",
    "element_id",
    "project_id",
    "quantity",
    "inventory_page",
    "image",
    "native_px",
    "bbox_pt",
    "source_hash",
    "concept_id",
    "category",
    "colour",
    "dimensions",
    "geometry",
    "limitations",
    "aliases",
    "description",
)


def _resolve_concept_reference(
    raw_concept_id: Any,
    concepts_by_id: dict[str, PartConcept],
    subject: str,
) -> str | None:
    if raw_concept_id is None:
        return None
    concept_id = str(raw_concept_id)
    if concept_id in concepts_by_id:
        return concept_id
    matches = [
        concept
        for concept in concepts_by_id.values()
        if concept.source_concept_id == concept_id
    ]
    if len(matches) == 1:
        return matches[0].concept_id
    if len(matches) > 1:
        raise ValueError(
            f"{subject} references ambiguous source concept_id {concept_id!r}; "
            "use a registry concept key."
        )
    raise ValueError(f"{subject} references unknown concept_id {concept_id!r}.")


def _load_claims(
    item: JsonObject,
    fields: tuple[str, ...],
    *,
    review_state: str,
    provenance: JsonObject,
    claim_type: str,
) -> dict[str, SemanticClaim]:
    claims: dict[str, SemanticClaim] = {}
    raw_claims = item.get("claims")
    if isinstance(raw_claims, dict):
        for field, raw_claim in raw_claims.items():
            if isinstance(raw_claim, dict):
                claims[str(field)] = SemanticClaim(
                    claim_type=str(raw_claim.get("claim_type", claim_type)),
                    review_state=str(raw_claim.get("review_state", review_state)),
                    provenance=dict(raw_claim.get("provenance", provenance)),
                    rule_id=raw_claim.get("rule_id"),
                )
    colour_raw = item.get("colour")
    colour_state = (
        colour_raw.get("review_state") if isinstance(colour_raw, dict) else review_state
    )
    colour_claim_type = (
        "source_stated"
        if isinstance(colour_raw, dict) and colour_raw.get("value")
        else claim_type
    )
    for field in fields:
        if field in claims:
            continue
        value = item.get(field)
        if value is None or value == "" or value == {} or value == [] or value == ():
            continue
        if field == "colour":
            claims[field] = SemanticClaim(
                claim_type=colour_claim_type,
                review_state=str(colour_state or review_state),
                provenance=dict(provenance),
            )
        else:
            claims[field] = SemanticClaim(
                claim_type=claim_type,
                review_state=review_state,
                provenance=dict(provenance),
            )
    return claims


def _load_rules(raw_rules: list[Any]) -> tuple[AffordanceRule, ...]:
    rules: list[AffordanceRule] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_rules):
        if not isinstance(item, dict):
            raise ValueError(f"Affordance rule #{index} must be an object.")
        rule_id = _require_str(item, "rule_id", f"Affordance rule #{index}")
        if rule_id in seen:
            raise ValueError(f"Duplicate affordance rule_id {rule_id!r}.")
        seen.add(rule_id)
        rules.append(
            AffordanceRule(
                rule_id=rule_id,
                category=_require_str(item, "category", f"Affordance rule {rule_id}"),
                affords=_as_str_list(item.get("affords")),
                roles=_as_str_list(item.get("roles")),
                limitations=_as_str_list(item.get("limitations")),
                required_reviewed_attributes=_as_str_list(
                    item.get("required_reviewed_attributes")
                ),
                rationale=str(item.get("rationale", "")),
                review_state=str(item.get("review_state", "needs_review")),
            )
        )
    return tuple(rules)


def _load_concepts(
    raw_text_concepts: list[Any],
    raw_supplements: list[Any],
) -> tuple[PartConcept, ...]:
    pending: dict[str, JsonObject] = {}

    for index, item in enumerate(raw_text_concepts):
        if not isinstance(item, dict):
            raise ValueError(f"Text concept #{index} must be an object.")
        source_concept_id = _require_str(item, "concept_id", f"Text concept #{index}")
        concept_id = _text_concept_key(item, source_concept_id)
        if concept_id in pending:
            raise ValueError(f"Duplicate concept_id {concept_id!r} in text concepts.")
        review_state = str(item.get("review_state", "needs_review"))
        provenance = {
            "pages": _as_list(item.get("pages")),
            "claim_type": item.get("claim_type"),
        }
        pending[concept_id] = {
            "concept_id": concept_id,
            "source_concept_id": source_concept_id,
            "category": item.get("category"),
            "colour": item.get("colour"),
            "dimensions": item.get("dimensions"),
            "books": tuple(int(book) for book in _as_list(item.get("books"))),
            "aliases": _as_str_list(item.get("aliases")),
            "description": dict(item.get("description") or {}),
            "definition": item.get("definition"),
            "geometry": dict(item.get("geometry") or {}),
            "limitations": _as_str_list(item.get("limitations")),
            "affordance_rule": item.get("affordance_rule"),
            "review_state": review_state,
            "provenance": provenance,
            "claims": _load_claims(
                item,
                _CONCEPT_CLAIM_FIELDS,
                review_state=review_state,
                provenance=provenance,
                claim_type=str(item.get("claim_type", "source_stated")),
            ),
        }

    for index, item in enumerate(raw_supplements):
        if not isinstance(item, dict):
            raise ValueError(f"Semantic supplement #{index} must be an object.")
        concept_id = _require_str(item, "concept_id", f"Semantic supplement #{index}")
        supplement_category = item.get("category")
        supplement_definition = item.get("definition")
        supplement_limitations = _as_str_list(item.get("limitations"))
        supplement_rule = item.get("affordance_rule")
        supplement_review = str(item.get("review_state", "needs_review"))
        supplement_source = dict(item.get("source") or {})
        supplement_geometry = dict(item.get("geometry") or {})
        supplement_claim = str(item.get("definition_claim_type", "source_stated"))
        supplement_provenance = {"source": supplement_source}
        if concept_id in pending:
            existing = pending[concept_id]
            if existing.get("category") != supplement_category:
                raise ValueError(
                    f"Concept id {concept_id!r} has conflicting categories "
                    f"{existing.get('category')!r} and {supplement_category!r}; "
                    "fix the seed before loading."
                )
            existing["definition"] = existing.get("definition") or supplement_definition
            existing["limitations"] = tuple(
                dict.fromkeys(
                    (*_as_str_list(existing.get("limitations")), *supplement_limitations)
                )
            )
            existing["affordance_rule"] = (
                existing.get("affordance_rule") or supplement_rule
            )
            existing["provenance"] = {
                **dict(existing.get("provenance") or {}),
                "source": supplement_source,
            }
            existing["description"] = {
                **dict(existing.get("description") or {}),
                "what_it_does": item.get("what_it_does"),
                "analogy": item.get("analogy"),
            }
            existing["geometry"] = existing.get("geometry") or supplement_geometry
            existing["claims"] = {
                **dict(existing.get("claims") or {}),
                **_load_claims(
                    item,
                    _CONCEPT_CLAIM_FIELDS,
                    review_state=supplement_review,
                    provenance=supplement_provenance,
                    claim_type=supplement_claim,
                ),
            }
            continue
        colours = _as_list(item.get("colours"))
        pending[concept_id] = {
            "concept_id": concept_id,
            "source_concept_id": concept_id,
            "category": supplement_category,
            "colour": str(colours[0]) if colours else None,
            "dimensions": item.get("dimensions"),
            "books": (2,),
            "aliases": (),
            "description": {
                "short": item.get("display_name"),
                "what_it_does": item.get("what_it_does"),
                "analogy": item.get("analogy"),
            },
            "definition": supplement_definition,
            "geometry": supplement_geometry,
            "limitations": supplement_limitations,
            "affordance_rule": supplement_rule,
            "review_state": supplement_review,
            "provenance": supplement_provenance,
            "claims": _load_claims(
                item,
                _CONCEPT_CLAIM_FIELDS,
                review_state=supplement_review,
                provenance=supplement_provenance,
                claim_type=supplement_claim,
            ),
        }
        if colours:
            pending[concept_id]["claims"]["colour"] = SemanticClaim(
                claim_type=supplement_claim,
                review_state=supplement_review,
                provenance=dict(supplement_provenance),
            )

    concepts: list[PartConcept] = []
    for concept_id, item in pending.items():
        concepts.append(
            PartConcept(
                concept_id=concept_id,
                source_concept_id=str(item.get("source_concept_id", concept_id)),
                category=item.get("category"),
                colour=item.get("colour"),
                dimensions=item.get("dimensions"),
                books=tuple(item.get("books") or ()),
                aliases=tuple(item.get("aliases") or ()),
                description=dict(item.get("description") or {}),
                definition=item.get("definition"),
                geometry=dict(item.get("geometry") or {}),
                limitations=tuple(item.get("limitations") or ()),
                affordance_rule=item.get("affordance_rule"),
                review_state=str(item.get("review_state", "needs_review")),
                provenance=dict(item.get("provenance") or {}),
                claims=dict(item.get("claims") or {}),
            )
        )
    return tuple(concepts)


def _load_parts(
    raw_parts: list[Any],
    concepts_by_id: dict[str, PartConcept],
    default_source_hash: str,
) -> tuple[PartElement, ...]:
    parts: list[PartElement] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_parts):
        if not isinstance(item, dict):
            raise ValueError(f"Part #{index} must be an object.")
        element_id = _require_str(item, "element_id", f"Part #{index}")
        if element_id in seen:
            raise ValueError(f"Duplicate element_id {element_id!r}.")
        seen.add(element_id)
        concept_id = _resolve_concept_reference(
            item.get("concept_id"), concepts_by_id, f"Part {element_id!r}"
        )
        colour_raw = item.get("colour")
        if isinstance(colour_raw, dict):
            colour = colour_raw.get("value")
        elif isinstance(colour_raw, str):
            colour = colour_raw
        else:
            colour = None
        bbox = _as_list(item.get("bbox_pt"))
        native = _as_list(item.get("native_px"))
        review_state = str(item.get("review_state", "needs_review"))
        provenance = dict(item.get("provenance") or {})
        limits = _as_str_list(item.get("limitations"))
        geometry = dict(item.get("geometry") or {})
        parts.append(
            PartElement(
                asset_id=str(item.get("asset_id") or f"part-image:{element_id}"),
                element_id=element_id,
                project_id=_require_str(item, "project_id", f"Part {element_id}"),
                quantity=_as_int(_require(item, "quantity", f"Part {element_id}")),
                inventory_page=_as_int(
                    _require(item, "inventory_page", f"Part {element_id}")
                ),
                image=_require_str(item, "image", f"Part {element_id}"),
                native_px=(int(native[0]), int(native[1])),
                bbox_pt=(
                    float(bbox[0]),
                    float(bbox[1]),
                    float(bbox[2]),
                    float(bbox[3]),
                ),
                source_hash=str(
                    item.get("source_hash") or default_source_hash or "unknown"
                ),
                concept_id=str(concept_id) if concept_id is not None else None,
                category=item.get("category"),
                colour=str(colour) if colour is not None else None,
                dimensions=item.get("dimensions"),
                geometry=geometry,
                limitations=limits,
                aliases=_as_str_list(item.get("aliases")),
                description=dict(item.get("description") or {}),
                review_state=review_state,
                provenance=provenance,
                claims=_load_claims(
                    item,
                    _ELEMENT_CLAIM_FIELDS,
                    review_state=review_state,
                    provenance=provenance,
                    claim_type=str(item.get("claim_type", "source_stated")),
                ),
            )
        )
    return tuple(parts)


def resolve_element(registry: VocabularyRegistry, element_id: str) -> ElementProfile:
    """Resolve a part element to its supported profile and explicit unknowns."""
    element = registry.part_by_id.get(element_id)
    if element is None:
        raise KeyError(f"Unknown element_id {element_id!r}.")
    concept = (
        registry.concept_by_id.get(element.concept_id)
        if element.concept_id is not None
        else None
    )
    category = (
        element.category
        if element.category is not None
        else concept.category
        if concept is not None
        else None
    )
    colour = (
        element.colour
        if element.colour is not None
        else concept.colour
        if concept is not None
        else None
    )
    dimensions = (
        element.dimensions
        if element.dimensions is not None
        else concept.dimensions
        if concept is not None
        else None
    )
    description = (
        element.description
        if element.description
        else concept.description
        if concept is not None
        else {}
    )
    aliases = element.aliases if element.aliases else concept.aliases if concept else ()
    geometry = element.geometry if element.geometry else concept.geometry if concept else {}
    limitations = (
        element.limitations
        if element.limitations
        else concept.limitations
        if concept is not None
        else ()
    )
    claims = (
        {**concept.claims, **element.claims}
        if concept is not None
        else dict(element.claims)
    )
    capabilities = (
        derive_capabilities(registry, concept.concept_id) if concept is not None else ()
    )

    unknowns: list[str] = []
    if category is None:
        unknowns.append("category")
    if colour is None:
        unknowns.append("colour")
    if dimensions is None:
        unknowns.append("dimensions")
    if not geometry:
        unknowns.append("geometry")
    if not description.get("short"):
        unknowns.append("description")
    if not aliases:
        unknowns.append("aliases")

    review_items: list[ReviewItem] = []
    if element.concept_id is None:
        review_items.append(
            ReviewItem(element_id, "concept_id", "needs_review", "No reviewed concept link")
        )
    if category is None:
        review_items.append(
            ReviewItem(element_id, "category", "needs_review", "Category is unknown")
        )
    if colour is None:
        review_items.append(
            ReviewItem(element_id, "colour", "needs_review", "Colour is unknown")
        )
    if dimensions is None:
        review_items.append(
            ReviewItem(element_id, "dimensions", "needs_review", "Dimensions are unknown")
        )
    if not geometry:
        review_items.append(
            ReviewItem(element_id, "geometry", "needs_review", "Geometry is unknown")
        )
    if not description.get("short"):
        review_items.append(
            ReviewItem(element_id, "description", "needs_review", "Description is missing")
        )
    if element.review_state not in {"source_stated", "reviewed"}:
        review_items.append(
            ReviewItem(
                element_id,
                "review_state",
                element.review_state,
                "Element profile needs review",
            )
        )
    if concept is not None and concept.review_state not in {"source_stated", "reviewed"}:
        review_items.append(
            ReviewItem(
                concept.concept_id,
                "review_state",
                concept.review_state,
                "Concept profile needs review",
            )
        )

    return ElementProfile(
        element=element,
        concept=concept,
        asset_id=element.asset_id,
        category=category,
        colour=colour,
        dimensions=dimensions,
        geometry=dict(geometry),
        limitations=tuple(limitations),
        description=dict(description),
        aliases=tuple(aliases),
        capabilities=capabilities,
        claims=claims,
        unknowns=tuple(unknowns),
        review_items=tuple(review_items),
    )


def derive_capabilities(
    registry: VocabularyRegistry,
    concept_id: str,
) -> tuple[CapabilityClaim, ...]:
    """Derive capability claims only from a reviewed rule and reviewed inputs."""
    concept = registry.concept_by_id.get(concept_id)
    if concept is None:
        raise KeyError(f"Unknown concept_id {concept_id!r}.")
    if concept.affordance_rule is None:
        return ()
    rule = registry.rule_by_id.get(concept.affordance_rule)
    if rule is None:
        return ()
    if rule.review_state != "reviewed":
        return ()
    if concept.review_state not in {"source_stated", "reviewed"}:
        return ()
    for attribute in rule.required_reviewed_attributes:
        value = getattr(concept, attribute, None)
        if value is None or value == "" or value == ():
            return ()
    evidence = {
        "concept_id": concept.concept_id,
        "source_concept_id": concept.source_concept_id,
        "rule_id": rule.rule_id,
        "required_reviewed_attributes": list(rule.required_reviewed_attributes),
    }
    return tuple(
        CapabilityClaim(
            capability=capability,
            rule_id=rule.rule_id,
            claim_type="derived",
            review_state="reviewed",
            limitations=rule.limitations,
            evidence=dict(evidence),
        )
        for capability in rule.affords
    )


def explain_part_selection(
    registry: VocabularyRegistry,
    occurrence_id: str,
) -> PartSelectionExplanation:
    """Explain why one occurrence was selected, using only child-facing claims.

    Approved rationale, referenced function claims, and inherited session links
    keep their source evidence. Unknown, unresolved, needs-review, unverified,
    and derived-unreviewed claims are withheld and reported in ``suppressed``.
    """
    occurrence = registry.occurrence_by_id.get(occurrence_id)
    if occurrence is None:
        raise KeyError(f"Unknown occurrence_id {occurrence_id!r}.")

    suppressed: list[SuppressedClaim] = []
    rationales: list[PartSelectionRationale] = []
    function_claims: list[FunctionClaimRecord] = []
    seen_function_claims: set[str] = set()
    seen_suppressed_function_claims: set[str] = set()
    has_recorded_rationale = False

    for rationale in registry.selection_rationales:
        if rationale.occurrence_id != occurrence_id:
            continue
        has_recorded_rationale = True
        reason = _child_facing_suppression_reason(
            rationale.claim_type, rationale.review_state
        )
        if reason is not None:
            suppressed.append(
                SuppressedClaim(
                    kind="rationale",
                    claim_id=rationale.rationale_id,
                    claim_type=rationale.claim_type,
                    review_state=rationale.review_state,
                    reason=reason,
                )
            )
            continue
        rationales.append(rationale)

        if rationale.function_claim_id is None:
            continue
        function_claim = registry.function_claim_by_id.get(
            rationale.function_claim_id
        )
        if function_claim is None:
            continue
        function_reason = _child_facing_suppression_reason(
            function_claim.claim_type, function_claim.review_state
        )
        if function_reason is not None:
            if function_claim.claim_id in seen_suppressed_function_claims:
                continue
            seen_suppressed_function_claims.add(function_claim.claim_id)
            suppressed.append(
                SuppressedClaim(
                    kind="function_claim",
                    claim_id=function_claim.claim_id,
                    claim_type=function_claim.claim_type,
                    review_state=function_claim.review_state,
                    reason=function_reason,
                )
            )
            continue
        if function_claim.claim_id in seen_function_claims:
            continue
        seen_function_claims.add(function_claim.claim_id)
        function_claims.append(function_claim)

    session_ids: list[str] = []
    if occurrence.step is not None:
        for link in registry.step_sessions:
            if link.step_id != occurrence.step:
                continue
            link_reason = _child_facing_suppression_reason(
                link.claim_type, link.review_state
            )
            if link_reason is not None:
                suppressed.append(
                    SuppressedClaim(
                        kind="step_session",
                        claim_id=f"{link.step_id}->{link.session_id}",
                        claim_type=link.claim_type,
                        review_state=link.review_state,
                        reason=link_reason,
                    )
                )
                continue
            if link.session_id not in session_ids:
                session_ids.append(link.session_id)

    if rationales:
        state = "supported"
    elif has_recorded_rationale:
        state = "needs_review"
    else:
        state = "unknown"

    return PartSelectionExplanation(
        occurrence_id=occurrence.occurrence_id,
        step_id=occurrence.step,
        concept_id=occurrence.concept_id,
        state=state,
        rationales=tuple(rationales),
        function_claims=tuple(function_claims),
        session_ids=tuple(session_ids),
        suppressed=tuple(suppressed),
    )


def review_queue(registry: VocabularyRegistry) -> tuple[ReviewItem, ...]:
    """Return deterministic unresolved and unreviewed fields for human review."""
    items: list[ReviewItem] = []
    for part in registry.parts:
        items.extend(resolve_element(registry, part.element_id).review_items)
    for concept in registry.concepts:
        if concept.review_state not in {"source_stated", "reviewed"}:
            items.append(
                ReviewItem(
                    concept.concept_id,
                    "review_state",
                    concept.review_state,
                    "Concept profile needs review",
                )
            )
        if not concept.description.get("short"):
            items.append(
                ReviewItem(
                    concept.concept_id,
                    "description",
                    "needs_review",
                    "Description is missing",
                )
            )
    for rule in registry.rules:
        if rule.review_state != "reviewed":
            items.append(
                ReviewItem(
                    rule.rule_id,
                    "review_state",
                    rule.review_state,
                    "Affordance rule needs review",
                )
            )
    unique = {
        (item.subject_id, item.field, item.state, item.reason): item
        for item in items
    }
    return tuple(unique[key] for key in sorted(unique))


def write_registry(registry: VocabularyRegistry, output_path: Path) -> None:
    """Write a deterministic normalized registry that never mutates its seed."""
    counts = dict(registry.counts)
    counts["concepts"] = len(registry.concepts)
    counts["occurrences"] = len(registry.occurrences)
    counts["rules"] = len(registry.rules)
    counts["function_claims"] = len(registry.function_claims)
    counts["selection_rationales"] = len(registry.selection_rationales)
    counts["step_sessions"] = len(registry.step_sessions)
    payload = {
        "schema_version": "1.0",
        "source_hash": registry.source_hash,
        "counts": counts,
        "sources": registry.sources,
        "parts": [asdict(part) for part in registry.parts],
        "concepts": [asdict(concept) for concept in registry.concepts],
        "occurrences": [asdict(occurrence) for occurrence in registry.occurrences],
        "rules": [asdict(rule) for rule in registry.rules],
        "function_claims": [
            asdict(claim) for claim in registry.function_claims
        ],
        "selection_rationales": [
            asdict(rationale) for rationale in registry.selection_rationales
        ],
        "step_sessions": [asdict(link) for link in registry.step_sessions],
        "review_queue": [asdict(item) for item in review_queue(registry)],
    }
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _load_occurrences(
    raw_occurrences: list[Any],
    concepts_by_id: dict[str, PartConcept],
) -> tuple[PartOccurrence, ...]:
    occurrences: list[PartOccurrence] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_occurrences):
        if not isinstance(item, dict):
            raise ValueError(f"Occurrence #{index} must be an object.")
        occurrence_id = _require_str(item, "occurrence_id", f"Occurrence #{index}")
        if occurrence_id in seen:
            raise ValueError(f"Duplicate occurrence_id {occurrence_id!r}.")
        seen.add(occurrence_id)
        concept_id = _resolve_concept_reference(
            item.get("concept_id"),
            concepts_by_id,
            f"Occurrence {occurrence_id!r}",
        )
        step = item.get("step")
        substep = item.get("substep")
        sub_build_id = item.get("sub_build_id")
        occurrences.append(
            PartOccurrence(
                occurrence_id=occurrence_id,
                project_id=_require_str(
                    item, "project_id", f"Occurrence {occurrence_id}"
                ),
                sub_build_id=str(sub_build_id) if sub_build_id is not None else None,
                step=str(step) if step is not None else None,
                substep=str(substep) if substep is not None else None,
                concept_id=concept_id,
                quantity=_as_int(item.get("quantity", 1)),
                attributes=dict(item.get("attributes") or {}),
                review_state=str(item.get("review_state", "needs_review")),
                provenance=dict(item.get("provenance") or {}),
            )
        )
    return tuple(occurrences)


def load_vocabulary(
    seed_path: Path,
    *,
    source_hash: str | None = None,
) -> VocabularyRegistry:
    """Load and validate a vocabulary seed into a deterministic registry."""
    path = Path(seed_path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Vocabulary seed must contain a JSON object.")
    raw_text_concepts = _as_list(raw.get("text_concepts"))
    raw_supplements = _as_list(raw.get("semantic_supplement"))
    raw_rules = _as_list(raw.get("affordance_rules"))
    raw_parts = _as_list(raw.get("parts"))
    raw_occurrences = _as_list(raw.get("occurrences"))
    raw_rationales = _as_list(raw.get("selection_rationales"))
    raw_step_sessions = _as_list(raw.get("step_sessions"))
    raw_function_claims = _as_list(raw.get("function_claims"))
    rules = _load_rules(raw_rules)
    rule_ids = {rule.rule_id for rule in rules}
    concepts = _load_concepts(raw_text_concepts, raw_supplements)
    concepts_by_id = {concept.concept_id: concept for concept in concepts}
    for concept in concepts:
        if concept.affordance_rule is not None and concept.affordance_rule not in rule_ids:
            raise ValueError(
                f"Concept {concept.concept_id!r} references unknown rule_id "
                f"{concept.affordance_rule!r}."
            )
    parts = _load_parts(raw_parts, concepts_by_id, source_hash or "")
    occurrences = _load_occurrences(raw_occurrences, concepts_by_id)
    occurrences_by_id = {
        occurrence.occurrence_id: occurrence for occurrence in occurrences
    }
    known_step_ids = {
        occurrence.step
        for occurrence in occurrences
        if occurrence.step is not None
    }
    function_claims = _load_function_claims(raw_function_claims, occurrences_by_id)
    function_claims_by_id = {
        claim.claim_id: claim for claim in function_claims
    }
    known_basis_claim_ids = _build_basis_claim_ids(
        raw_text_concepts,
        raw_supplements,
        raw_parts,
        raw_occurrences,
    )
    selection_rationales = _load_selection_rationales(
        raw_rationales,
        occurrences_by_id,
        known_basis_claim_ids,
        function_claims_by_id,
    )
    step_sessions = _load_step_sessions(raw_step_sessions, known_step_ids)
    counts: dict[str, int] = {}
    for key, value in dict(raw.get("counts") or {}).items():
        if isinstance(value, (int, float)):
            counts[str(key)] = int(value)
    if "parts" in counts and counts["parts"] != len(parts):
        raise ValueError(
            f"Seed counts.parts={counts['parts']} but loaded {len(parts)} parts."
        )
    pieces = sum(part.quantity for part in parts)
    if "pieces" in counts and counts["pieces"] != pieces:
        raise ValueError(
            f"Seed counts.pieces={counts['pieces']} but loaded {pieces} pieces."
        )
    if "text_concepts" in counts and counts["text_concepts"] != len(raw_text_concepts):
        raise ValueError(
            f"Seed counts.text_concepts={counts['text_concepts']} but loaded "
            f"{len(raw_text_concepts)} text concepts."
        )
    if (
        "semantic_supplement" in counts
        and counts["semantic_supplement"] != len(raw_supplements)
    ):
        raise ValueError(
            f"Seed counts.semantic_supplement={counts['semantic_supplement']} but "
            f"loaded {len(raw_supplements)} supplements."
        )
    if "occurrences" in counts and counts["occurrences"] != len(raw_occurrences):
        raise ValueError(
            f"Seed counts.occurrences={counts['occurrences']} but loaded "
            f"{len(raw_occurrences)} occurrences."
        )
    if (
        "function_claims" in counts
        and counts["function_claims"] != len(raw_function_claims)
    ):
        raise ValueError(
            f"Seed counts.function_claims={counts['function_claims']} but loaded "
            f"{len(raw_function_claims)} function claims."
        )
    if (
        "selection_rationales" in counts
        and counts["selection_rationales"] != len(raw_rationales)
    ):
        raise ValueError(
            f"Seed counts.selection_rationales={counts['selection_rationales']} but "
            f"loaded {len(raw_rationales)} selection rationales."
        )
    if "step_sessions" in counts and counts["step_sessions"] != len(raw_step_sessions):
        raise ValueError(
            f"Seed counts.step_sessions={counts['step_sessions']} but loaded "
            f"{len(raw_step_sessions)} step-session links."
        )
    sources_raw = raw.get("sources")
    return VocabularyRegistry(
        schema_version=str(raw.get("schema_version", "unknown")),
        source_hash=source_hash or "",
        parts=parts,
        concepts=concepts,
        occurrences=occurrences,
        rules=rules,
        function_claims=function_claims,
        selection_rationales=selection_rationales,
        step_sessions=step_sessions,
        counts=counts,
        sources=dict(sources_raw) if isinstance(sources_raw, dict) else {},
    )
