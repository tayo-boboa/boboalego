"""Deterministic child and coach views."""

from __future__ import annotations

from bioglow.build_lab.types import (
    AgeBand,
    BuildDraft,
    BuildLabError,
    BuildPlan,
    Candidate,
    ChildAlternative,
    ChildRequirement,
    ChildSafety,
    ChildStep,
    ChildView,
    CoachCandidate,
    CoachRequirement,
    CoachStep,
    CoachView,
    Explanation,
    PlanSummary,
    Provenance,
    SpokenString,
    StepWindow,
)


def _speak(text: str) -> str:
    return text.replace("×", " by ").replace("  ", " ").strip()


def spoken(text: str) -> SpokenString:
    return SpokenString(text=text, speech=_speak(text))


def summary(plan: BuildPlan) -> PlanSummary:
    return PlanSummary(
        plan_id=plan.plan_id,
        plan_version=plan.plan_version,
        title=spoken(plan.title),
        summary=spoken(plan.summary.text),
        purpose=plan.purpose,
        age_band=plan.age_band,
        evidence_tier=plan.evidence_tier,
    )


def _candidate_prefix(candidate: Candidate) -> str | None:
    if candidate.kind == "recipe":
        return "Maker idea:"
    if candidate.kind == "substitute":
        return "Swap:"
    return None


def _candidate_draw(candidate: Candidate) -> str:
    if candidate.stock_basis == "household":
        return candidate.quantity_hint or "from your house"
    if candidate.stock_basis == "unverified":
        return "check your spare parts"
    if candidate.quantity_unit == "sets" and candidate.quantity_available is not None:
        return f"{candidate.quantity_available} swaps available"
    return "available"


def _child_requirement(plan: BuildPlan, requirement_id: str) -> ChildRequirement:
    requirement = next(
        item for item in plan.requirements if item.requirement_id == requirement_id
    )
    chosen = next(
        (
            candidate
            for candidate in requirement.candidates
            if candidate.candidate_id == requirement.chosen_candidate_id
        ),
        None,
    )
    alternatives: list[ChildAlternative] = []
    for candidate in requirement.candidates:
        if candidate.candidate_id == requirement.chosen_candidate_id:
            continue
        if candidate.blocked_reason is not None:
            continue
        alternatives.append(
            ChildAlternative(
                candidate_id=candidate.candidate_id,
                label=spoken(candidate.label),
                prefix=_candidate_prefix(candidate),
                draw_line=spoken(_candidate_draw(candidate)),
                ask_coach=None,
            )
        )
    ask = (
        None
        if chosen is not None and (requirement.missing or 0) == 0
        else spoken("Ask your coach.")
    )
    return ChildRequirement(
        requirement_id=requirement.requirement_id,
        label=spoken(requirement.label),
        quantity=requirement.quantity,
        color=requirement.color,
        color_critical=requirement.color_critical,
        chosen_label=spoken(chosen.label if chosen is not None else requirement.label),
        prefix=_candidate_prefix(chosen) if chosen is not None else None,
        draw_line=spoken(
            requirement.draw_line
            if requirement.draw_line
            else "Ask your coach."
        ),
        alternatives=tuple(alternatives),
        ask_coach=ask,
    )


def _step_window(band: AgeBand, total: int) -> int:
    if band == "sprout":
        return 1
    if band == "builder":
        return 3
    return total


def render_child(plan: BuildPlan, band: AgeBand) -> ChildView:
    shown = _step_window(band, len(plan.steps))
    steps = tuple(
        ChildStep(
            step_id=step.step_id,
            order=step.order,
            phase=step.phase,
            instruction=spoken(step.instruction),
            verification=spoken(step.verification),
            images=(step.image,) if step.image else (),
            placement_text=spoken(step.placement_text) if step.placement_text else None,
            extra=step.extra,
        )
        for step in plan.steps[:shown]
    )
    safety = tuple(
        ChildSafety(
            icon="hand",
            text=spoken(
                " ".join(
                    [
                        *profile.hazards,
                        *profile.mitigations,
                    ]
                )
                or "Ask a coach."
            ),
        )
        for profile in plan.safety
    )
    return ChildView(
        summary=summary(plan),
        turn=None,
        requirements=tuple(
            _child_requirement(plan, requirement.requirement_id)
            for requirement in plan.requirements
        ),
        steps=steps,
        step_window=StepWindow(shown=len(steps), total=len(plan.steps)),
        safety=safety,
        extras=tuple(spoken(idea.text) for idea in plan.extend if idea.extra),
        audio_default_on=band == "sprout",
    )


