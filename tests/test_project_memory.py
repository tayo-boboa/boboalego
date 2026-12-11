"""T-026: local project memory, redaction, approval, recall, and delete."""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.api.auth import KidStore  # noqa: E402
from bioglow.api.main import create_app  # noqa: E402
from bioglow.config import Settings  # noqa: E402
from bioglow.media.memory import (  # noqa: E402
    Keyframe,
    ProjectStore,
    TranscriptSegment,
    create_from_manifest,
    project_summary,
)


def _store(tmp_path: Path) -> ProjectStore:
    return ProjectStore(
        db_path=tmp_path / "projects.sqlite3",
        media_dir=tmp_path / "media",
        known_names=("Cora", "Dev"),
    )


def _project(
    store: ProjectStore,
    *,
    title: str = "Treehouse Camp",
    session: int = 4,
    status: str = "approved",
    transcript: tuple[TranscriptSegment, ...] = (),
    keyframes: tuple[Keyframe, ...] = (),
    description: str = "We built a treehouse with a moving roof.",
) -> str:
    record = store.create(
        title=title,
        session=session,
        description=description,
        transcript=transcript,
        keyframes=keyframes,
        status=status,  # type: ignore[arg-type]
    )
    return record.id


def _settings(tmp_path: Path) -> Settings:
    return replace(
        Settings.from_env(),
        data_dir=tmp_path / "data",
        media_dir=tmp_path / "media",
        db_path=tmp_path / "auth.sqlite3",
        team_name="Test Club",
        team_code="TEAM1234",
        coach_pin="246810",
        openai_api_key=None,
        gemini_api_key=None,
        offline=False,
    )


def _member_client(
    tmp_path: Path, store: ProjectStore | None = None
) -> TestClient:
    settings = _settings(tmp_path)
    kid_store = KidStore(
        settings.db_path, settings.team_name, settings.team_code
    )
    app = create_app(
        web_dist=tmp_path / "missing-web",
        kid_store=kid_store,
        settings=settings,
    )
    app.state.project_store = store or ProjectStore(
        db_path=settings.data_dir / "projects.sqlite3",
        media_dir=settings.media_dir,
        known_names=("Ava", "Ben", "Cora", "Dev"),
    )
    client = TestClient(app)
    entered = client.post(
        "/api/enter", json={"team_code": "TEAM1234"}
    ).json()
    client.post(
        "/api/select-member",
        json={"member_id": entered["avatars"][0]["id"]},
    )
    return client


def test_chunks_never_contain_a_known_child_name(tmp_path: Path) -> None:
    store = _store(tmp_path)
    project_id = _project(
        store,
        title="Cora's treehouse",
        description="Cora built a moving roof.",
        transcript=(
            TranscriptSegment(0, 12, "Cora added a door."),
            TranscriptSegment(12, 24, "Dev painted the leaves."),
        ),
        keyframes=(Keyframe(5, "Cora's model has a roof."),),
    )

    text = " ".join(
        str(chunk["text"]) for chunk in store.chunks(project_id)
    )

    assert "Cora" not in text
    assert "Dev" not in text
    assert "[REDACTED_NAME]" in text


def test_only_approved_projects_are_recalled(tmp_path: Path) -> None:
    store = _store(tmp_path)
    pending = _project(store, title="Pending treehouse", status="pending")

    assert store.recall("What did we build last time?") == []

    approved = store.approve(pending)
    assert approved is not None
    matches = store.recall("What did we build last time?")

    assert matches
    assert matches[0][0].id == pending


def test_recall_returns_a_team_summary(tmp_path: Path) -> None:
    store = _store(tmp_path)
    project_id = _project(
        store,
        title="Rainforest shelter",
        session=6,
        description="A shelter with a leaf roof and a sensor.",
        transcript=(
            TranscriptSegment(
                0,
                20,
                "We made a shelter with a leaf roof and a sensor.",
            ),
        ),
        keyframes=(Keyframe(10, "A green roof over a small shelter."),),
    )

    matches = store.recall("What did we build last time?")
    assert matches
    record, _score = matches[0]
    summary = project_summary(record, "builder")

    assert record.id == project_id
    assert "Rainforest shelter" in summary
    assert "Session 6" in summary
    assert "sensor" in summary


def test_recall_can_filter_by_session(tmp_path: Path) -> None:
    store = _store(tmp_path)
    _project(store, title="Session four build", session=4)
    _project(store, title="Session six build", session=6)

    matches = store.recall("What did we build last time?", session=4)

    assert matches
    assert all(record.session == 4 for record, _score in matches)


