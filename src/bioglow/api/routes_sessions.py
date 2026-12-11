"""Session boards, build boards, and engineering-notebook pages."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from bioglow.api.auth import Principal
from bioglow.api.deps import get_settings, require_kid
from bioglow.api.errors import ApiError
from bioglow.config import Settings
from bioglow.notebook import render_pdf_page
from bioglow.session_catalog import (
    ILLUSTRATION_ROOT,
    build_detail,
    build_page_file,
    find_illustration,
    find_source_pdf,
    list_builds,
    list_sessions,
    notebook_page,
    session_detail,
)

router = APIRouter(prefix="/api", tags=["sessions"])


@router.get("/sessions")
def sessions(
    _principal: Annotated[Principal, Depends(require_kid)],
) -> dict[str, object]:
    return {"sessions": list_sessions()}


@router.get("/sessions/{number}")
def session(
    number: int,
    _principal: Annotated[Principal, Depends(require_kid)],
) -> dict[str, object]:
    detail = session_detail(number)
    if detail is None:
        raise ApiError(404, "NOT_FOUND", "That session is not available.")
    return detail


@router.get("/sessions/{number}/slides/{slide}/image")
def session_slide_image(
    number: int,
    slide: int,
    _principal: Annotated[Principal, Depends(require_kid)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> FileResponse:
    path = (
        settings.media_dir
        / "deck-slides"
        / f"slides-{number}"
        / f"slide-{slide:02d}.png"
    )
    if not path.is_file():
        raise ApiError(
            404,
            "NOT_FOUND",
            "The rendered slide image is not available yet.",
        )
    return FileResponse(path, media_type="image/png")


@router.get("/builds")
def builds(
    _principal: Annotated[Principal, Depends(require_kid)],
) -> dict[str, object]:
    return {"builds": list_builds()}


@router.get("/builds/{build_id}")
def build(
    build_id: str,
    _principal: Annotated[Principal, Depends(require_kid)],
) -> dict[str, object]:
    detail = build_detail(build_id)
    if detail is None:
        raise ApiError(404, "NOT_FOUND", "That build is not available.")
    return detail


@router.get("/builds/{build_id}/pages/{page}/image")
def build_page_image(
    build_id: str,
    page: int,
    _principal: Annotated[Principal, Depends(require_kid)],
    settings: Annotated[Settings, Depends(get_settings)],
    dpi: int = 180,
) -> FileResponse:
    source = find_source_pdf(build_id, settings.source_dir)
    if source is not None:
        try:
            path = render_pdf_page(
                source,
                settings.media_dir / "readers" / build_id.replace(":", "-"),
                page,
                dpi=dpi,
            )
            return FileResponse(path, media_type="image/png")
        except (FileNotFoundError, ValueError):
            pass
    fallback = build_page_file(build_id, page)
    if fallback is not None:
        return FileResponse(fallback)
    raise ApiError(404, "NOT_FOUND", "That build page image is not available.")


@router.get("/builds/{build_id}/pages/{page}/illustration")
def build_page_illustration(
    build_id: str,
    page: int,
    _principal: Annotated[Principal, Depends(require_kid)],
) -> FileResponse:
    path = find_illustration(build_id, page, ILLUSTRATION_ROOT)
    if path is None:
        raise ApiError(
            404,
            "NOT_FOUND",
            "That build illustration is not available yet.",
        )
    return FileResponse(path, media_type="image/gif")


@router.get("/notebook/{page}")
def notebook(
    page: int,
    _principal: Annotated[Principal, Depends(require_kid)],
) -> dict[str, object]:
    detail = notebook_page(page)
    if detail is None:
        raise ApiError(404, "NOT_FOUND", "That notebook page is not available.")
    return detail


@router.get("/notebook/{page}/image")
def notebook_image(
    page: int,
    _principal: Annotated[Principal, Depends(require_kid)],
    settings: Annotated[Settings, Depends(get_settings)],
    dpi: int = 180,
) -> FileResponse:
    source = (
        settings.source_dir
        / "Session Material"
        / "bioglow-student-engineering-book.pdf"
    )
    try:
        path = render_pdf_page(
            source, settings.media_dir / "notebook", page, dpi=dpi
        )
    except FileNotFoundError as error:
        raise ApiError(
            404, "NOT_FOUND", "The engineering notebook source is missing."
        ) from error
    except ValueError as error:
        raise ApiError(404, "NOT_FOUND", str(error)) from error
    return FileResponse(path, media_type="image/png")
