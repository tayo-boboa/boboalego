"""Compose the two reference Build Lab plans from reviewed artifacts.

A-Maze-Ing is build-backed. Session 8 Team Model is slide-backed and has no
build steps. Both are deterministic: the same draft, inventory, and content
version produce the same plan.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any, cast

from bioglow.build_lab.content import (
    ContentPack,
    default_content_pack,
    edge_list,
    load_parts,
    load_session_8_ontology,
    page_records,
)
from bioglow.build_lab.resolver import (
    RequirementSpec,
    ResolveResult,
    canonical_hash,
    resolve,
)
from bioglow.build_lab.types import (
    BuildDraft,
    BuildLabSession,
    BuildPlan,
    Diagnostic,
    DiscussionPrompt,
    EvidenceTier,
    ExtendIdea,
    Footprint,
    InventorySnapshot,
    LearnerProfile,
    Placement,
    PlanSession,
    Provenance,
    Requirement,
    Review,
    SafetyProfile,
    SourcedText,
    Step,
)

CROPS_PATH = Path(__file__).resolve().parents[3] / "data" / "ontology" / "build-step-crops.json"

ROLE_BY_PART = {
    "91405": "base_surface",
    "3702": "path_wall",
    "3703": "path_wall",
    "3010": "path_wall",
    "3004": "path_wall",
    "2654": "goal_seat",
    "54821": "token",
    "3003": "goal_marker",
}
REQ_ID_BY_PART = {
    "91405": "req-base",
    "3702": "req-wall",
    "3703": "req-side",
    "3010": "req-corner",
    "3004": "req-tab",
    "2654": "req-seat",
    "54821": "req-token",
}
def _pack_provenance(
    pack: ContentPack, fragment: str, tier: EvidenceTier = "build_backed"
) -> Provenance:
    return Provenance(
        klass="source_step",
        source_kind="content_pack",
        locator={
            "pack_id": pack.pack_id,
            "content_version": pack.version,
            "fragment_id": fragment,
            "chunk_id": f"{pack.pack_id}#{fragment}",
            "hash": canonical_hash({"fragment_id": fragment, "version": pack.version}),
        },
        review_state="reviewed",
        approval_state="approved",
        rights_status="provided",
        badge="Reviewed",
        evidence_tier=tier,
    )


def _page_provenance(record: Mapping[str, Any]) -> Provenance:
    provenance = cast(Mapping[str, Any], record.get("provenance") or {})
    return Provenance(
        klass="source_step",
        source_kind="build_guide",
        locator={
            "source_path": provenance.get("guide_path"),
            "source_pdf": provenance.get("source_pdf"),
            "pdf_page": provenance.get("pdf_page"),
            "printed_page": provenance.get("printed_page"),
            "step_key": str(record.get("step") or ""),
            "step_id": str(record["record_id"]),
            "chunk_id": f"{record['record_id']}#semantic",
            "hash": canonical_hash(record),
        },
        review_state=str(record.get("review_state") or "reviewed"),
        approval_state=str(record.get("approval_state") or "approved"),
        rights_status=str(record.get("rights_status") or "provided"),
        badge="Reviewed",
        evidence_tier="build_backed",
    )


def _household_provenance(household_id: str) -> Provenance:
    return Provenance(
        klass="household_recipe",
        source_kind=None,
        locator={
            "household_id": household_id,
            "recipe_version": "1.0",
            "clearance_id": "household-recipes-original-v1",
        },
        review_state="cleared",
        approval_state=None,
        rights_status=None,
        badge="Cleared",
        evidence_tier="build_backed",
    )


def _slide_provenance(unit: Mapping[str, Any]) -> Provenance:
    locator = cast(Mapping[str, Any], unit.get("locator") or {})
    return Provenance(
        klass="source_step",
        source_kind="slide",
        locator={
            "source_id": unit.get("source_id"),
            "slide": locator.get("slide"),
            "chunk_id": locator.get("chunk_id"),
            "hash": canonical_hash(unit),
        },
        review_state=str(unit.get("review_state") or "reviewed"),
        approval_state="approved",
        rights_status="provided",
        badge="Reviewed",
        evidence_tier="slide_backed",
    )


def _page_unit_provenance(unit: Mapping[str, Any]) -> Provenance:
    locator = cast(Mapping[str, Any], unit.get("locator") or {})
    return Provenance(
        klass="source_step",
        source_kind="slide",
        locator={
            "source_id": unit.get("source_id"),
            "page": locator.get("page"),
            "page_span": locator.get("page_span"),
            "chunk_id": locator.get("chunk_id"),
            "hash": canonical_hash(unit),
        },
        review_state=str(unit.get("review_state") or "reviewed"),
        approval_state="approved",
        rights_status="provided",
        badge="Reviewed",
        evidence_tier="slide_backed",
    )


def _footprint(name: str | None) -> Footprint | None:
    if not name:
        return None
    import re

    match = re.search(r"(\d+)\s*[x×]\s*(\d+)", name)
    if not match:
        return None
    return Footprint(width=int(match.group(1)), depth=int(match.group(2)))


def _crop_for(record_id: str) -> str | None:
    try:
        raw = json.loads(CROPS_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    for crop in raw.get("crops", []):
        if crop.get("record_id") == record_id and crop.get("status") == "ok":
            return str(crop.get("crop_path"))
    return None


def _a_maze_requirement_specs(pack: ContentPack) -> list[RequirementSpec]:
    pages = page_records("a-maze-ing")
    aggregated: dict[tuple[str, str], dict[str, Any]] = {}
    for record_id in [f"a-maze-ing#p00{i}" for i in range(1, 6)]:
        record = pages.get(record_id)
        if not record:
            continue
        for candidate in record.get("part_candidates") or []:
            part_id = candidate.get("candidate_design_id")
            if not part_id:
                continue
            colour = str(candidate.get("candidate_colour") or "unknown")
            key = (str(part_id), colour)
            entry = aggregated.setdefault(
                key,
                {
                    "part_id": str(part_id),
                    "part_name": str(candidate.get("candidate_name") or part_id),
                    "label": f"{colour} {candidate.get('candidate_name') or part_id}",
                    "quantity": 0,
                    "color": colour.lower().replace(" ", "_"),
                    "confidence": candidate.get("confidence_band"),
                    "record": record,
                },
            )
            entry["quantity"] += int(candidate.get("quantity") or 0)
    specs: list[RequirementSpec] = []
    for (part_id, _colour), entry in sorted(aggregated.items(), key=lambda item: item[0]):
        req_id = REQ_ID_BY_PART.get(part_id)
        if req_id is None:
            continue
        source_record = cast(Mapping[str, Any], entry["record"])
        specs.append(
            RequirementSpec(
                requirement_id=req_id,
                role=ROLE_BY_PART[part_id],
                part_id=part_id,
                part_name=entry["part_name"],
                label=entry["label"],
                quantity=int(entry["quantity"]),
                color=entry["color"],
                color_critical=False,
                footprint=_footprint(entry["part_name"]),
                confidence_band=entry["confidence"],
                provenance=(_page_provenance(source_record),),
            )
        )
    # The token and the two marker primitives are content-pack requirements.
    for req_id, part_id, role, colour, fragment in (
        ("req-token", "54821", "token", "red", "primitive-token"),
        ("req-start", "3003", "start_marker", "green", "primitive-start-marker-01"),
        ("req-goal", "3003", "goal_marker", "red", "primitive-goal-marker-01"),
    ):
        provenance = _pack_provenance(pack, fragment)
        specs.append(
            RequirementSpec(
                requirement_id=req_id,
                role=role,
                part_id=part_id,
                part_name="Zamor ball" if part_id == "54821" else "2 x 2 brick",
                label="Rolling token" if part_id == "54821" else f"{colour.title()} start marker"
                if role == "start_marker"
                else f"{colour.title()} goal marker",
                quantity=1,
                color=colour,
                color_critical=role != "token",
                footprint=Footprint(2, 2) if part_id == "3003" else None,
                confidence_band="below_threshold" if part_id == "54821" else "answer",
                provenance=(provenance,),
            )
        )
    return specs


def _a_maze_steps(
    pack: ContentPack,
    requirements: tuple[Requirement, ...],
) -> tuple[Step, ...]:
    pages = page_records("a-maze-ing")
    steps: list[Step] = []
    order = 1
    for page_number in range(1, 6):
        record_id = f"a-maze-ing#p00{page_number}"
        record = pages.get(record_id)
        if not record:
            continue
        page_req_ids: list[str] = []
        for req in requirements:
            if req.part_id and any(
                str(candidate.get("candidate_design_id")) == req.part_id
                for candidate in record.get("part_candidates") or []
            ):
                page_req_ids.append(req.requirement_id)
        action = cast(Mapping[str, Any], record.get("spatial_action") or {})
        instructions = cast(list[str], action.get("instructions") or [])
        verification = cast(list[str], record.get("verification") or [])
        steps.append(
            Step(
                step_id=f"{record_id}-step",
                order=order,
                phase="base" if page_number in (1, 4) else "walls",
                sub_build=None,
                instruction=instructions[0] if instructions else str(record.get("title") or ""),
                action="place",
                placement=None,
                placement_text="Follow the picture.",
                requirement_ids=tuple(page_req_ids),
                verification=(
                    verification[0]
                    if verification
                    else "The part sits where the picture shows."
                ),
                source_pages=(page_number,),
                image=_crop_for(record_id),
                provenance=(_page_provenance(record),),
            )
        )
        order += 1
    start_placement = Placement(0, 14, 2, 2, 1, 0, "stud", None)
    goal_placement = Placement(30, 0, 2, 2, 1, 0, "stud", None)
    steps.extend(
        [
            Step(
                step_id="primitive-start-marker",
                order=order,
                phase="goal",
                sub_build=None,
                instruction="Place the green start marker at the near-left corner.",
                action="place",
                placement=start_placement,
                placement_text="At the near-left corner, inside the walls.",
                requirement_ids=("req-start",),
                verification="The marker sits inside the walls.",
                source_pages=(),
                image=None,
                provenance=(_pack_provenance(pack, "primitive-start-marker-01"),),
            ),
            Step(
                step_id="primitive-goal-marker",
                order=order + 1,
                phase="goal",
                sub_build=None,
                instruction="Place the red goal marker inside the far-right corner.",
                action="place",
                placement=goal_placement,
                placement_text="At the far-right corner, inside the walls.",
                requirement_ids=("req-goal",),
                verification="The marker sits inside the walls.",
                source_pages=(),
                image=None,
                provenance=(_pack_provenance(pack, "primitive-goal-marker-01"),),
            ),
            Step(
                step_id="household-token",
                order=order + 2,
                phase="test",
                sub_build=None,
                instruction="Maker idea: bottle cap — one cap. It rolls; it does not click.",
                action="place",
                placement=None,
                placement_text=None,
                requirement_ids=("req-token",),
                verification="The cap rolls freely along the path.",
                source_pages=(),
                image=None,
                provenance=(_household_provenance("hh-bottle-cap"),),
            ),
            Step(
                step_id="test-run",
                order=order + 3,
                phase="test",
                sub_build=None,
                instruction="Roll the cap from the start to the goal without crossing a wall.",
                action="test",
                placement=None,
                placement_text=None,
                requirement_ids=("req-token",),
                verification="The cap reaches the goal.",
                source_pages=(),
                image=None,
                provenance=(_pack_provenance(pack, "path-maze-test-01"),),
            ),
        ]
    )
    return tuple(steps)


def _compose_a_maze(
    pack: ContentPack,
    seed_id: str,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    draft: BuildDraft,
    material_choices: Mapping[str, str],
) -> BuildPlan:
    seed = pack.seed(seed_id)
    specs = _a_maze_requirement_specs(pack)
    result: ResolveResult = resolve(
        specs,
        inventory,
        child,
        material_choices,
        edge_list(),
        _colour_index(),
        pack.household,
    )
    steps = _a_maze_steps(pack, result.requirements)
    summary = SourcedText(
        text=seed.summary,
        speech=seed.summary,
        provenance=(_page_provenance(page_records("a-maze-ing")["a-maze-ing#p001"]),),
    )
    goal = SourcedText(
        text=seed.goal,
        speech=seed.goal,
        provenance=(_pack_provenance(pack, "path-maze-goal"),),
    )
    rules = tuple(
        SourcedText(text=rule, speech=rule, provenance=(_pack_provenance(pack, "path-maze-rules"),))
        for rule in seed.rules
    )
    plan_id = canonical_hash(
        {
            "session_number": draft.session_number,
            "activity_pattern_id": seed.pattern_id,
            "age_band": draft.age_band,
            "choice_path": list(draft.choice_path),
            "content_version": pack.version,
        }
    )
    plan = BuildPlan(
        schema_version="1.0",
        plan_id=plan_id,
        plan_version=draft.plan_version,
        content_version=pack.version,
        purpose=draft.purpose,
        activity_pattern_id=seed.pattern_id,
        seed_id=seed.seed_id,
        age_band=draft.age_band,
        title=seed.title,
        summary=summary,
        session=PlanSession(
            session_number=seed.session_number,
            title="Canopy Connections" if seed.session_number == 1 else "Science Helpers",
            core_values=("discovery", "fun"),
        ),
        goal=goal,
        rules=rules,
        requirements=result.requirements,
        steps=steps,
        allocations=result.allocations,
        diagnostics=(
            Diagnostic(
                symptom="The cap stops at the middle seam.",
                cause="The two base plates are not pressed together.",
                check="Press along the seam; both plates should be flat.",
            ),
        ),
        safety=(
            SafetyProfile(
                hazards=("small part",),
                supervision="coach",
                mitigations=("Keep it away from children under 3.",),
                age_floor="builder",
            ),
        ),
        inventory_snapshot={
            "snapshot_id": inventory.snapshot_id,
            "source": inventory.source,
        },
        review=Review(
            review_state="reviewed",
            approval_state="approved",
            rights_status="provided",
            resolutions=result.resolutions,
        ),
        evidence_tier="build_backed",
    )
    return plan


def _colour_index() -> dict[str, frozenset[str]]:
    colours: dict[str, set[str]] = {}
    for row in load_parts().get("rows", []):
        part_id = row.get("candidate_design_id")
        colour = row.get("candidate_colour")
        if part_id and colour:
            colours.setdefault(str(part_id), set()).add(
                str(colour).lower().replace(" ", "_")
            )
    return {part: frozenset(values) for part, values in colours.items()}


def _unit_by_id(units: list[Mapping[str, Any]], unit_id: str) -> Mapping[str, Any]:
    for unit in units:
        if unit.get("unit_id") == unit_id:
            return unit
    raise KeyError(unit_id)


def _compose_session_8(
    pack: ContentPack,
    seed_id: str,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    draft: BuildDraft,
) -> BuildPlan:
    seed = pack.seed(seed_id)
    ontology = load_session_8_ontology()
    units = cast(list[Mapping[str, Any]], ontology.get("units") or [])
    slide = _unit_by_id(units, "slides-8#s07")
    page22 = _unit_by_id(units, "student-engineering-book#p022")
    page23 = _unit_by_id(units, "student-engineering-book#p023")
    provenance = (
        _slide_provenance(slide),
        _page_unit_provenance(page22),
        _page_unit_provenance(page23),
    )
    prompt_text = "Draw your team model on page 22. Check the requirements on page 23."
    goal = SourcedText(
        text=seed.goal,
        speech=seed.goal,
        provenance=(_slide_provenance(slide),),
    )
    rules = tuple(
        SourcedText(text=rule, speech=rule, provenance=(_slide_provenance(slide),))
        for rule in seed.rules
    )
    plan_id = canonical_hash(
        {
            "session_number": draft.session_number,
            "activity_pattern_id": seed.pattern_id,
            "age_band": draft.age_band,
            "choice_path": list(draft.choice_path),
            "content_version": pack.version,
        }
    )
    return BuildPlan(
        schema_version="1.0",
        plan_id=plan_id,
        plan_version=draft.plan_version,
        content_version=pack.version,
        purpose=draft.purpose,
        activity_pattern_id=seed.pattern_id,
        seed_id=seed.seed_id,
        age_band=draft.age_band,
        title=seed.title,
        summary=SourcedText(
            text=seed.summary,
            speech=seed.summary,
            provenance=(_slide_provenance(slide),),
        ),
        session=PlanSession(
            session_number=8,
            title="Team Model",
            core_values=("inclusion", "impact"),
        ),
        goal=goal,
        rules=rules,
        requirements=(),
        steps=(),
        allocations=(),
        diagnostics=(),
        safety=(),
        inventory_snapshot={
            "snapshot_id": inventory.snapshot_id,
            "source": inventory.source,
        },
        review=Review(
            review_state="reviewed",
            approval_state="approved",
            rights_status="provided",
        ),
        prompts=(
            DiscussionPrompt(
                prompt_id="prompt-team-model",
                turn="notice",
                text=SourcedText(
                    text=prompt_text,
                    speech=prompt_text,
                    provenance=provenance,
                ),
                coach_note="A model-design discussion, not a build instruction.",
            ),
        ),
        evidence_tier="slide_backed",
    )


def compose_plan(session: BuildLabSession) -> BuildPlan:
    pack = default_content_pack()
    seed = pack.seed(session.draft.seed_id)
    inventory = session.request.inventory
    child = session.request.learner
    if seed.seed_id == "seed-path-maze-a-maze-ing":
        plan = _compose_a_maze(
            pack,
            seed.seed_id,
            inventory,
            child,
            session.draft,
            dict(session.material_choices),
        )
    else:
        plan = _compose_session_8(
            pack,
            seed.seed_id,
            inventory,
            child,
            session.draft,
        )
    if session.extend_text:
        plan = replace(
            plan,
            extend=(
                ExtendIdea(
                    idea_id="extra-1",
                    text=session.extend_text,
                    extra=True,
                    applies_to_step_id=None,
                    replaces=False,
                    provenance=(
                        Provenance(
                            klass="child_extra",
                            source_kind=None,
                            locator={
                                "plan_id": plan.plan_id,
                                "draft_id": session.draft.draft_id,
                                "created_by": "child",
                            },
                            review_state=None,
                            approval_state=None,
                            rights_status=None,
                            badge="Extra",
                            evidence_tier=plan.evidence_tier,
                        ),
                    ),
                ),
            ),
        )
    return plan


def plan_hash(plan: BuildPlan) -> str:
    return canonical_hash(asdict(plan))
