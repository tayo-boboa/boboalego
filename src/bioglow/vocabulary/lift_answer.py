"""Deterministic answer contract for the lift-mechanism semantic slice."""

from __future__ import annotations

from dataclasses import dataclass

from .lift_slice import (
    CausalEdge,
    LiftConcept,
    LiftOccurrence,
    LiftSlice,
    trace_lift_chain,
)


@dataclass(frozen=True)
class AnswerClaim:
    layer: str
    claim_type: str
    text: str
    citations: tuple[str, ...]
    rule_id: str | None = None
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class LiftAnswer:
    question: str
    intent: str
    layers: tuple[str, ...]
    claims: tuple[AnswerClaim, ...]
    citations: tuple[str, ...]
    text: str
    label: str | None = None
    refused: bool = False


def _unique(values: list[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(value for value in values if value))


def _find_concept(lift: LiftSlice, question: str) -> LiftConcept | None:
    text = question.lower()
    if "rack" in text:
        return lift.concept_by_id.get("part:rack-gear")
    if "sensor" in text:
        return lift.concept_by_id.get("part:colour-sensor")
    if "motor" in text:
        return lift.concept_by_id.get("part:motor")
    if "hub" in text:
        return lift.concept_by_id.get("part:hub")
    if "liftarm" in text or "lift arm" in text:
        return lift.concept_by_id.get("part:lift-arm")
    if "axle" in text:
        return lift.concept_by_id.get("part:axle")
    if "pin" in text:
        return lift.concept_by_id.get("part:pin")
    if "brick" in text:
        return lift.concept_by_id.get("part:brick")
    if "tooth" in text or "gear" in text:
        return lift.concept_by_id.get("part:gear")
    return None


def _find_occurrence(lift: LiftSlice, question: str) -> LiftOccurrence | None:
    text = question.lower()
    if "tan" in text or ("20" in text and "gear" in text):
        return lift.occurrence_by_id.get("occ:bk2:lift:step13:tan-20t")
    if "8" in text and ("gear" in text or "tooth" in text):
        return lift.occurrence_by_id.get("occ:bk2:lift:step13:dark-gray-8t")
    if "12" in text and ("gear" in text or "tooth" in text):
        return lift.occurrence_by_id.get("occ:bk2:lift:step11:black-12t")
    if "rack" in text:
        return lift.occurrence_by_id.get("occ:bk2:lift:step10:white-1x4-rack")
    if "motor" in text:
        return lift.occurrence_by_id.get("occ:bk2:lift:step12:light-blue-motor")
    if "hub" in text:
        return lift.occurrence_by_id.get("occ:bk2:lift:step31:yellow-hub")
    if "sensor" in text:
        return lift.occurrence_by_id.get("occ:bk2:hub-frame:step7:colour-sensor")
    if "liftarm" in text or "lift arm" in text:
        return lift.occurrence_by_id.get("occ:bk2:lift:step18:yellow-9L-liftarm")
    if "axle" in text:
        return lift.occurrence_by_id.get("occ:bk2:lift:step13:yellow-3L-axle")
    if "pin" in text:
        return lift.occurrence_by_id.get("occ:bk2:lift:step18:light-gray-2L-pin")
    if "brick" in text:
        return lift.occurrence_by_id.get("occ:bk2:lift:step13:white-1x3-brick-3-holes")
    return None


def _capabilities(lift: LiftSlice, concept: LiftConcept) -> tuple[AnswerClaim, ...]:
    claims: list[AnswerClaim] = []
    if concept.review_state not in {"source_stated", "reviewed"}:
        return ()
    for rule_id in concept.affordance_rules:
        rule = lift.rule_by_id.get(rule_id)
        if rule is None or rule.review_state != "reviewed":
            continue
        if any(not getattr(concept, name, None) for name in rule.required_reviewed_attributes):
            continue
        for capability in rule.affords:
            claims.append(
                AnswerClaim(
                    layer="affordance",
                    claim_type="derived",
                    text=f"{concept.display_name} can {capability.replace('_', ' ')}.",
                    citations=(),
                    rule_id=rule.rule_id,
                    limitations=rule.limitations,
                )
            )
    return tuple(claims)


def _downstream_steps(lift: LiftSlice, start: str) -> tuple[str, ...]:
    by_from: dict[str, list[CausalEdge]] = {}
    for edge in lift.causal_chain:
        by_from.setdefault(edge.from_ref, []).append(edge)
    steps: list[str] = []
    current = start
    seen: set[str] = set()
    while current in by_from:
        if current in seen:
            break
        seen.add(current)
        edge = by_from[current][0]
        steps.append(edge.step)
        current = edge.to_ref
    return _unique(steps)


def _label_for_ref(lift: LiftSlice, ref: str) -> str:
    if ref.startswith("subassembly:"):
        return ref.split(":", 1)[1]
    if ref in lift.occurrence_by_id:
        occurrence = lift.occurrence_by_id[ref]
        concept = lift.concept_by_id.get(occurrence.concept_id)
        if concept is None:
            return ref
        attributes = occurrence.attributes
        colour = str(attributes.get("colour", "")).replace("_", " ")
        teeth = attributes.get("tooth_count")
        if teeth is not None:
            return f"{colour} {teeth}-tooth {concept.display_name}".strip()
        if colour:
            return f"{colour} {concept.display_name}".strip()
        return concept.display_name
    concept = lift.concept_by_id.get(ref)
    return concept.display_name if concept is not None else ref


def _function_claim(
    lift: LiftSlice,
    occurrence: LiftOccurrence,
) -> AnswerClaim | None:
    if occurrence.function is None:
        return None
    concept = lift.concept_by_id.get(occurrence.concept_id)
    label = concept.display_name if concept is not None else occurrence.concept_id
    citations = _unique(
        [
            str(occurrence.function.step or ""),
            str(occurrence.step or ""),
            *_downstream_steps(lift, occurrence.occurrence_id),
        ]
    )
    return AnswerClaim(
        layer="function",
        claim_type=occurrence.function.claim_type,
        text=f"{label}: {occurrence.function.goal}.",
        citations=citations,
    )


def _make_answer(
    question: str,
    intent: str,
    *,
    layers: tuple[str, ...],
    claims: tuple[AnswerClaim, ...],
    text: str,
    label: str | None = None,
    refused: bool = False,
) -> LiftAnswer:
    citations = _unique(
        [citation for claim in claims for citation in claim.citations]
    )
    return LiftAnswer(
        question=question,
        intent=intent,
        layers=layers,
        claims=claims,
        citations=citations,
        text=text,
        label=label,
        refused=refused,
    )


def _refusal(question: str, intent: str, text: str) -> LiftAnswer:
    return _make_answer(
        question,
        intent,
        layers=("refusal",),
        claims=(
            AnswerClaim(
                layer="refusal",
                claim_type="unverified",
                text=text,
                citations=(),
            ),
        ),
        text=text,
        refused=True,
    )


def _intrinsic_answer(
    lift: LiftSlice,
    question: str,
    occurrence: LiftOccurrence | None,
) -> LiftAnswer:
    concept = _find_concept(lift, question)
    if occurrence is not None:
        concept = lift.concept_by_id.get(occurrence.concept_id) or concept
    if concept is None:
        return _refusal(question, "intrinsic", "I don't know that part yet. Ask your coach.")
    text = concept.definition or concept.display_name
    citations: tuple[str, ...] = ()
    if occurrence is not None:
        attributes = occurrence.attributes
        colour = str(attributes.get("colour", "")).replace("_", " ")
        teeth = attributes.get("tooth_count")
        prefix = f"{colour} "
        if teeth is not None:
            prefix += f"{teeth}-tooth "
        text = f"{prefix}{concept.display_name}: {text}"
        citations = _unique([str(occurrence.step or "")])
    claim = AnswerClaim(
        layer="intrinsic",
        claim_type="source_stated",
        text=text,
        citations=citations,
    )
    return _make_answer(question, "intrinsic", layers=("intrinsic",), claims=(claim,), text=text)


def _capability_answer(lift: LiftSlice, question: str) -> LiftAnswer:
    concept = _find_concept(lift, question)
    occurrence = _find_occurrence(lift, question)
    if concept is None:
        return _refusal(question, "capability", "I don't know that part yet. Ask your coach.")
    claims = list(_capabilities(lift, concept))
    if occurrence is not None:
        function = _function_claim(lift, occurrence)
        if function is not None:
            claims.append(function)
    if not claims:
        return _refusal(
            question,
            "capability",
            "I don't have an approved explanation for that part yet. Ask your coach.",
        )
    layers = ("affordance", "function") if occurrence is not None else ("affordance",)
    text = " ".join(claim.text for claim in claims)
    return _make_answer(
        question,
        "capability",
        layers=layers,
        claims=tuple(claims),
        text=text,
    )


def _function_answer(lift: LiftSlice, question: str) -> LiftAnswer:
    occurrence = _find_occurrence(lift, question)
    if occurrence is None:
        return _capability_answer(lift, question)
    concept = lift.concept_by_id.get(occurrence.concept_id)
    if concept is None:
        return _refusal(question, "function", "I don't know that part yet. Ask your coach.")
    function = _function_claim(lift, occurrence)
    capability_claims = _capabilities(lift, concept)
    claims = tuple(([function] if function is not None else []) + list(capability_claims))
    text = " ".join(claim.text for claim in claims)
    return _make_answer(
        question,
        "function",
        layers=("function", "affordance"),
        claims=claims,
        text=text,
    )


def _substitution_answer(lift: LiftSlice, question: str) -> LiftAnswer:
    text = question.lower()
    if "instead of" in text:
        left_text, right_text = text.split("instead of", 1)
    elif " for " in text:
        left_text, right_text = text.split(" for ", 1)
    else:
        return _refusal(
            question,
            "substitution",
            "I can't compare those parts yet. Ask your coach.",
        )
    left_concept = _find_concept(lift, left_text)
    right_concept = _find_concept(lift, right_text)
    left_occurrence = _find_occurrence(lift, left_text)
    right_occurrence = _find_occurrence(lift, right_text)
    if left_concept is None or right_concept is None:
        return _refusal(
            question,
            "substitution",
            "I can't compare those parts yet. Ask your coach.",
        )
    left_caps = {
        claim.text.split(" can ", 1)[1].rstrip(".")
        for claim in _capabilities(lift, left_concept)
    }
    right_caps = {
        claim.text.split(" can ", 1)[1].rstrip(".")
        for claim in _capabilities(lift, right_concept)
    }
    claims = list(_capabilities(lift, left_concept)) + list(_capabilities(lift, right_concept))
    citations: list[str] = []
    if left_occurrence is not None and left_occurrence.step:
        citations.append(str(left_occurrence.step))
    if right_occurrence is not None and right_occurrence.step:
        citations.append(str(right_occurrence.step))
    if not left_caps:
        return _refusal(
            question,
            "substitution",
            "I don't have an approved capability profile for "
            f"{left_concept.display_name} yet. Ask your coach.",
        )
    if "convert rotation to linear" in right_caps and "convert rotation to linear" not in left_caps:
        text = (
            f"No: {left_concept.display_name} cannot convert rotation into a straight-line push. "
            f"It can {', '.join(sorted(left_caps))}, but it is not a {right_concept.display_name}."
        )
        claims.append(
            AnswerClaim(
                layer="limitation",
                claim_type="derived",
                text=f"{right_concept.display_name} is needed for linear motion.",
                citations=_unique(citations),
                limitations=right_concept.limitations,
            )
        )
        return _make_answer(
            question,
            "substitution",
            layers=("affordance", "limitation"),
            claims=tuple(claims),
            text=text,
        )
    if "transmit rotation" in left_caps and "transmit rotation" in right_caps:
        text = (
            "Both can transmit rotation, but their tooth counts differ, so speed and force change. "
            "Check that the teeth still mesh and the axle fits; "
            "I cannot promise the build will still work."
        )
        claims.append(
            AnswerClaim(
                layer="limitation",
                claim_type="derived",
                text="Tooth count changes speed and torque; spacing must still mesh.",
                citations=_unique(citations),
                limitations=("teeth must mesh", "axle length must fit"),
            )
        )
        return _make_answer(
            question,
            "substitution",
            layers=("affordance", "limitation"),
            claims=tuple(claims),
            text=text,
        )
    return _refusal(
        question,
        "substitution",
        "I can't confirm that substitution. Ask your coach.",
    )


def _idea_answer(lift: LiftSlice, question: str) -> LiftAnswer:
    concept = _find_concept(lift, question)
    if concept is None or not concept.idea_uses:
        return _refusal(
            question,
            "idea",
            "I don't have an approved extra idea for that part yet. Ask your coach.",
        )
    idea = concept.idea_uses[0]
    text = f"Extra idea: {idea.get('text', '')}"
    claim = AnswerClaim(
        layer="idea",
        claim_type="idea_starter",
        text=text,
        citations=(),
        limitations=("Only use parts you have.",),
    )
    return _make_answer(
        question,
        "idea",
        layers=("idea",),
        claims=(claim,),
        text=text,
        label="Extra idea",
    )


def _connection_answer(lift: LiftSlice, question: str) -> LiftAnswer:
    hub = lift.occurrence_by_id.get("occ:bk2:lift:step31:yellow-hub")
    motor = lift.occurrence_by_id.get("occ:bk2:lift:step12:light-blue-motor")
    if hub is None or motor is None:
        return _refusal(question, "connection", "I can't find that connection yet. Ask your coach.")
    hub_function = _function_claim(lift, hub)
    claims = tuple([hub_function] if hub_function is not None else [])
    text = "The hub controls the motor. Follow the cable connection shown in step 31."
    return _make_answer(
        question,
        "connection",
        layers=("function",),
        claims=claims,
        text=text,
    )


def _causal_answer(lift: LiftSlice, question: str) -> LiftAnswer:
    chain = trace_lift_chain(lift)
    if not chain:
        return _refusal(question, "causal", "I can't trace that mechanism yet. Ask your coach.")
    claims = tuple(
        AnswerClaim(
            layer="causal_chain",
            claim_type=edge.claim_type,
            text=(
                f"{_label_for_ref(lift, edge.from_ref)} "
                f"{edge.relation.replace('_', ' ')} "
                f"{_label_for_ref(lift, edge.to_ref)}."
            ),
            citations=(edge.step,),
        )
        for edge in chain
    )
    text = " ".join(claim.text for claim in claims)
    return _make_answer(
        question,
        "causal",
        layers=("function", "causal_chain"),
        claims=claims,
        text=text,
    )


def answer_lift_question(lift: LiftSlice, question: str) -> LiftAnswer:
    """Answer one lift-slice question from stored, source-located records."""
    text = question.lower()
    if "don't have" in text or "do not have" in text or "missing" in text:
        return _refusal(
            question,
            "missing",
            "I can't confirm a substitute for that part. Check your inventory and ask your coach.",
        )
    if "swap" in text or "instead of" in text or "replace" in text:
        return _substitution_answer(lift, question)
    if "what else" in text or "build with" in text or "make with" in text:
        return _idea_answer(lift, question)
    if "how do i connect" in text or "connect" in text:
        return _connection_answer(lift, question)
    if "why does the lift" in text or "how does the lift" in text:
        return _causal_answer(lift, question)
    if "why is" in text or "why does" in text:
        return _function_answer(lift, question)
    if "what does" in text:
        return _capability_answer(lift, question)
    if "what is" in text or "what's" in text:
        return _intrinsic_answer(lift, question, _find_occurrence(lift, question))
    return _refusal(question, "unknown", "I don't know that one yet. Ask your coach.")
