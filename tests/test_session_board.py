"""Session boards, build boards, and notebook pages are served from source data."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest
from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.config import REPO_ROOT, Settings

ILLUSTRATION_DIR = (
    REPO_ROOT / "web" / "public" / "media" / "illustrations-animation"
)
ASSEMBLE_ILLUSTRATION_DIR = (
    REPO_ROOT / "web" / "public" / "media" / "illustrations-animation-assemble"
)
FUN_MEDIA_DIR = REPO_ROOT / "web" / "public" / "media" / "fun"
DECK_SLIDES_DIR = REPO_ROOT / "data" / "media" / "deck-slides"


def _client(tmp_path: Path) -> TestClient:
    settings = replace(
        Settings.from_env(),
        db_path=tmp_path / "auth.sqlite3",
        media_dir=tmp_path / "media",
        team_name="Test Club",
        team_code="TEAM1234",
        coach_pin="246810",
    )
    store = KidStore(settings.db_path, settings.team_name, settings.team_code)
    return TestClient(
        create_app(
            web_dist=tmp_path / "missing-web",
            kid_store=store,
            settings=settings,
        )
    )


def _member(tmp_path: Path) -> TestClient:
    client = _client(tmp_path)
    entered = client.post("/api/enter", json={"team_code": "TEAM1234"}).json()
    client.post(
        "/api/select-member",
        json={"member_id": entered["avatars"][0]["id"]},
    )
    return client


def _visitor(tmp_path: Path) -> TestClient:
    client = _client(tmp_path)
    client.post(
        "/api/enter", json={"team_code": "TEAM1234", "visitor": True}
    )
    return client


def test_session_list_has_all_ten_sessions(tmp_path: Path) -> None:
    client = _member(tmp_path)

    response = client.get("/api/sessions")

    assert response.status_code == 200
    sessions = response.json()["sessions"]
    assert [item["number"] for item in sessions] == list(range(1, 11))
    assert sessions[0]["title"] == "Canopy Connections"
    assert sessions[0]["slide_count"] >= 10
    assert all(item["supplement_count"] == 4 for item in sessions)


def test_session_detail_has_slides_builds_and_notebook(tmp_path: Path) -> None:
    client = _member(tmp_path)

    response = client.get("/api/sessions/1")

    assert response.status_code == 200
    detail = response.json()
    assert detail["title"] == "Canopy Connections"
    assert len(detail["slides"]) >= 10
    assert detail["notebook_pages"] == [4, 5, 7, 8, 9, 30]
    assert detail["slides"][4]["notebook_pages"] == [4]
    assert detail["slides"][11]["notebook_pages"] == [5]
    assert detail["slides"][1]["build_relevant"] is False
    assert detail["slides"][7]["build_relevant"] is True
    assert detail["slides"][9]["build_relevant"] is True
    assert detail["builds"][0]["build_id"] == "bioglow-book-1"
    assert [build["build_id"] for build in detail["supplemental_builds"]] == [
        "high-tech-playground",
        "literary-randomizer",
        "trash-monster-machine",
        "weightlifter",
    ]


def test_specific_slides_carry_pages_and_notepads(tmp_path: Path) -> None:
    client = _member(tmp_path)

    session2 = client.get("/api/sessions/2").json()
    assert session2["slides"][9]["notebook_pages"] == [11]
    assert session2["slides"][9]["notepad"] is False

    session3 = client.get("/api/sessions/3").json()
    assert session3["slides"][6]["notebook_pages"] == [12]
    assert session3["slides"][6]["notepad"] is True
    assert session3["slides"][10]["notebook_pages"] == []
    assert session3["slides"][10]["notepad"] is True

    session4 = client.get("/api/sessions/4").json()
    assert session4["slides"][6]["notebook_pages"] == [14]
    assert session4["slides"][6]["notepad"] is True


@pytest.mark.skipif(
    not DECK_SLIDES_DIR.is_dir(),
    reason="rendered deck slides are not present",
)
def test_rendered_session_slide_is_served(tmp_path: Path) -> None:
    source = DECK_SLIDES_DIR / "slides-1" / "slide-02.png"
    target = tmp_path / "media" / "deck-slides" / "slides-1" / "slide-02.png"
    target.parent.mkdir(parents=True)
    target.write_bytes(source.read_bytes())
    client = _member(tmp_path)

    response = client.get("/api/sessions/1/slides/2/image")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert len(response.content) > 1000


def test_session_seven_reuses_the_treehouse_build(tmp_path: Path) -> None:
    client = _member(tmp_path)

    detail = client.get("/api/sessions/7").json()

    assert detail["builds"][0]["build_id"] == "treehouse-camp-session-4"
    assert detail["builds"][0]["role"] == "reused"


def test_build_board_has_pages_and_parts(tmp_path: Path) -> None:
    client = _member(tmp_path)

    response = client.get("/api/builds/bioglow-book-1")

    assert response.status_code == 200
    build = response.json()
    assert len(build["pages"]) == 64
    assert build["pages"][0]["image_url"].startswith("/api/builds/")
    assert build["pages"][0]["fallback_url"].startswith("/media/build/")
    assert build["parts"]
    assert build["illustration_url"] is None or build["illustration_url"].endswith(
        "/illustration"
    )


def test_build_page_reader_renders_high_resolution_image(tmp_path: Path) -> None:
    client = _member(tmp_path)

    response = client.get("/api/builds/bioglow-book-1/pages/3/image?dpi=220")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert len(response.content) > 1000


@pytest.mark.skipif(
    not ILLUSTRATION_DIR.is_dir(),
    reason="illustration assets are not present",
)
def test_build_page_gif_illustration_is_served(tmp_path: Path) -> None:
    client = _member(tmp_path)

    response = client.get(
        "/api/builds/bioglow-book-1/pages/3/illustration"
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/gif"
    assert len(response.content) > 1000


@pytest.mark.skipif(
    not ASSEMBLE_ILLUSTRATION_DIR.is_dir(),
    reason="assemble-only illustration export is not present",
)
def test_assemble_illustration_is_preferred_and_active() -> None:
    from PIL import Image

    from bioglow.session_catalog import ASSEMBLE_ILLUSTRATION_ROOT, find_illustration

    path = find_illustration("bioglow-book-1", 3)

    assert path is not None
    assert ASSEMBLE_ILLUSTRATION_ROOT in path.parents

    original = ILLUSTRATION_DIR / path.relative_to(ASSEMBLE_ILLUSTRATION_ROOT)
    with Image.open(path) as image:
        if original.is_file():
            with Image.open(original) as source:
                assert getattr(image, "n_frames", 1) < getattr(source, "n_frames", 1)
        image.seek(0)
        frame = image.convert("RGB")

    width, height = frame.size
    band = frame.crop((0, int(height * 0.125), width, int(height * 0.215)))

    def dark_green(share: tuple[float, float]) -> float:
        left, right = share
        slot = band.crop(
            (int(band.width * left), 0, int(band.width * right), band.height)
        )
        raw = slot.convert("RGB").get_flattened_data()
        pixels = cast("list[tuple[int, int, int]]", raw)
        hits = sum(
            1
            for red, green, blue in pixels
            if green > 80 and red < 90 and blue < 110 and green > red + 30
        )
        return hits / len(pixels)

    shares = [
        dark_green((0.02, 0.33)),
        dark_green((0.35, 0.65)),
        dark_green((0.67, 0.98)),
    ]
    assert shares[1] == max(shares)
    assert shares[1] > 0.4


@pytest.mark.skipif(
    not ASSEMBLE_ILLUSTRATION_DIR.is_dir(),
    reason="assemble-only illustration export is not present",
)
def test_non_tab_illustration_is_copied_into_export() -> None:
    from bioglow.session_catalog import ASSEMBLE_ILLUSTRATION_ROOT, find_illustration

    path = find_illustration("bioglow-book-1", 21)

    assert path is not None
    assert ASSEMBLE_ILLUSTRATION_ROOT in path.parents
    assert (ILLUSTRATION_DIR / path.relative_to(ASSEMBLE_ILLUSTRATION_ROOT)).is_file()


@pytest.mark.skipif(
    not FUN_MEDIA_DIR.is_dir(),
    reason="fun cameo GIFs are not present",
)
def test_fun_cameo_gif_is_served(tmp_path: Path) -> None:
    client = _member(tmp_path)

    response = client.get("/fun/sprout-bounce.gif")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/gif"
    assert len(response.content) > 1000


@pytest.mark.skipif(
    not ILLUSTRATION_DIR.is_dir(),
    reason="illustration assets are not present",
)
def test_animal_alarm_page_has_animation(tmp_path: Path) -> None:
    client = _member(tmp_path)

    build = client.get("/api/builds/animal-alarm-session-3").json()
    response = client.get(
        "/api/builds/animal-alarm-session-3/pages/1/illustration"
    )

    assert build["pages"][0]["illustration_url"].endswith("/illustration")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/gif"


def test_book2_build_board_has_page_visuals(tmp_path: Path) -> None:
    client = _member(tmp_path)

    response = client.get(
        "/api/builds/book2:black-and-white-flying-creature"
    )

    assert response.status_code == 200
    build = response.json()
    assert [page["page"] for page in build["pages"]] == [3, 4, 5, 6]
    assert build["pages"][0]["fallback_url"].endswith("page-3.png")
    fallback = client.get(build["pages"][0]["image_url"])
    assert fallback.status_code == 200
    assert fallback.headers["content-type"] == "image/png"


def test_notebook_page_and_image(tmp_path: Path) -> None:
    client = _member(tmp_path)

    page = client.get("/api/notebook/8")
    image = client.get("/api/notebook/8/image")

    assert page.status_code == 200
    assert page.json()["page"] == 8
    assert page.json()["text"]
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"
    assert len(image.content) > 1000


def test_visitor_can_open_sessions_and_builds(tmp_path: Path) -> None:
    client = _visitor(tmp_path)

    assert client.get("/api/sessions").status_code == 200
    assert client.get("/api/sessions/3").status_code == 200
    assert client.get("/api/builds/animal-alarm-session-3").status_code == 200


def test_game_lab_describes_grounded_build_candidates(tmp_path: Path) -> None:
    client = _visitor(tmp_path)

    response = client.post(
        "/api/game-lab/describe",
        json={"text": "game to give my friend a ride to school"},
    )

    assert response.status_code == 200
    candidates = response.json()["candidates"]
    assert candidates
    assert "big-bus" in {candidate["build_id"] for candidate in candidates}
    assert all(candidate["parts"] for candidate in candidates)


def test_pending_session_cannot_open_sessions(tmp_path: Path) -> None:
    client = _client(tmp_path)
    client.post("/api/enter", json={"team_code": "TEAM1234"})

    assert client.get("/api/sessions").status_code == 403
