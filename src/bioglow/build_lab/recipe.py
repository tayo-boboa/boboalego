"""Generic pattern composition from a kit and a recipe.

The recipe supplies the pattern, kit, theme, twist, role map, page range, and
role fillers. This module builds requirements and steps from the kit artifacts;
it has no per-pattern branch.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

from bioglow.build_lab.content import (
    Composition,
    ContentPack,
    RoleFiller,
    colour_index,
    edge_list,
    load_session_8_ontology,
    page_records,
    part_rows,
)
from bioglow.build_lab.kits import select_kit
from bioglow.build_lab.resolver import (
    RequirementSpec,
    canonical_hash,
    resolve,
)
from bioglow.build_lab.types import (
    BuildDraft,
    BuildPlan,
    Diagnostic,
    DiscussionPrompt,
    Footprint,
    InventorySnapshot,
    LearnerProfile,
    PlanSession,
    Provenance,
    Review,
    SafetyProfile,
    SourcedText,
    Step,
)

CROPS_PATH = Path(__file__).resolve().parents[3] / "data" / "ontology" / "build-step-crops.json"


def _pack_provenance(
    pack: ContentPack, fragment: str, tier: str = "build_backed"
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
        evidence_tier=cast(Any, tier),
    )


def page_provenance(record: Mapping[str, Any]) -> Provenance:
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


def _crop_for(record_id: str) -> str | None:
    try:
        raw = json.loads(CROPS_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    for crop in raw.get("crops", []):
        if crop.get("record_id") == record_id and crop.get("status") == "ok":
            return str(crop.get("crop_path"))
    return None


def row_quantity(value: object) -> int:
    match = re.search(r"\d+", str(value or ""))
    return int(match.group()) if match else 0


def row_pages(value: object) -> set[int]:
    text = str(value or "")
    if not text or text == "build":
        return set()
    if "-" in text:
        start, end = text.split("-", 1)
        try:
            return set(range(int(start), int(end) + 1))
        except ValueError:
            return set()
    try:
        return {int(text)}
    except ValueError:
        return set()


def _footprint(name: str | None) -> Footprint | None:
    if not name:
        return None
    match = re.search(r"(\d+)\s*[x×]\s*(\d+)", name)
    if not match:
        return None
    return Footprint(width=int(match.group(1)), depth=int(match.group(2)))


def _filler_spec(
    filler: RoleFiller, pack: ContentPack
) -> RequirementSpec:
    if filler.part_id is None:
        raise ValueError(f"filler {filler.role} has no part")
    return RequirementSpec(
        requirement_id=f"req-filler-{filler.role}",
        role=filler.role,
        part_id=filler.part_id,
        part_name=filler.label,
        label=filler.label,
        quantity=filler.quantity,
        color=filler.color,
        color_critical=False,
        footprint=_footprint(filler.label),
        confidence_band="answer",
        provenance=(_pack_provenance(pack, f"fill-{filler.role}"),),
    )


def _unit_provenance(unit: Mapping[str, Any]) -> Provenance:
    locator = cast(Mapping[str, Any], unit.get("locator") or {})
    return Provenance(
        klass="source_step",
        source_kind="slide",
        locator={
            "source_id": unit.get("source_id"),
            "slide": locator.get("slide"),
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


def _prompts(composition: Composition) -> tuple[DiscussionPrompt, ...]:
    if not composition.prompt_units:
        return ()
    units = cast(
        list[Mapping[str, Any]],
        load_session_8_ontology().get("units") or [],
    )
    by_id = {str(unit.get("unit_id")): unit for unit in units}
    provenance = tuple(
        _unit_provenance(by_id[unit_id])
        for unit_id in composition.prompt_units
        if unit_id in by_id
    )
    return (
        DiscussionPrompt(
            prompt_id=f"prompt-{composition.composition_id}",
            turn="notice",
            text=SourcedText(
                text=composition.prompt_text,
                speech=composition.prompt_text,
                provenance=provenance,
            ),
            coach_note=composition.prompt_coach_note,
        ),
    )


def compose_recipe(
    composition: Composition,
    pack: ContentPack,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    draft: BuildDraft,
    choices: Mapping[str, str] | None = None,
) -> BuildPlan:
    kit_id = select_kit(
        composition.pattern_id, composition.theme_id, composition.kit_id
    )
    pages = page_records(kit_id) if kit_id != "content-pack" else {}
    rows = part_rows(kit_id) if kit_id != "content-pack" else []
    role_by_part = dict(composition.role_by_part)
    wanted_pages = set(composition.page_numbers)

    aggregated: dict[tuple[str, str], dict[str, Any]] = {}
    for row in (() if composition.inline_parts else rows):
        row_page_set = row_pages(row.get("page"))
        if wanted_pages and row_page_set and not (row_page_set & wanted_pages):
            continue
        if wanted_pages and not row_page_set and not composition.include_build_parts:
            # Existing recipes keep their page-scoped rows only. Auto-composed
            # build cases also need the build-scoped part rows.
            continue
        part_id = str(row.get("candidate_design_id") or "")
        if not part_id or part_id.startswith("not in "):
            # The source guide marks an absent part with a sentinel id, not a part.
            continue
        colour = str(row.get("candidate_colour") or "unknown")
        entry = aggregated.setdefault(
            (part_id, colour),
            {
                "part_id": part_id,
                "part_name": str(row.get("candidate_name") or part_id),
                "quantity": 0,
                "color": colour.lower().replace(" ", "_"),
                "confidence": row.get("confidence_band"),
            },
        )
        entry["quantity"] += row_quantity(row.get("quantity"))

    reference_page = next(
        (
            pages[f"{kit_id}#p{page:03d}"]
            for page in sorted(wanted_pages)
            if f"{kit_id}#p{page:03d}" in pages
        ),
        None,
    )
    if reference_page is None and pages:
        reference_page = next(iter(pages.values()))

    specs: list[RequirementSpec] = []
    if composition.inline_parts:
        for index, part in enumerate(composition.inline_parts, start=1):
            if part.quantity <= 0:
                continue
            specs.append(
                RequirementSpec(
                    requirement_id=f"req-{part.part_id}-{index}",
                    role=part.role,
                    part_id=part.part_id,
                    part_name=part.name,
                    label=(
                        f"{part.quantity}× {part.name}"
                        if not part.color
                        else f"{part.quantity}× {part.color} {part.name}"
                    ),
                    quantity=part.quantity,
                    color=part.color,
                    color_critical=part.color_critical,
                    footprint=_footprint(part.name),
                    confidence_band=part.confidence_band,
                    provenance=part.provenance
                    or (_pack_provenance(pack, f"blueprint-{part.part_id}"),),
                )
            )
    else:
        for index, ((part_id, _colour), entry) in enumerate(
            sorted(aggregated.items()), start=1
        ):
            if int(entry["quantity"]) <= 0:
                # A page-scoped row with no counted pieces is not a requirement.
                continue
            specs.append(
                RequirementSpec(
                    requirement_id=f"req-{part_id}-{index}",
                    role=role_by_part.get(part_id, "part"),
                    part_id=part_id,
                    part_name=str(entry["part_name"]),
                    label=f"{entry['quantity']}× {entry['color']} {entry['part_name']}",
                    quantity=int(entry["quantity"]),
                    color=str(entry["color"]),
                    color_critical=False,
                    footprint=_footprint(str(entry["part_name"])),
                    confidence_band=entry["confidence"],
                    provenance=(
                        (page_provenance(reference_page),)
                        if reference_page is not None
                        else (_pack_provenance(pack, f"part-{part_id}"),)
                    ),
                )
            )
    filler_specs = [
        _filler_spec(filler, pack)
        for filler in composition.fillers
        if filler.kind == "content_pack"
    ]
    specs.extend(filler_specs)

    result = resolve(
        specs,
        inventory,
        child,
        choices or {},
        edge_list(),
        colour_index(),
        pack.household,
    )

    steps: list[Step] = []
    order = 1
    if composition.inline_steps:
        requirement_ids_by_role: dict[str, list[str]] = {}
        for spec in specs:
            requirement_ids_by_role.setdefault(spec.role, []).append(
                spec.requirement_id
            )
        for inline in composition.inline_steps:
            steps.append(
                Step(
                    step_id=inline.step_id,
                    order=order,
                    phase="base" if order <= 2 else "walls",
                    sub_build=None,
                    instruction=inline.instruction,
                    action="place",
                    placement=inline.placement,
                    placement_text=None,
                    requirement_ids=tuple(
                        requirement_id
                        for role in inline.requirement_roles
                        for requirement_id in requirement_ids_by_role.get(role, ())
                    ),
                    verification=inline.verification,
                    source_pages=(),
                    image=None,
                    provenance=inline.provenance,
                )
            )
            order += 1
    else:
        for page_number in composition.page_numbers:
            record = pages.get(f"{kit_id}#p{page_number:03d}")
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
                    phase="base" if order <= 2 else "walls",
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
                    provenance=(page_provenance(record),),
                )
            )
            order += 1
        for filler in composition.fillers:
            if filler.kind != "content_pack" or not filler.instruction:
                continue
            steps.append(
                Step(
                    step_id=f"fill-{filler.role}",
                    order=order,
                    phase="goal",
                    sub_build=None,
                    instruction=filler.instruction,
                    action="place",
                    placement=filler.placement,
                    placement_text=None,
                    requirement_ids=(f"req-filler-{filler.role}",),
                    verification=filler.verification
                    or "The part sits where it belongs.",
                    source_pages=(),
                    image=None,
                    provenance=(_pack_provenance(pack, f"fill-{filler.role}"),),
                )
            )
            order += 1
    if composition.inline_test is not None:
        inline_test = composition.inline_test
        steps.append(
            Step(
                step_id=inline_test.step_id,
                order=order,
                phase="test",
                sub_build=None,
                instruction=inline_test.instruction,
                action="test",
                placement=None,
                placement_text=None,
                requirement_ids=(),
                verification=inline_test.verification,
                source_pages=(),
                image=None,
                provenance=inline_test.provenance,
            )
        )
    elif composition.include_test_step:
        steps.append(
            Step(
                step_id="test-run",
                order=order,
                phase="test",
                sub_build=None,
                instruction=composition.test_instruction,
                action="test",
                placement=None,
                placement_text=None,
                requirement_ids=(),
                verification=composition.test_verification,
                source_pages=(),
                image=None,
                provenance=(_pack_provenance(pack, "test-run"),),
            )
        )

    plan_id = canonical_hash(
        {
            "session_number": draft.session_number,
            "composition_id": composition.composition_id,
            "activity_pattern_id": composition.pattern_id,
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
        activity_pattern_id=composition.pattern_id,
        seed_id=composition.composition_id,
        age_band=draft.age_band,
        title=composition.title,
        summary=SourcedText(
            text=composition.summary,
            speech=composition.summary,
            provenance=(
                _pack_provenance(
                    pack,
                    f"{composition.composition_id}-summary",
                    composition.evidence_tier,
                ),
            ),
        ),
        session=PlanSession(
            session_number=composition.session_number,
            title=composition.session_title,
            core_values=composition.core_values,
        ),
        goal=SourcedText(
            text=composition.goal,
            speech=composition.goal,
            provenance=(
                _pack_provenance(
                    pack,
                    f"{composition.composition_id}-goal",
                    composition.evidence_tier,
                ),
            ),
        ),
        rules=tuple(
            SourcedText(
                text=rule,
                speech=rule,
                provenance=(
                    _pack_provenance(
                        pack,
                        f"{composition.composition_id}-rules",
                        composition.evidence_tier,
                    ),
                ),
            )
            for rule in composition.rules
        ),
        requirements=result.requirements,
        steps=tuple(steps),
        allocations=result.allocations,
        diagnostics=(
            Diagnostic(
                symptom="The game does not work yet.",
                cause="A part is loose or missing.",
                check="Press the parts together and try again.",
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
            "unreviewed_tiers": ",".join(inventory.unreviewed_tiers),
        },
        review=Review(
            review_state=composition.review_state,
            approval_state=(
                "approved"
                if composition.review_state == "reviewed"
                else "pending"
            ),
            rights_status=(
                "provided"
                if composition.review_state == "reviewed"
                else "pending"
            ),
            resolutions=result.resolutions,
        ),
        prompts=_prompts(composition),
        evidence_tier=composition.evidence_tier,
    )