def _coach_candidate(candidate: Candidate) -> CoachCandidate:
    return CoachCandidate(
        candidate_id=candidate.candidate_id,
        label=candidate.label,
        kind=candidate.kind,
        tier=candidate.tier,
        stock_basis=candidate.stock_basis,
        stock_tier=candidate.stock_tier,
        relation=candidate.relation,
        quantity_available=candidate.quantity_available,
        quantity_unit=candidate.quantity_unit,
        parts_per_set=candidate.parts_per_set,
        constraint=candidate.constraint,
        edge_id=candidate.edge_id,
        household_id=candidate.household_id,
        provenance=candidate.provenance,
        blocked_reason=candidate.blocked_reason,
    )


def render_coach(plan: BuildPlan, draft: BuildDraft | None = None) -> CoachView:
    resolutions = {item.requirement_id: item for item in plan.review.resolutions}
    allocations = {item.requirement_id: item for item in plan.allocations}
    requirements: list[CoachRequirement] = []
    for requirement in plan.requirements:
        resolution = resolutions.get(requirement.requirement_id)
        requirements.append(
            CoachRequirement(
                requirement_id=requirement.requirement_id,
                role=requirement.role,
                part_id=requirement.part_id,
                part_name=requirement.part_name,
                quantity=requirement.quantity,
                color=requirement.color,
                color_critical=requirement.color_critical,
                color_source=resolution.color_source if resolution else None,
                chosen_candidate_id=requirement.chosen_candidate_id,
                chosen_by=requirement.chosen_by,
                chosen_from=requirement.chosen_from,
                allocation=allocations.get(requirement.requirement_id),
                candidates=tuple(_coach_candidate(c) for c in requirement.candidates),
                reason_code=resolution.reason_code if resolution else None,
            )
        )
    steps = tuple(
        CoachStep(
            step_id=step.step_id,
            order=step.order,
            phase=step.phase,
            instruction=step.instruction,
            placement=step.placement,
            source_pages=step.source_pages,
            verification=step.verification,
            provenance=step.provenance,
            extra=step.extra,
        )
        for step in plan.steps
    )
    return CoachView(
        summary=summary(plan),
        draft=draft,
        requirements=tuple(requirements),
        steps=steps,
        review=plan.review,
        diagnostics=plan.diagnostics,
    )


def _provenance_for(plan: BuildPlan, subject_id: str) -> tuple[Provenance, ...]:
    for step in plan.steps:
        if step.step_id == subject_id:
            return step.provenance
    for requirement in plan.requirements:
        if requirement.requirement_id == subject_id:
            return requirement.provenance
        for candidate in requirement.candidates:
            if candidate.candidate_id == subject_id:
                return candidate.provenance
    raise BuildLabError("invalid_action", f"unknown subject {subject_id!r}")


def explain(
    plan: BuildPlan, subject_id: str, audience: str
) -> Explanation:
    provenance = _provenance_for(plan, subject_id)[0]
    locator = provenance.locator
    if provenance.klass == "household_recipe":
        klass = "household_recipe"
        phrase = "A maker idea."
        sentence = "It stands in for the part; it does not click."
        reference = f"Household recipe {locator.get('household_id')}."
    elif provenance.klass == "substitution":
        klass = "substitution"
        phrase = "A swap."
        sentence = "It does the same job as the guide part."
        reference = f"Edge {locator.get('edge_id')}."
    elif provenance.klass == "child_extra":
        klass = "child_extra"
        phrase = "Your idea."
        sentence = "You added this."
        reference = "Your build."
    elif provenance.source_kind == "content_pack":
        klass = "source_step"
        phrase = "From the content pack."
        sentence = "This step comes from the authored pattern."
        reference = f"Content pack, fragment {locator.get('fragment_id')}."
    elif provenance.source_kind == "slide":
        klass = "source_step"
        phrase = "From the session slide."
        sentence = "This comes from the session materials."
        reference = f"Slide {locator.get('slide') or locator.get('page')}."
    else:
        klass = "source_step"
        phrase = "From the Build Guide."
        sentence = "This comes from the build guide."
        reference = (
            f"Build guide, page {locator.get('pdf_page')}, step {locator.get('step_key')}."
        )
    if audience == "coach":
        return Explanation(
            subject_id=subject_id,
            audience="coach",
            klass=klass,  # type: ignore[arg-type]
            phrase=phrase,
            sentence=sentence,
            reference=reference,
            locator=locator,
            badge=provenance.badge,
        )
    return Explanation(
        subject_id=subject_id,
        audience="child",
        klass=klass,  # type: ignore[arg-type]
        phrase=phrase,
        sentence=sentence,
        reference=reference,
    )
