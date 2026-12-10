"""Pure Build Lab session state machine."""

from __future__ import annotations

from dataclasses import replace

from bioglow.build_lab.build_case import (
    composition_for_build,
    resolve_composition,
    resolve_slots,
)
from bioglow.build_lab.capabilities import (
    BuildMatch,
    authored_composition_for_build,
    nearest_composition,
    preferred_build_match,
    specific_build_match,
)
from bioglow.build_lab.compose import compose_plan, plan_hash
from bioglow.build_lab.content import (
    ContentPack,
    Seed,
    default_content_pack,
    suggestions,
)
from bioglow.build_lab.families import FamilyMatch, match_family
from bioglow.build_lab.matching import describe_text
from bioglow.build_lab.segments import (
    is_groundable_build,
    rank_grounded_games,
)
from bioglow.build_lab.types import (
    AGE_BAND_CHOICES,
    AGE_BAND_TURNS,
    BuildDraft,
    BuildLabAction,
    BuildLabError,
    BuildLabRequest,
    BuildLabSession,
    Choice,
    Question,
    SessionState,
)

A_MAZE_SEED = "seed-path-maze-a-maze-ing"
STORY_SEED = "seed-story-session-8-team-model"


def _empty_draft(
    request: BuildLabRequest,
    band: str,
    *,
    draft_id: str | None = None,
    plan_version: int = 0,
) -> BuildDraft:
    return BuildDraft(
        draft_id=draft_id,
        session_number=request.session_number,
        purpose=request.purpose,
        pattern_id="",
        seed_id="",
        age_band=band,  # type: ignore[arg-type]
        choice_path=(),
        material_choices=(),
        plan_id=None,
        plan_version=plan_version,
        plan_hash=None,
        content_version=request.content.version,
        inventory_snapshot_id=request.inventory.snapshot_id,
    )


def _default_material_choices(seed: Seed) -> tuple[tuple[str, str], ...]:
    if seed.seed_id == A_MAZE_SEED:
        return (
            ("req-token", "cand-req-token-hh-bottle-cap"),
            ("req-seat", "cand-req-seat-direct"),
        )
    return ()


def _question(
    pack: ContentPack, draft: BuildDraft, turn_index: int
) -> Question:
    slots = resolve_slots(pack, draft.seed_id, draft.age_band)
    if turn_index < 1 or turn_index > len(slots):
        raise BuildLabError("invalid_action", "turn is outside the session")
    slot = slots[turn_index - 1]
    count = AGE_BAND_CHOICES[draft.age_band]
    choices = tuple(
        Choice(choice_id=f"{slot.slot_id}:{index}", label=label)
        for index, label in enumerate(slot.choices[:count], start=1)
    )
    return Question(
        turn_index=turn_index,
        slot=slot.slot_id,
        prompt=slot.prompt,
        choices=choices,
        open_slot=draft.age_band == "innovator",
    )


def _with_plan(session: BuildLabSession) -> BuildLabSession:
    draft = replace(session.draft, plan_version=max(1, session.draft.plan_version))
    candidate = replace(session, draft=draft)
    plan = compose_plan(candidate)
    draft = replace(
        draft,
        plan_id=plan.plan_id,
        plan_version=plan.plan_version,
        plan_hash=plan_hash(plan),
    )
    return replace(session, draft=draft, plan=plan)


def _choose(session: BuildLabSession, seed: Seed, pack: ContentPack) -> BuildLabSession:
    draft = replace(
        session.draft,
        pattern_id=seed.pattern_id,
        seed_id=seed.seed_id,
        choice_path=(),
        material_choices=_default_material_choices(seed),
        plan_id=None,
        plan_version=0,
        plan_hash=None,
    )
    base = replace(
        session,
        state="shaping",
        turn_index=1,
        suggestions=(),
        question=_question(pack, draft, 1),
        choice_path=(),
        material_choices=draft.material_choices,
        draft=draft,
        plan=None,
        describe=None,
    )
    return base


def _named_frame(
    session: BuildLabSession,
    text: str,
    pack: ContentPack,
    match: BuildMatch,
) -> BuildLabSession:
    seed = pack.seed(STORY_SEED if "team" in text.lower() else A_MAZE_SEED)
    chosen = _choose(session, seed, pack)
    mapping: dict[str, object] = {
        "status": "novel",
        "text": text,
        "pattern_id": None,
        "seed_id": None,
        "nearest_pattern_id": seed.pattern_id,
        "score": 0.0,
        "matches": [],
        "coach_question": None,
        "nearest_build_id": match.build_id,
        "nearest_build_title": match.title,
        "nearest_build_score": round(match.score, 3),
        "nearest_build_availability": round(match.availability, 3),
    }
    return replace(chosen, describe=mapping, extend_text=text)


