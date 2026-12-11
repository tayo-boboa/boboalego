"""Local project memory endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from bioglow.api.auth import Principal
from bioglow.api.deps import get_project_store, require_coach, require_member
from bioglow.api.errors import ApiError
from bioglow.media.memory import ProjectStore

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("/{project_id}")
def project(
    project_id: str,
    _principal: Annotated[Principal, Depends(require_member)],
    store: Annotated[ProjectStore, Depends(get_project_store)],
) -> dict[str, object]:
    record = store.get(project_id)
    if record is None or record.status != "approved":
        raise ApiError(404, "NOT_FOUND", "That project is not available.")
    return record.to_public()


@router.post("/{project_id}/approve")
def approve(
    project_id: str,
    _coach: Annotated[None, Depends(require_coach)],
    store: Annotated[ProjectStore, Depends(get_project_store)],
) -> dict[str, object]:
    record = store.approve(project_id)
    if record is None:
        raise ApiError(404, "NOT_FOUND", "That project is not available.")
    return record.to_public()


@router.post("/{project_id}/reject")
def reject(
    project_id: str,
    _coach: Annotated[None, Depends(require_coach)],
    store: Annotated[ProjectStore, Depends(get_project_store)],
) -> dict[str, object]:
    record = store.reject(project_id)
    if record is None:
        raise ApiError(404, "NOT_FOUND", "That project is not available.")
    return record.to_public()


@router.delete("/{project_id}")
def delete(
    project_id: str,
    _coach: Annotated[None, Depends(require_coach)],
    store: Annotated[ProjectStore, Depends(get_project_store)],
) -> dict[str, str]:
    if not store.delete(project_id):
        raise ApiError(404, "NOT_FOUND", "That project is not available.")
    return {"status": "deleted"}