def test_delete_removes_row_chunks_and_local_video(tmp_path: Path) -> None:
    store = _store(tmp_path)
    project_id = "project-delete-me"
    media = store.media_dir / "projects" / project_id / "source.mp4"
    media.parent.mkdir(parents=True)
    media.write_bytes(b"video")
    store.create(
        title="Delete me",
        session=4,
        status="approved",
        project_id=project_id,
        video_path=f"projects/{project_id}/source.mp4",
    )

    assert store.delete(project_id) is True
    assert store.get(project_id) is None
    assert store.chunks(project_id) == []
    assert not media.exists()


def test_manifest_import_copies_local_video(tmp_path: Path) -> None:
    source = tmp_path / "clip.mp4"
    source.write_bytes(b"video")
    manifest = tmp_path / "project.json"
    manifest.write_text(
        json.dumps(
            {
                "title": "Our shelter",
                "session": 6,
                "description": "A shelter with a sensor.",
                "video": "clip.mp4",
                "transcript": [
                    {
                        "start": 0,
                        "end": 10,
                        "text": "We built a shelter.",
                    }
                ],
                "keyframes": [
                    {"time": 5, "caption": "A shelter with a green roof."}
                ],
                "captions": "We built a shelter.",
            }
        ),
        encoding="utf-8",
    )
    store = _store(tmp_path)

    record = create_from_manifest(manifest, store, approve=True)

    assert record.status == "approved"
    assert record.video_path is not None
    copied = store.media_dir / record.video_path
    assert copied.is_file()
    assert store.recall("What did we build last time?")[0][0].id == record.id


def test_media_lifecycle_import_approve_recall_delete(
    tmp_path: Path,
) -> None:
    source = tmp_path / "lifecycle.mp4"
    source.write_bytes(b"video")
    manifest = tmp_path / "lifecycle.json"
    manifest.write_text(
        json.dumps(
            {
                "title": "Lifecycle shelter",
                "session": 6,
                "description": "A shelter with a sensor.",
                "video": "lifecycle.mp4",
                "transcript": [
                    {
                        "start": 0,
                        "end": 10,
                        "text": "We built a shelter.",
                    }
                ],
                "keyframes": [
                    {"time": 5, "caption": "A green roof over a shelter."}
                ],
            }
        ),
        encoding="utf-8",
    )
    store = _store(tmp_path)

    record = create_from_manifest(manifest, store, approve=False)
    assert record.status == "pending"
    assert store.recall("What did we build last time?") == []

    approved = store.approve(record.id)
    assert approved is not None
    matches = store.recall("What did we build last time?")
    assert matches[0][0].id == record.id

    assert store.delete(record.id) is True
    assert store.recall("What did we build last time?") == []
    assert record.video_path is not None
    assert not (store.media_dir / record.video_path).exists()


def test_project_api_lists_only_approved_and_supports_delete(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    pending = _project(store, title="Pending project", status="pending")
    approved = _project(store, title="Approved project", status="approved")
    client = _member_client(tmp_path, store)

    listing = client.get("/api/projects").json()
    assert [item["id"] for item in listing["projects"]] == [approved]

    assert client.get(f"/api/projects/{pending}").status_code == 404
    assert client.get(f"/api/projects/{approved}").status_code == 200

    client.post(
        "/api/coach/login", json={"pin": "246810"}
    )
    approved_body = client.post(
        f"/api/projects/{pending}/approve"
    ).json()
    assert approved_body["status"] == "approved"

    deleted = client.delete(f"/api/projects/{approved}")
    assert deleted.status_code == 200
    assert store.get(approved) is None


def test_ask_recalls_an_approved_project_without_names(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    project_id = _project(
        store,
        title="Cora's treehouse",
        session=4,
        description="Cora built a treehouse with a moving roof.",
    )
    client = _member_client(tmp_path, store)

    response = client.post(
        "/api/voice/ask",
        json={
            "message": "What did we build last time?",
            "age_mode": "builder",
        },
    )
    body = response.json()

    assert response.status_code == 200
    assert body["status"] == "answered"
    assert "treehouse" in body["reply"].lower()
    assert "Cora" not in body["reply"]
    assert store.get(project_id) is not None


def test_pending_project_is_not_returned_by_ask(tmp_path: Path) -> None:
    store = _store(tmp_path)
    _project(store, title="Secret pending build", status="pending")
    client = _member_client(tmp_path, store)

    body = client.post(
        "/api/voice/ask",
        json={
            "message": "What did we build last time?",
            "age_mode": "builder",
        },
    ).json()

    assert "Secret pending build" not in body["reply"]
