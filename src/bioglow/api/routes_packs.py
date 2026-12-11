"""Offline session-pack endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from bioglow.api.auth import Principal
from bioglow.api.deps import require_kid
from bioglow.api.errors import ApiError
from bioglow.packs import MODES, load_pack, pack_list, pack_status

router = APIRouter(prefix="/api", tags=["packs"])


@router.get("/packs")
def packs(
    _principal: Annotated[Principal, Depends(require_kid)],
) -> dict[str, object]:
    return {"packs": pack_list(), "status": pack_status()}


@router.get("/packs/{session}/{mode}")
def pack(
    session: int,
    mode: str,
    _principal: Annotated[Principal, Depends(require_kid)],
) -> dict[str, object]:
    if not 1 <= session <= 10 or mode not in MODES:
        raise ApiError(
            404,
            "NOT_FOUND",
            "That offline session pack is not available.",
        )
    data = load_pack(session, mode)
    if data is None:
        raise ApiError(
            404,
            "NOT_FOUND",
            "That offline session pack is not available yet.",
        )
    return data
