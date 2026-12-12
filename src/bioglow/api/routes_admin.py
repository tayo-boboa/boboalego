"""Coach approvals, moderation, and safety logs (T-030).

All routes sit behind the coach token. Project approve/reject/delete stay on
``/api/projects``; this router adds the pending list and unpublish, plus source
approval and the safety-event log.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from bioglow.api.deps import (
    get_assistance_runtime,
    get_project_store,
    get_settings,
    require_coach,
)
from bioglow.api.errors import ApiError
from bioglow.assistance_trace import AssistanceRuntime
from bioglow.config import Settings
from bioglow.media.memory import ProjectStore
from bioglow.ops_pulse import PulsePaths, compute_pulse, history
from bioglow.safety_log import (
    RETENTION_DAYS as SAFETY_RETENTION_DAYS,
)
from bioglow.safety_log import (
    acknowledge,
    acknowledge_all_urgent,
    event_db_path,
    list_events,
)
from bioglow.source_approvals import (
    SourceApprovalError,
    list_sources,
    set_approved,
)

router = APIRouter(prefix="/api/coach", tags=["coach"])

ProjectStatus = Literal["pending", "approved", "rejected", "all"]


@router.get("/projects")
def admin_projects(
    _coach: Annotated[None, Depends(require_coach)],
    store: Annotated[ProjectStore, Depends(get_project_store)],
    status: ProjectStatus = "pending",
) -> dict[str, object]:
    records = store.list_projects(
        approved_only=False,
        status=None if status == "all" else status,
    )
    return {
        "projects": [record.to_public() for record in records],
        "count": len(records),
    }


@router.post("/projects/{project_id}/unpublish")
def unpublish_project(
    project_id: str,
    _coach: Annotated[None, Depends(require_coach)],
    store: Annotated[ProjectStore, Depends(get_project_store)],
) -> dict[str, object]:
    record = store.unpublish(project_id)
    if record is None:
        raise ApiError(404, "NOT_FOUND", "That project is not available.")
    return record.to_public()


class SourceApprovalRequest(BaseModel):
    chunk_ids: list[str] = Field(min_length=1, max_length=100)
    approved: bool


@router.get("/sources")
def admin_sources(
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
    status: Literal["pending", "approved", "all"] = "pending",
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, object]:
    try:
        return list_sources(settings.db_path, status=status, limit=limit)
    except SourceApprovalError as error:
        raise ApiError(
            503, "INDEX_UNAVAILABLE", "The source index is not readable."
        ) from error


@router.post("/sources/approval")
def approve_sources(
    payload: SourceApprovalRequest,
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    if payload.approved and any(
        not item.strip() for item in payload.chunk_ids
    ):
        raise ApiError(422, "INVALID_CHUNK_ID", "Chunk ids cannot be blank.")
    try:
        updated = set_approved(
            settings.db_path,
            settings.chroma_dir,
            payload.chunk_ids,
            approved=payload.approved,
        )
    except SourceApprovalError as error:
        raise ApiError(
            503, "APPROVAL_FAILED", "The source index could not be updated."
        ) from error
    if updated == 0:
        raise ApiError(404, "NOT_FOUND", "No matching source chunks.")
    return {"updated": updated, "approved": payload.approved}


@router.get("/safety/events")
def safety_events(
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
    severity: Literal["info", "warn", "urgent"] | None = None,
    acknowledged: bool | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, object]:
    return list_events(
        event_db_path(settings.data_dir),
        limit=limit,
        severity=severity,
        acknowledged=acknowledged,
        retention_days=SAFETY_RETENTION_DAYS,
    )


@router.post("/safety/events/{event_id}/ack")
def acknowledge_event(
    event_id: str,
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    if not acknowledge(event_db_path(settings.data_dir), event_id):
        raise ApiError(404, "NOT_FOUND", "That event is already acknowledged.")
    return {"event_id": event_id, "acknowledged": True}


@router.post("/safety/ack-urgent")
def acknowledge_urgent(
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    updated = acknowledge_all_urgent(
        event_db_path(settings.data_dir)
    )
    return {"acknowledged": updated}


@router.get("/pulse")
def app_pulse(
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    return compute_pulse(settings, runtime, record=False)


@router.get("/pulse/history")
def app_pulse_history(
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    paths = PulsePaths.from_settings(settings)
    return {"entries": history(paths)}