def _specific_describe(
    session: BuildLabSession,
    text: str,
    pack: ContentPack,
    named: BuildMatch,
) -> BuildLabSession | None:
    match = preferred_build_match(
        text, inventory=session.request.inventory
    )
    if match is None:
        return _named_frame(session, text, pack, named)
    composition = authored_composition_for_build(pack, match.build_id)
    if composition is None:
        composition = composition_for_build(
            match.build_id, session.request.session_number
        )
    if composition is None:
        return _named_frame(session, text, pack, named)
    seed = composition.to_seed()
    chosen = _choose(session, seed, pack)
    mapping: dict[str, object] = {
        "status": "matched",
        "text": text,
        "pattern_id": seed.pattern_id,
        "seed_id": seed.seed_id,
        "nearest_pattern_id": seed.pattern_id,
        "score": round(match.score, 3),
        "matches": [
            {
                "pattern_id": seed.pattern_id,
                "title": composition.title,
                "score": round(match.score, 3),
                "matched": list(match.matched_capabilities),
            }
        ],
        "coach_question": None,
        "nearest_build_id": match.build_id,
        "nearest_build_title": match.title,
        "nearest_build_score": round(match.score, 3),
        "nearest_build_availability": round(match.availability, 3),
    }
    fallback_text = text if match.build_id != named.build_id else None
    return replace(chosen, describe=mapping, extend_text=fallback_text)


def _family_describe(
    session: BuildLabSession,
    text: str,
    pack: ContentPack,
    family: FamilyMatch,
) -> BuildLabSession | None:
    composition = resolve_composition(
        pack, family.seed_id, session.request.session_number
    )
    if composition is None:
        return None
    seed = composition.to_seed()
    chosen = _choose(session, seed, pack)
    mapping: dict[str, object] = {
        "status": "matched",
        "text": text,
        "pattern_id": seed.pattern_id,
        "seed_id": seed.seed_id,
        "nearest_pattern_id": seed.pattern_id,
        "score": 1.0,
        "matches": [
            {
                "pattern_id": seed.pattern_id,
                "title": family.composition_title,
                "score": 1.0,
                "matched": list(family.matched),
            }
        ],
        "coach_question": None,
        "family_id": family.family_id,
    }
    return replace(chosen, describe=mapping, extend_text=None)


def _describe(session: BuildLabSession, text: str, pack: ContentPack) -> BuildLabSession:
    described = _describe_decision(session, text, pack)
    if described.describe is None:
        return described
    mapping = dict(described.describe)
    grounded_candidates = rank_grounded_games(
        text,
        session.request.inventory,
        session.request.learner,
        session_number=session.request.session_number,
        limit=5,
    )
    mapping["ranking"] = [
        {
            "candidate_id": game.segment.blueprint.blueprint_id,
            "build_id": game.segment.build_id,
            "title": game.segment.build_title,
            "score": round(game.segment.score, 3),
            "pages": list(game.segment.pages),
            "matched_capabilities": list(
                game.segment.matched_capabilities
            ),
            "matched_families": list(game.segment.matched_families),
            "summary": game.segment.blueprint.summary,
            "goal": game.segment.blueprint.goal,
            "rules": list(game.segment.blueprint.rules),
            "parts": [
                {
                    "part_id": part.part_id,
                    "name": part.name,
                    "quantity": part.quantity,
                    "color": part.color,
                    "role": part.role,
                    "confidence_band": part.confidence_band,
                }
                for part in game.segment.blueprint.parts
            ],
            "steps": [
                {
                    "step_id": step.step_id,
                    "instruction": step.instruction,
                    "verification": step.verification,
                }
                for step in game.segment.blueprint.steps
            ],
            "test_instruction": game.segment.blueprint.test_instruction,
            "test_verification": game.segment.blueprint.test_verification,
            "requirements": [
                {
                    "requirement_id": requirement.requirement_id,
                    "part_id": requirement.part_id,
                    "label": requirement.label,
                    "quantity": requirement.quantity,
                    "chosen_candidate_id": requirement.chosen_candidate_id,
                    "draw_line": requirement.draw_line,
                    "missing": requirement.missing,
                    "candidates": [
                        {
                            "candidate_id": candidate.candidate_id,
                            "kind": candidate.kind,
                            "label": candidate.label,
                            "part_id": candidate.part_id,
                            "tier": candidate.tier,
                            "quantity_available": candidate.quantity_available,
                            "quantity_unit": candidate.quantity_unit,
                            "stock_basis": candidate.stock_basis,
                            "confidence_band": candidate.confidence_band,
                            "blocked_reason": candidate.blocked_reason,
                        }
                        for candidate in requirement.candidates
                    ],
                }
                for requirement in game.plan.requirements
            ],
        }
        for game in grounded_candidates
    ]
    mapping["candidate_selection"] = {
        "status": "pending",
        "owner": "reasoning_layer",
        "select_by": "candidate_id",
        "must_not_merge_candidates": True,
        "provisional_session_seed_id": described.draft.seed_id,
    }
    return replace(described, describe=mapping)


