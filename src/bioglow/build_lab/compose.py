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
    load_session_4_6_7_ontology,
    load_session_8_ontology,
    page_records,
    part_rows,
)
from bioglow.build_lab.resolver import (
    RequirementSpec,
    ResolveResult,
    canonical_hash,
    resolve,
)
from bioglow.build_lab.types import (
    BuildDraft,
    BuildLabError,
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


def _compose_treehouse(
    pack: ContentPack,
    seed_id: str,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    draft: BuildDraft,
) -> BuildPlan:
    seed = pack.seed(seed_id)
    units = cast(
        list[Mapping[str, Any]],
        load_session_4_6_7_ontology().get("units") or [],
    )
    slide = next(unit for unit in units if unit.get("unit_id") == "slides-4#s01")
    provenance = _slide_provenance(slide)

    def content(fragment: str) -> Provenance:
        return _pack_provenance(pack, fragment)

    specs = [
        RequirementSpec(
            requirement_id="req-base",
            role="base",
            part_id="91405",
            part_name="Plate 16 x 16",
            label="White 16 x 16 base plate",
            quantity=1,
            color="white",
            color_critical=False,
            footprint=Footprint(16, 16),
            confidence_band="answer",
            provenance=(content("treehouse-base-01"),),
        ),
        RequirementSpec(
            requirement_id="req-post",
            role="tower",
            part_id="3001",
            part_name="Brick 2 x 4",
            label="Four green 2 x 4 bricks",
            quantity=4,
            color="green",
            color_critical=False,
            footprint=Footprint(2, 4),
            confidence_band="answer",
            provenance=(content("treehouse-post-01"),),
        ),
        RequirementSpec(
            requirement_id="req-platform",
            role="platform",
            part_id="41539",
            part_name="Plate 8 x 8",
            label="One green 8 x 8 platform",
            quantity=1,
            color="green",
            color_critical=False,
            footprint=Footprint(8, 8),
            confidence_band="answer",
            provenance=(content("treehouse-platform-01"),),
        ),
        RequirementSpec(
            requirement_id="req-rail",
            role="railing",
            part_id="3010",
            part_name="Brick 1 x 4",
            label="Four brown 1 x 4 bricks",
            quantity=4,
            color="brown",
            color_critical=False,
            footprint=Footprint(1, 4),
            confidence_band="answer",
            provenance=(content("treehouse-rail-01"),),
        ),
    ]
    result = resolve(
        specs,
        inventory,
        child,
        {},
        edge_list(),
        _colour_index(),
        pack.household,
    )
    steps = (
        Step(
            step_id="treehouse-base",
            order=1,
            phase="base",
            sub_build=None,
            instruction="Place the white 16 x 16 base plate flat.",
            action="place",
            placement=Placement(0, 0, 16, 16, 0, 0, "stud", None),
            placement_text="At the centre of the table.",
            requirement_ids=("req-base",),
            verification="The base sits flat and does not rock.",
            source_pages=(),
            image=None,
            provenance=(content("treehouse-base-step-01"),),
        ),
        Step(
            step_id="treehouse-posts",
            order=2,
            phase="walls",
            sub_build=None,
            instruction="Place a 2 x 4 brick at each corner to make four posts.",
            action="place",
            placement=None,
            placement_text="At the four corners of the base.",
            requirement_ids=("req-post",),
            verification="The four posts are at the corners and the same height.",
            source_pages=(),
            image=None,
            provenance=(content("treehouse-post-step-01"),),
        ),
        Step(
            step_id="treehouse-platform",
            order=3,
            phase="walls",
            sub_build=None,
            instruction="Place the 8 x 8 platform on top of the four posts.",
            action="place",
            placement=Placement(4, 4, 8, 8, 1, 0, "stud", None),
            placement_text="In the middle, on top of the posts.",
            requirement_ids=("req-platform",),
            verification="The platform is level and rests on all four posts.",
            source_pages=(),
            image=None,
            provenance=(content("treehouse-platform-step-01"),),
        ),
        Step(
            step_id="treehouse-rails",
            order=4,
            phase="walls",
            sub_build=None,
            instruction="Add the 1 x 4 bricks around the platform, leaving one side open.",
            action="place",
            placement=None,
            placement_text="Around the platform, with one side open.",
            requirement_ids=("req-rail",),
            verification="The rails leave an opening for the treehouse door.",
            source_pages=(),
            image=None,
            provenance=(content("treehouse-rail-step-01"),),
        ),
        Step(
            step_id="treehouse-test",
            order=5,
            phase="test",
            sub_build=None,
            instruction="Let go and count to three. Does the treehouse stand?",
            action="test",
            placement=None,
            placement_text=None,
            requirement_ids=("req-platform",),
            verification="The treehouse stands for three seconds.",
            source_pages=(),
            image=None,
            provenance=(content("treehouse-test-01"),),
        ),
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
            provenance=(provenance,),
        ),
        session=PlanSession(
            session_number=4,
            title="Treehouse Camp",
            core_values=("innovation", "fun"),
        ),
        goal=SourcedText(
            text=seed.goal,
            speech=seed.goal,
            provenance=(provenance,),
        ),
        rules=tuple(
            SourcedText(text=rule, speech=rule, provenance=(provenance,))
            for rule in seed.rules
        ),
        requirements=result.requirements,
        steps=steps,
        allocations=result.allocations,
        diagnostics=(
            Diagnostic(
                symptom="The treehouse tips over.",
                cause="The base is too small for the tower.",
                check="Use the 16 x 16 base and put the posts near the corners.",
            ),
        ),
        safety=(
            SafetyProfile(
                hazards=("small parts",),
                supervision="coach",
                mitigations=("No adhesive; keep the model on the table.",),
                age_floor="sprout",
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
        prompts=(
            DiscussionPrompt(
                prompt_id="prompt-treehouse-wildlife",
                turn="notice",
                text=SourcedText(
                    text="What would a treehouse need so a scientist could watch wildlife?",
                    speech="What would a treehouse need so a scientist could watch wildlife?",
                    provenance=(provenance,),
                ),
                coach_note="A lesson discussion, not a build instruction.",
            ),
        ),
        evidence_tier="lesson_backed",
    )


def _compose_crane(
    pack: ContentPack,
    seed_id: str,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    draft: BuildDraft,
) -> BuildPlan:
    seed = pack.seed(seed_id)

    def content(fragment: str) -> Provenance:
        return _pack_provenance(pack, fragment)

    specs = [
        RequirementSpec(
            requirement_id="req-base",
            role="base",
            part_id="91405",
            part_name="Plate 16 x 16",
            label="White 16 x 16 base plate",
            quantity=1,
            color="white",
            color_critical=False,
            footprint=Footprint(16, 16),
            confidence_band="answer",
            provenance=(content("crane-base-01"),),
        ),
        RequirementSpec(
            requirement_id="req-pivot",
            role="pivot",
            part_id="3001",
            part_name="Brick 2 x 4",
            label="Two red 2 x 4 pivot posts",
            quantity=2,
            color="red",
            color_critical=False,
            footprint=Footprint(2, 4),
            confidence_band="answer",
            provenance=(content("crane-pivot-01"),),
        ),
        RequirementSpec(
            requirement_id="req-arm",
            role="arm",
            part_id="3703",
            part_name="Technic Brick 1 x 16",
            label="One red 1 x 16 lever arm",
            quantity=1,
            color="red",
            color_critical=False,
            footprint=Footprint(1, 16),
            confidence_band="answer",
            provenance=(content("crane-arm-01"),),
        ),
        RequirementSpec(
            requirement_id="req-load",
            role="load",
            part_id="73843",
            part_name="Brick Special 2 x 6 x 2 Weight",
            label="Black counterweight",
            quantity=1,
            color="black",
            color_critical=False,
            footprint=Footprint(2, 6),
            confidence_band="answer",
            provenance=(content("crane-load-01"),),
        ),
        RequirementSpec(
            requirement_id="req-target",
            role="target",
            part_id="3021",
            part_name="Plate 2 x 3",
            label="Yellow target plate",
            quantity=1,
            color="yellow",
            color_critical=False,
            footprint=Footprint(2, 3),
            confidence_band="answer",
            provenance=(content("crane-target-01"),),
        ),
    ]
    result = resolve(
        specs,
        inventory,
        child,
        {},
        edge_list(),
        _colour_index(),
        pack.household,
    )
    steps = (
        Step(
            step_id="crane-base",
            order=1,
            phase="base",
            sub_build=None,
            instruction="Place the white 16 x 16 base plate flat.",
            action="place",
            placement=Placement(0, 0, 16, 16, 0, 0, "stud", None),
            placement_text="At the centre of the table.",
            requirement_ids=("req-base",),
            verification="The base sits flat and does not rock.",
            source_pages=(),
            image=None,
            provenance=(content("crane-base-step-01"),),
        ),
        Step(
            step_id="crane-pivot",
            order=2,
            phase="walls",
            sub_build=None,
            instruction="Stand the two 2 x 4 bricks upright at the centre to make the pivot.",
            action="place",
            placement=None,
            placement_text="At the centre of the base, with a gap for the arm.",
            requirement_ids=("req-pivot",),
            verification="The two posts are upright and the gap fits the arm.",
            source_pages=(),
            image=None,
            provenance=(content("crane-pivot-step-01"),),
        ),
        Step(
            step_id="crane-arm",
            order=3,
            phase="walls",
            sub_build=None,
            instruction=(
                "Lay the 1 x 16 beam across the pivot so the long end points at "
                "the target."
            ),
            action="place",
            placement=None,
            placement_text="Across the pivot, with the long end toward the target.",
            requirement_ids=("req-arm",),
            verification="The beam rests on the pivot and tilts freely.",
            source_pages=(),
            image=None,
            provenance=(content("crane-arm-step-01"),),
        ),
        Step(
            step_id="crane-load",
            order=4,
            phase="walls",
            sub_build=None,
            instruction="Place the black counterweight on the short end of the beam.",
            action="place",
            placement=None,
            placement_text="On the short end, close to the pivot.",
            requirement_ids=("req-load",),
            verification="The load sits on the short end and the long end rises.",
            source_pages=(),
            image=None,
            provenance=(content("crane-load-step-01"),),
        ),
        Step(
            step_id="crane-target",
            order=5,
            phase="goal",
            sub_build=None,
            instruction="Place the yellow target plate beyond the long end of the beam.",
            action="place",
            placement=None,
            placement_text="Beyond the long end, on the table.",
            requirement_ids=("req-target",),
            verification="The target is in front of the long end.",
            source_pages=(),
            image=None,
            provenance=(content("crane-target-step-01"),),
        ),
        Step(
            step_id="crane-test",
            order=6,
            phase="test",
            sub_build=None,
            instruction="Press the long end down once. Does the load lift and drop on the target?",
            action="test",
            placement=None,
            placement_text=None,
            requirement_ids=("req-target",),
            verification="The load leaves the beam and lands on the target.",
            source_pages=(),
            image=None,
            provenance=(content("crane-test-01"),),
        ),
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
            provenance=(content("crane-summary-01"),),
        ),
        session=PlanSession(
            session_number=5,
            title="Science Helpers",
            core_values=("discovery", "impact"),
        ),
        goal=SourcedText(
            text=seed.goal,
            speech=seed.goal,
            provenance=(content("crane-goal-01"),),
        ),
        rules=tuple(
            SourcedText(text=rule, speech=rule, provenance=(content("crane-rules-01"),))
            for rule in seed.rules
        ),
        requirements=result.requirements,
        steps=steps,
        allocations=result.allocations,
        diagnostics=(
            Diagnostic(
                symptom="The load does not lift.",
                cause="The load is too close to the pivot.",
                check="Move the load to the short end and press the long end again.",
            ),
        ),
        safety=(
            SafetyProfile(
                hazards=("small parts",),
                supervision="coach",
                mitigations=("No adhesive; keep the model on the table.",),
                age_floor="sprout",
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
        prompts=(
            DiscussionPrompt(
                prompt_id="prompt-crane-load",
                turn="notice",
                text=SourcedText(
                    text="How can a lever help lift a heavy load?",
                    speech="How can a lever help lift a heavy load?",
                    provenance=(content("crane-prompt-01"),),
                ),
                coach_note="A lever discussion, not a build instruction.",
            ),
        ),
        evidence_tier="build_backed",
    )


def _compose_penalty(
    pack: ContentPack,
    seed_id: str,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    draft: BuildDraft,
) -> BuildPlan:
    plan = _compose_a_maze(pack, seed_id, inventory, child, draft, {})
    steps = []
    for step in plan.steps:
        if step.step_id == "test-run":
            steps.append(
                replace(
                    step,
                    instruction=(
                        "Kick the ball around the path and into the hole "
                        "without crossing a wall."
                    ),
                    verification="The ball drops into the hole.",
                )
            )
        else:
            steps.append(step)
    return replace(plan, steps=tuple(steps))


def _compose_crane_levers(
    pack: ContentPack,
    seed_id: str,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    draft: BuildDraft,
) -> BuildPlan:
    seed = pack.seed(seed_id)
    pages = page_records("levers")
    rows = part_rows("levers")
    reference = pages["levers#p001"]
    role_by_part = {
        "73843": "load",
        "2780": "pivot",
        "3713": "pivot",
        "3673": "pivot",
        "42136": "pivot",
        "4032a": "pivot",
        "3703": "launcher",
        "3702": "launcher",
        "3700": "launcher",
        "3701": "launcher",
        "3001": "launcher",
        "3069": "launcher",
        "2431": "launcher",
        "3020": "base",
        "3022": "base",
    }
    aggregated: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        part_id = str(row.get("candidate_design_id") or "")
        if not part_id:
            continue
        colour = str(row.get("candidate_colour") or "unknown")
        key = (part_id, colour)
        entry = aggregated.setdefault(
            key,
            {
                "part_id": part_id,
                "part_name": str(row.get("candidate_name") or part_id),
                "quantity": 0,
                "color": colour.lower().replace(" ", "_"),
                "confidence": row.get("confidence_band"),
                "role": role_by_part.get(part_id, "part"),
            },
        )
        entry["quantity"] += int(row.get("quantity") or 0)
    specs = [
        RequirementSpec(
            requirement_id=f"req-{part_id}-{index}",
            role=str(entry["role"]),
            part_id=part_id,
            part_name=str(entry["part_name"]),
            label=f"{entry['quantity']}× {entry['color']} {entry['part_name']}",
            quantity=int(entry["quantity"]),
            color=str(entry["color"]),
            color_critical=False,
            footprint=_footprint(str(entry["part_name"])),
            confidence_band=entry["confidence"],
            provenance=(_page_provenance(reference),),
        )
        for index, ((part_id, _colour), entry) in enumerate(
            sorted(aggregated.items()), start=1
        )
    ]
    specs.append(
        RequirementSpec(
            requirement_id="req-target",
            role="target",
            part_id="3021",
            part_name="Plate 2 x 3",
            label="Yellow target plate",
            quantity=1,
            color="yellow",
            color_critical=False,
            footprint=Footprint(2, 3),
            confidence_band="answer",
            provenance=(_pack_provenance(pack, "crane-target-01"),),
        )
    )
    result = resolve(
        specs,
        inventory,
        child,
        {},
        edge_list(),
        _colour_index(),
        pack.household,
    )
    steps: list[Step] = []
    order = 1
    for page_number in range(2, 11):
        record = pages.get(f"levers#p{page_number:03d}")
        if not record:
            continue
        instructions = cast(
            list[str],
            (record.get("spatial_action") or {}).get("instructions") or [],
        )
        verification = cast(list[str], record.get("verification") or [])
        steps.append(
            Step(
                step_id=f"{record['record_id']}-step",
                order=order,
                phase="base" if page_number <= 3 else "walls",
                sub_build=None,
                instruction=(
                    instructions[0]
                    if instructions
                    else str(record.get("title") or "")
                ),
                action="place",
                placement=None,
                placement_text="Follow the picture.",
                requirement_ids=(),
                verification=(
                    verification[0]
                    if verification
                    else "The parts match the picture."
                ),
                source_pages=(page_number,),
                image=_crop_for(str(record["record_id"])),
                provenance=(_page_provenance(record),),
            )
        )
        order += 1
    steps.append(
        Step(
            step_id="crane-target",
            order=order,
            phase="goal",
            sub_build=None,
            instruction="Place the yellow target plate beyond the long end of the lever.",
            action="place",
            placement=None,
            placement_text="Beyond the long end, on the table.",
            requirement_ids=("req-target",),
            verification="The target is in front of the long end.",
            source_pages=(),
            image=None,
            provenance=(_pack_provenance(pack, "crane-target-step-01"),),
        )
    )
    steps.append(
        Step(
            step_id="crane-test",
            order=order + 1,
            phase="test",
            sub_build=None,
            instruction=(
                "Press the long end of the lever once. Does the load lift "
                "and drop on the target?"
            ),
            action="test",
            placement=None,
            placement_text=None,
            requirement_ids=("req-target",),
            verification="The load leaves the lever and lands on the target.",
            source_pages=(),
            image=None,
            provenance=(_pack_provenance(pack, "crane-test-01"),),
        )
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
            provenance=(_pack_provenance(pack, "crane-levers-summary"),),
        ),
        session=PlanSession(
            session_number=5,
            title="Science Helpers",
            core_values=("discovery", "impact"),
        ),
        goal=SourcedText(
            text=seed.goal,
            speech=seed.goal,
            provenance=(_pack_provenance(pack, "crane-levers-goal"),),
        ),
        rules=tuple(
            SourcedText(
                text=rule,
                speech=rule,
                provenance=(_pack_provenance(pack, "crane-levers-rules"),),
            )
            for rule in seed.rules
        ),
        requirements=result.requirements,
        steps=tuple(steps),
        allocations=result.allocations,
        diagnostics=(
            Diagnostic(
                symptom="The load does not lift.",
                cause="The load is too close to the pivot.",
                check="Move the load to the short end and press the long end again.",
            ),
        ),
        safety=(
            SafetyProfile(
                hazards=("small parts",),
                supervision="coach",
                mitigations=("No adhesive; keep the model on the table.",),
                age_floor="sprout",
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
        prompts=(
            DiscussionPrompt(
                prompt_id="prompt-crane-levers",
                turn="notice",
                text=SourcedText(
                    text="How can a lever help lift a heavy load?",
                    speech="How can a lever help lift a heavy load?",
                    provenance=(_pack_provenance(pack, "crane-levers-prompt"),),
                ),
                coach_note="A lever discussion, not a build instruction.",
            ),
        ),
        evidence_tier="build_backed",
    )


def compose_plan(session: BuildLabSession) -> BuildPlan:
    pack = default_content_pack()
    seed = pack.seed(session.draft.seed_id)
    inventory = session.request.inventory
    child = session.request.learner
    composition = next(
        (
            item
            for item in pack.compositions
            if item.composition_id == seed.seed_id
        ),
        None,
    )
    if composition is not None:
        if (
            composition.pattern_id == "target_aim"
            and composition.kit_id == "a-maze-ing"
            and composition.twist_id == "ball_to_hole"
        ):
            plan = _compose_penalty(
                pack,
                seed.seed_id,
                inventory,
                child,
                session.draft,
            )
        elif composition.twist_id == "lever_lift":
            plan = _compose_crane_levers(
                pack,
                seed.seed_id,
                inventory,
                child,
                session.draft,
            )
        else:
            raise BuildLabError(
                "content_missing",
                f"no composer for composition {composition.composition_id}",
            )
    elif seed.seed_id == "seed-path-maze-a-maze-ing":
        plan = _compose_a_maze(
            pack,
            seed.seed_id,
            inventory,
            child,
            session.draft,
            dict(session.material_choices),
        )
    elif seed.seed_id == "seed-treehouse-session-4":
        plan = _compose_treehouse(
            pack,
            seed.seed_id,
            inventory,
            child,
            session.draft,
        )
    elif seed.seed_id == "seed-crane-lever-session-5":
        plan = _compose_crane(
            pack,
            seed.seed_id,
            inventory,
            child,
            session.draft,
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
