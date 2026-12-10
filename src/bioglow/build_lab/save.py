"""Pure save payload handoff."""

from __future__ import annotations

from bioglow.build_lab.compose import plan_hash
from bioglow.build_lab.types import (
    BuildLabError,
    BuildLabSession,
    SavePayload,
    SaveSummary,
)


def build_save_payload(session: BuildLabSession) -> SavePayload:
    if session.state != "ready" or session.plan is None:
        raise BuildLabError("invalid_action", "save is only available when ready")
    plan = session.plan
    chosen = sum(
        1
        for requirement in plan.requirements
        if requirement.chosen_candidate_id is not None
    )
    summary = SaveSummary(
        plan_id=plan.plan_id,
        plan_version=plan.plan_version,
        plan_hash=plan_hash(plan),
        title=plan.title,
        purpose=plan.purpose,
        age_band=plan.age_band,
        session_number=plan.session.session_number,
        content_version=plan.content_version,
        inventory_snapshot_id=str(plan.inventory_snapshot.get("snapshot_id") or ""),
        requirement_count=len(plan.requirements),
        step_count=len(plan.steps),
        chosen_material_count=chosen,
        extra_count=sum(1 for idea in plan.extend if idea.extra),
        shortage_count=sum(
            1
            for requirement in plan.requirements
            if (requirement.missing or 0) > 0
        ),
        ask_coach_count=sum(
            1
            for resolution in plan.review.resolutions
            if resolution.reason_code is not None
        ),
    )
    return SavePayload(
        plan=plan,
        draft=session.draft,
        summary=summary,
        text_generation=None,
    )