def _describe_decision(
    session: BuildLabSession, text: str, pack: ContentPack
) -> BuildLabSession:
    specific = specific_build_match(
        text, inventory=session.request.inventory
    )
    if specific is not None and authored_composition_for_build(
        pack, specific.build_id
    ) is None:
        by_name = _specific_describe(session, text, pack, specific)
        if by_name is not None:
            return by_name
    if specific is None:
        family = match_family(
            text,
            pack,
            session.request.inventory,
            session.request.session_number,
            viable_build=is_groundable_build,
        )
        if family is not None:
            by_family = _family_describe(session, text, pack, family)
            if by_family is not None:
                return by_family
    result = describe_text(text, pack)
    if result.status == "novel":
        composition, match = nearest_composition(
            text, pack, session.request.inventory
        )
        if composition is None and match is not None:
            composition = composition_for_build(
                match.build_id, session.request.session_number
            )
        if composition is not None:
            seed = composition.to_seed()
        else:
            seed = pack.seed(
                STORY_SEED if "team" in text.lower() else A_MAZE_SEED
            )
        chosen = _choose(session, seed, pack)
        mapping = result.as_mapping()
        mapping["nearest_pattern_id"] = seed.pattern_id
        if match is not None:
            mapping["nearest_build_id"] = match.build_id
            mapping["nearest_build_title"] = match.title
            mapping["nearest_build_score"] = round(match.score, 3)
            mapping["nearest_build_availability"] = round(
                match.availability, 3
            )
        return replace(chosen, describe=mapping, extend_text=text)
    if result.status == "ambiguous":
        return replace(
            session,
            state="coach_needed",
            question=None,
            describe=result.as_mapping(),
        )
    if result.seed_id is None:
        raise BuildLabError("content_invalid", "matched text has no seed")
    seed = pack.seed(result.seed_id)
    chosen = _choose(session, seed, pack)
    return replace(chosen, describe=result.as_mapping())


def _answer(session: BuildLabSession, action: BuildLabAction) -> BuildLabSession:
    if session.state != "shaping" or session.question is None:
        raise BuildLabError("invalid_action", "there is no turn to answer")
    question = session.question
    if action.choice_id is not None:
        if action.choice_id not in {choice.choice_id for choice in question.choices}:
            raise BuildLabError("invalid_action", "choice is not in this turn")
        answer = action.choice_id
    elif action.open_text and question.open_slot:
        answer = f"open:{action.open_text.strip()}"
    else:
        raise BuildLabError("invalid_action", "choose one of the offered choices")
    choice_path = (*session.choice_path, answer)
    pack = default_content_pack()
    if len(choice_path) >= session.turn_total:
        draft = replace(session.draft, choice_path=choice_path)
        return _with_plan(
            replace(
                session,
                state="ready",
                turn_index=session.turn_total,
                question=None,
                choice_path=choice_path,
                draft=draft,
            )
        )
    next_turn = session.turn_index + 1
    draft = replace(session.draft, choice_path=choice_path)
    updated = replace(
        session,
        turn_index=next_turn,
        question=_question(pack, draft, next_turn),
        choice_path=choice_path,
        draft=draft,
    )
    if len(choice_path) >= session.preview_after_turn:
        return _with_plan(updated)
    return updated


