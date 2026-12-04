"""Source-located lift-mechanism semantic slice."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

JsonObject = dict[str, Any]


@dataclass(frozen=True)
class LiftRule:
    rule_id: str
    category: str
    affords: tuple[str, ...]
    roles: tuple[str, ...]
    limitations: tuple[str, ...]
    required_reviewed_attributes: tuple[str, ...]
    rationale: str
    review_state: str


@dataclass(frozen=True)
class LiftConcept:
    concept_id: str
    display_name: str
    category: str
    colours: tuple[str, ...]
    dimensions: str | None
    definition: str
    capabilities: tuple[str, ...]
    roles: tuple[str, ...]
    what_it_does: str | None
    analogy: str | None
    limitations: tuple[str, ...]
    affordance_rules: tuple[str, ...]
    review_state: str
    source: JsonObject
    idea_uses: tuple[JsonObject, ...]


@dataclass(frozen=True)
class FunctionClaim:
    role: str
    goal: str
    step: str | None
    claim_type: str
    evidence: JsonObject


@dataclass(frozen=True)
class LiftOccurrence:
    occurrence_id: str
    concept_id: str
    attributes: JsonObject
    step: str | None
    quantity: int
    function: FunctionClaim | None
    available: bool


@dataclass(frozen=True)
class CausalEdge:
    from_ref: str
    relation: str
    to_ref: str
    step: str
    claim_type: str


@dataclass(frozen=True)
class GoldenCase:
    id: int
    question: str
    layers: tuple[str, ...]
    claim_types: tuple[str, ...]
    must_cite: tuple[str, ...]
    must_not: tuple[str, ...]
    must_label_extra: bool
    must_refuse: bool


@dataclass(frozen=True)
class LiftSlice:
    schema_version: str
    slice_id: str
    project_id: str
    book: int
    bag: int
    sub_build: str
    steps: tuple[Any, ...]
    source: JsonObject
    concepts: tuple[LiftConcept, ...]
    occurrences: tuple[LiftOccurrence, ...]
    causal_chain: tuple[CausalEdge, ...]
    rules: tuple[LiftRule, ...]
    golden_cases: tuple[GoldenCase, ...]

    @property
    def concept_by_id(self) -> dict[str, LiftConcept]:
        return {concept.concept_id: concept for concept in self.concepts}

    @property
    def occurrence_by_id(self) -> dict[str, LiftOccurrence]:
        return {
            occurrence.occurrence_id: occurrence for occurrence in self.occurrences
        }

    @property
    def rule_by_id(self) -> dict[str, LiftRule]:
        return {rule.rule_id: rule for rule in self.rules}

    @property
    def golden_case_by_id(self) -> dict[int, GoldenCase]:
        return {case.id: case for case in self.golden_cases}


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


def _as_str_tuple(value: Any) -> tuple[str, ...]:
    return tuple(str(item) for item in _as_list(value))


def _load_rules(raw_rules: list[Any]) -> tuple[LiftRule, ...]:
    rules: list[LiftRule] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_rules):
        if not isinstance(item, dict):
            raise ValueError(f"Lift rule #{index} must be an object.")
        rule_id = _require_str(item, "rule_id", f"Lift rule #{index}")
        if rule_id in seen:
            raise ValueError(f"Duplicate lift rule_id {rule_id!r}.")
        seen.add(rule_id)
        rules.append(
            LiftRule(
                rule_id=rule_id,
                category=_require_str(item, "category", f"Lift rule {rule_id}"),
                affords=_as_str_tuple(item.get("affords")),
                roles=_as_str_tuple(item.get("roles")),
                limitations=_as_str_tuple(item.get("limitations")),
                required_reviewed_attributes=_as_str_tuple(
                    item.get("required_reviewed_attributes")
                ),
                rationale=str(item.get("rationale", "")),
                review_state=str(item.get("review_state", "needs_review")),
            )
        )
    return tuple(rules)


def _load_concepts(raw_concepts: list[Any]) -> tuple[LiftConcept, ...]:
    concepts: list[LiftConcept] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_concepts):
        if not isinstance(item, dict):
            raise ValueError(f"Lift concept #{index} must be an object.")
        concept_id = _require_str(item, "concept_id", f"Lift concept #{index}")
        if concept_id in seen:
            raise ValueError(f"Duplicate lift concept_id {concept_id!r}.")
        seen.add(concept_id)
        raw_rules = str(item.get("affordance_rule") or "")
        affordance_rules = tuple(
            part.strip() for part in raw_rules.split("+") if part.strip()
        )
        concepts.append(
            LiftConcept(
                concept_id=concept_id,
                display_name=str(item.get("display_name", concept_id)),
                category=str(item.get("category", "other")),
                colours=_as_str_tuple(item.get("colours")),
                dimensions=item.get("dimensions"),
                definition=str(item.get("definition", "")),
                capabilities=_as_str_tuple(item.get("capabilities")),
                roles=_as_str_tuple(item.get("roles")),
                what_it_does=item.get("what_it_does"),
                analogy=item.get("analogy"),
                limitations=_as_str_tuple(item.get("limitations")),
                affordance_rules=affordance_rules,
                review_state=str(item.get("review_state", "needs_review")),
                source=dict(item.get("source") or {}),
                idea_uses=tuple(
                    dict(idea)
                    for idea in _as_list(item.get("idea_uses"))
                    if isinstance(idea, dict)
                ),
            )
        )
    return tuple(concepts)


def _load_function(raw: Any) -> FunctionClaim | None:
    if not isinstance(raw, dict):
        return None
    return FunctionClaim(
        role=str(raw.get("role", "")),
        goal=str(raw.get("goal", "")),
        step=str(raw["step"]) if raw.get("step") is not None else None,
        claim_type=str(raw.get("claim_type", "source_stated")),
        evidence=dict(raw.get("evidence") or {}),
    )


def _load_occurrences(raw_occurrences: list[Any]) -> tuple[LiftOccurrence, ...]:
    occurrences: list[LiftOccurrence] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_occurrences):
        if not isinstance(item, dict):
            raise ValueError(f"Lift occurrence #{index} must be an object.")
        occurrence_id = _require_str(
            item, "occurrence_id", f"Lift occurrence #{index}"
        )
        if occurrence_id in seen:
            raise ValueError(f"Duplicate lift occurrence_id {occurrence_id!r}.")
        seen.add(occurrence_id)
        occurrences.append(
            LiftOccurrence(
                occurrence_id=occurrence_id,
                concept_id=_require_str(
                    item, "concept_id", f"Lift occurrence {occurrence_id}"
                ),
                attributes=dict(item.get("attributes") or {}),
                step=str(item["step"]) if item.get("step") is not None else None,
                quantity=int(item.get("quantity", 1)),
                function=_load_function(item.get("function")),
                available=bool(item.get("available", True)),
            )
        )
    return tuple(occurrences)


def _load_edges(raw_edges: list[Any]) -> tuple[CausalEdge, ...]:
    edges: list[CausalEdge] = []
    for index, item in enumerate(raw_edges):
        if not isinstance(item, dict):
            raise ValueError(f"Causal edge #{index} must be an object.")
        edges.append(
            CausalEdge(
                from_ref=_require_str(item, "from", f"Causal edge #{index}"),
                relation=_require_str(item, "relation", f"Causal edge #{index}"),
                to_ref=_require_str(item, "to", f"Causal edge #{index}"),
                step=str(item.get("step", "")),
                claim_type=str(item.get("claim_type", "source_stated")),
            )
        )
    return tuple(edges)


def _load_golden_cases(raw_cases: list[Any]) -> tuple[GoldenCase, ...]:
    cases: list[GoldenCase] = []
    seen: set[int] = set()
    for index, item in enumerate(raw_cases):
        if not isinstance(item, dict):
            raise ValueError(f"Golden case #{index} must be an object.")
        case_id = int(_require(item, "id", f"Golden case #{index}"))
        if case_id in seen:
            raise ValueError(f"Duplicate golden case id {case_id}.")
        seen.add(case_id)
        cases.append(
            GoldenCase(
                id=case_id,
                question=_require_str(item, "question", f"Golden case #{case_id}"),
                layers=_as_str_tuple(item.get("layers")),
                claim_types=_as_str_tuple(item.get("claim_types")),
                must_cite=_as_str_tuple(item.get("must_cite")),
                must_not=_as_str_tuple(item.get("must_not")),
                must_label_extra=bool(item.get("must_label_extra", False)),
                must_refuse=bool(item.get("must_refuse", False)),
            )
        )
    return tuple(cases)


def trace_lift_chain(
    lift: LiftSlice,
    *,
    start: str = "part:hub",
) -> tuple[CausalEdge, ...]:
    """Follow the stored main mechanical chain from a start node."""
    by_from: dict[str, list[CausalEdge]] = {}
    for edge in lift.causal_chain:
        by_from.setdefault(edge.from_ref, []).append(edge)
    chain: list[CausalEdge] = []
    current = start
    seen: set[str] = set()
    while current in by_from:
        if current in seen:
            raise ValueError(f"Causal chain contains a cycle at {current!r}.")
        seen.add(current)
        edge = by_from[current][0]
        chain.append(edge)
        current = edge.to_ref
    return tuple(chain)


def load_lift_slice(fixture_path: Path) -> LiftSlice:
    """Load and validate the source-located lift-mechanism semantic slice."""
    path = Path(fixture_path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Lift slice fixture must contain a JSON object.")
    concepts = _load_concepts(_as_list(raw.get("concepts")))
    occurrences = _load_occurrences(_as_list(raw.get("occurrences")))
    edges = _load_edges(_as_list(raw.get("causal_chain")))
    rules = _load_rules(_as_list(raw.get("rules")))
    cases = _load_golden_cases(_as_list(raw.get("golden_qa")))

    concept_ids = {concept.concept_id for concept in concepts}
    occurrence_ids = {occurrence.occurrence_id for occurrence in occurrences}
    rule_ids = {rule.rule_id for rule in rules}
    for concept in concepts:
        for rule_id in concept.affordance_rules:
            if rule_id not in rule_ids:
                raise ValueError(
                    f"Lift concept {concept.concept_id!r} references unknown rule "
                    f"{rule_id!r}."
                )
    for occurrence in occurrences:
        if occurrence.concept_id not in concept_ids:
            raise ValueError(
                f"Lift occurrence {occurrence.occurrence_id!r} references unknown "
                f"concept {occurrence.concept_id!r}."
            )
    for edge in edges:
        for endpoint in (edge.from_ref, edge.to_ref):
            if endpoint.startswith("subassembly:"):
                continue
            if endpoint not in concept_ids and endpoint not in occurrence_ids:
                raise ValueError(f"Causal edge references unknown endpoint {endpoint!r}.")
    return LiftSlice(
        schema_version=str(raw.get("schema_version", "unknown")),
        slice_id=str(raw.get("slice_id", "unknown")),
        project_id=str(raw.get("project_id", "unknown")),
        book=int(raw.get("book", 0)),
        bag=int(raw.get("bag", 0)),
        sub_build=str(raw.get("sub_build", "")),
        steps=tuple(_as_list(raw.get("steps"))),
        source=dict(raw.get("source") or {}),
        concepts=concepts,
        occurrences=occurrences,
        causal_chain=edges,
        rules=rules,
        golden_cases=cases,
    )


def write_lift_slice(lift: LiftSlice, output_path: Path) -> None:
    """Write a deterministic normalized lift-slice fixture."""
    payload = {
        "schema_version": "1.0",
        "slice_id": lift.slice_id,
        "project_id": lift.project_id,
        "book": lift.book,
        "bag": lift.bag,
        "sub_build": lift.sub_build,
        "steps": list(lift.steps),
        "source": lift.source,
        "counts": {
            "concepts": len(lift.concepts),
            "occurrences": len(lift.occurrences),
            "causal_chain": len(lift.causal_chain),
            "rules": len(lift.rules),
            "golden_cases": len(lift.golden_cases),
        },
        "concepts": [asdict(concept) for concept in lift.concepts],
        "occurrences": [asdict(occurrence) for occurrence in lift.occurrences],
        "causal_chain": [
            {
                "from": edge.from_ref,
                "relation": edge.relation,
                "to": edge.to_ref,
                "step": edge.step,
                "claim_type": edge.claim_type,
            }
            for edge in lift.causal_chain
        ],
        "rules": [asdict(rule) for rule in lift.rules],
        "golden_qa": [asdict(case) for case in lift.golden_cases],
    }
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
