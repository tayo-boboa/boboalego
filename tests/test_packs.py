"""T-018: deterministic session packs and offline behavior."""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.api import routes_assistance  # noqa: E402
from bioglow.api.auth import KidStore  # noqa: E402
from bioglow.api.main import create_app  # noqa: E402
from bioglow.config import Settings  # noqa: E402
from bioglow.packs import (  # noqa: E402
    DEFAULT_MINUTES,
    MAX_DECK_SLIDES,
    MIN_DECK_SLIDES,
    MODES,
    PACK_SCHEMA_VERSION,
    SESSION_NUMBERS,
    build_all_packs,
    build_pack,
    content_version,
    load_pack,
    pack_is_current,
    validate_pack,
)
from bioglow.session_catalog import session_detail  # noqa: E402


def _settings(tmp_path: Path, *, offline: bool = False) -> Settings:
    return replace(
        Settings.from_env(),
        data_dir=tmp_path / "data",
        db_path=tmp_path / "auth.sqlite3",
        media_dir=tmp_path / "media",
        team_name="Test Club",
        team_code="TEAM1234",
        coach_pin="246810",
        openai_api_key=None,
        gemini_api_key=None,
        offline=offline,
    )


def _member(tmp_path: Path, *, offline: bool = False) -> TestClient:
    settings = _settings(tmp_path, offline=offline)
    store = KidStore(
        settings.db_path, settings.team_name, settings.team_code
    )
    client = TestClient(
        create_app(
            web_dist=tmp_path / "missing-web",
            kid_store=store,
            settings=settings,
        )
    )
    entered = client.post(
        "/api/enter", json={"team_code": "TEAM1234"}
    ).json()
    client.post(
        "/api/select-member",
        json={"member_id": entered["avatars"][0]["id"]},
    )
    return client


def test_builds_twenty_packs_and_validates(tmp_path: Path) -> None:
    paths = build_all_packs(directory=tmp_path)

    assert len(paths) == len(SESSION_NUMBERS) * len(MODES) == 20
    for path in paths:
        pack = json.loads(path.read_text(encoding="utf-8"))
        assert pack["schema_version"] == PACK_SCHEMA_VERSION
        assert validate_pack(pack) == []


def test_pack_has_a_plan_deck_and_three_ideas() -> None:
    pack = build_pack(4, "builder", generated_at="2026-12-11T00:00:00+00:00")

    assert pack["pack_id"] == "session-4-builder"
    assert pack["title"] == "Treehouse Camp"
    assert pack["plan"]["session"] == 4
    assert pack["plan"]["objective"]
    assert pack["plan"]["vocabulary"]
    assert pack["plan"]["materials"]
    assert pack["plan"]["citations"]
    assert len(pack["suggested_questions"]) >= 3
    assert len(pack["ideas"]) == 3
    assert len(pack["vocabulary_card"]) >= 1

    timeline = pack["plan"]["timeline"]
    assert [phase["phase"] for phase in timeline][0] == "intro"
    assert timeline[-1]["phase"] == "cleanup"
    assert sum(phase["minutes"] for phase in timeline) == DEFAULT_MINUTES
    assert all(phase["steps"] for phase in timeline)


def test_deck_is_ordered_and_within_slide_and_step_limits() -> None:
    for session in SESSION_NUMBERS:
        for mode in MODES:
            pack = build_pack(session, mode)
            deck = pack["deck"]
            slides = deck["slides"]
            assert MIN_DECK_SLIDES <= len(slides) <= MAX_DECK_SLIDES
            assert slides[0]["kind"] == "title"
            assert slides[-1]["kind"] == "coach_note"
            kinds = [slide["kind"] for slide in slides]
            assert kinds.index("objective") < kinds.index("share")
            assert kinds.index("share") < kinds.index("cleanup")
            limit = 3 if mode == "sprout" else 4
            for slide in slides:
                if slide["kind"] in {"activity", "challenge"}:
                    assert len(slide["body"]) <= limit
                if slide["kind"] == "vocabulary":
                    assert len(slide["body"]) <= 3
            assert [slide["number"] for slide in slides] == list(
                range(1, len(slides) + 1)
            )


def test_pack_includes_large_512_and_optional_xl() -> None:
    pack = build_pack(
        4, "builder", generated_at="2026-12-11T00:00:00+00:00"
    )
    assets = pack["assets"]

    assert assets["image_variant"] == "large_512"
    assert assets["xl_1024_included"] is False
    assert assets["part_images"]
    assert all(item["large_512"] for item in assets["part_images"])
    assert all(item["xl_1024"] is None for item in assets["part_images"])
    assert assets["within_budget"] is True

    xl_pack = build_pack(
        4,
        "builder",
        generated_at="2026-12-11T00:00:00+00:00",
        include_xl=True,
    )
    xl_assets = xl_pack["assets"]
    assert xl_assets["image_variant"] == "xl_1024"
    assert xl_assets["xl_1024_included"] is True
    assert any(item["xl_1024"] for item in xl_assets["part_images"])
    assert xl_assets["within_budget"] is True


def test_content_change_invalidates_a_pack() -> None:
    detail = session_detail(4)
    assert detail is not None
    pack = build_pack(4, "builder", detail=detail)

    assert pack_is_current(pack, detail, "builder") is True

    changed = dict(detail)
    changed["title"] = "A different session"
    assert content_version(changed) != pack["content_version"]
    assert pack_is_current(pack, changed, "builder") is False


def test_mode_change_invalidates_a_pack() -> None:
    detail = session_detail(4)
    assert detail is not None
    pack = build_pack(4, "builder", detail=detail)

    assert pack_is_current(pack, detail, "sprout") is False


def test_pack_api_serves_a_cached_pack(tmp_path: Path) -> None:
    client = _member(tmp_path)
    response = client.get("/api/packs/4/builder")

    assert response.status_code == 200
    body = response.json()
    assert body["pack_id"] == "session-4-builder"
    assert body["plan"]["session"] == 4
    assert body["deck"]["slides"][0]["kind"] == "title"

    listing = client.get("/api/packs").json()
    assert listing["status"]["count"] == 20
    assert listing["status"]["complete"] is True
    assert len(listing["packs"]) == 20


def test_offline_assistance_skips_generation(
    tmp_path: Path, monkeypatch
) -> None:
    def fail(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("offline mode must not call a generator")

    monkeypatch.setattr(
        routes_assistance, "generate_with_fallback", fail
    )
    client = _member(tmp_path, offline=True)
    response = client.post(
        "/api/assistance/curriculum",
        json={
            "session": 4,
            "slide": 2,
            "message": "What do we do first?",
            "audience": "student",
            "age_mode": "builder",
            "hint_level": 0,
            "history": [],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "guide"
    assert body["reply"]


def test_health_reports_packs_and_offline(tmp_path: Path) -> None:
    client = _member(tmp_path, offline=True)
    body = client.get("/api/health").json()

    assert body["offline"] is True
    assert body["packs"]["count"] == 20
    assert body["packs"]["complete"] is True
    assert body["packs"]["expected"] == 20


def test_missing_pack_returns_not_found(tmp_path: Path) -> None:
    client = _member(tmp_path)
    response = client.get("/api/packs/11/builder")

    assert response.status_code == 404


def test_committed_packs_are_current() -> None:
    for session in SESSION_NUMBERS:
        detail = session_detail(session)
        assert detail is not None
        for mode in MODES:
            pack = load_pack(session, mode)
            assert pack is not None
            assert validate_pack(pack) == []
            assert pack_is_current(pack, detail, mode) is True