def _swap(session: BuildLabSession, action: BuildLabAction) -> BuildLabSession:
    if session.plan is None:
        raise BuildLabError("invalid_action", "there is no plan to swap")
    requirement_id = action.requirement_id
    candidate_id = action.candidate_id
    if not requirement_id or not candidate_id:
        raise BuildLabError("invalid_action", "swap needs a requirement and a candidate")
    requirement = next(
        (item for item in session.plan.requirements if item.requirement_id == requirement_id),
        None,
    )
    if requirement is None:
        raise BuildLabError("invalid_action", "unknown requirement")
    if candidate_id not in {candidate.candidate_id for candidate in requirement.candidates}:
        raise BuildLabError("invalid_action", "unknown candidate")
    material_choices = tuple(
        item for item in session.material_choices if item[0] != requirement_id
    ) + ((requirement_id, candidate_id),)
    draft = replace(
        session.draft,
        material_choices=material_choices,
        plan_version=max(1, session.draft.plan_version) + 1,
    )
    return _with_plan(
        replace(
            session,
            material_choices=material_choices,
            draft=draft,
            plan=None,
        )
    )


def _revise(session: BuildLabSession, action: BuildLabAction) -> BuildLabSession:
    if action.turn_index is None or action.turn_index < 1:
        raise BuildLabError("invalid_action", "revision needs a turn")
    if action.turn_index > len(session.choice_path):
        raise BuildLabError("invalid_action", "there is no earlier choice there")
    choice_path = session.choice_path[: action.turn_index - 1]
    pack = default_content_pack()
    draft = replace(
        session.draft,
        choice_path=choice_path,
        plan_id=None,
        plan_version=0,
        plan_hash=None,
    )
    updated = replace(
        session,
        state="shaping",
        turn_index=action.turn_index,
        question=_question(pack, draft, action.turn_index),
        choice_path=choice_path,
        draft=draft,
        plan=None,
    )
    if len(choice_path) >= session.preview_after_turn:
        return _with_plan(updated)
    return updated


def _resume(request: BuildLabRequest) -> BuildLabSession:
    draft = request.prior_draft
    if draft is None:
        raise BuildLabError("stale_draft", "resume needs a prior draft")
    pack = default_content_pack()
    turn_total = AGE_BAND_TURNS[draft.age_band]
    turn_index = min(len(draft.choice_path) + 1, turn_total)
    state: SessionState = (
        "ready" if len(draft.choice_path) >= turn_total else "shaping"
    )
    question = (
        None if state == "ready" else _question(pack, draft, turn_index)
    )
    session = BuildLabSession(
        session_id=request.session_id,
        request=request,
        state=state,
        turn_index=turn_index,
        turn_total=turn_total,
        preview_after_turn=2,
        suggestions=(),
        question=question,
        choice_path=draft.choice_path,
        material_choices=draft.material_choices,
        describe=None,
        draft=draft,
        plan=None,
    )
    if len(draft.choice_path) >= 2 or state == "ready":
        return _with_plan(session)
    return session


def start_session(request: BuildLabRequest) -> BuildLabSession:
    band = request.learner.effective_age_band
    turn_total = AGE_BAND_TURNS[band]
    if request.prior_draft is not None:
        return _resume(request)
    pack = default_content_pack()
    draft = _empty_draft(request, band)
    return BuildLabSession(
        session_id=request.session_id,
        request=request,
        state="suggesting",
        turn_index=0,
        turn_total=turn_total,
        preview_after_turn=2,
        suggestions=suggestions(pack),
        question=None,
        choice_path=(),
        material_choices=(),
        describe=None,
        draft=draft,
        plan=None,
    )


def apply_action(
    session: BuildLabSession, action: BuildLabAction
) -> BuildLabSession:
    pack = default_content_pack()
    if action.kind == "choose_suggestion":
        if not action.seed_id and not action.pattern_id:
            raise BuildLabError("invalid_action", "choose a suggestion first")
        seed = (
            pack.seed(action.seed_id)
            if action.seed_id
            else pack.seed_for_pattern(action.pattern_id or "")
        )
        return _choose(session, seed, pack)
    if action.kind == "describe_game":
        if not action.text or not action.text.strip():
            raise BuildLabError("invalid_action", "describe the game first")
        return _describe(session, action.text.strip(), pack)
    if action.kind == "answer_turn":
        return _answer(session, action)
    if action.kind == "swap_material":
        return _swap(session, action)
    if action.kind == "revise_turn":
        return _revise(session, action)
    raise BuildLabError("invalid_action", f"unknown action {action.kind!r}")
