"""Import a local project manifest into the team's project memory."""

from __future__ import annotations

import argparse
from pathlib import Path

from bioglow.api.auth import KidStore
from bioglow.config import Settings
from bioglow.media.memory import ProjectStore, import_manifest


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import a local project manifest into project memory."
    )
    parser.add_argument(
        "manifest",
        type=Path,
        help="JSON manifest with title, session, transcript, keyframes, and optional video",
    )
    parser.add_argument(
        "--approve",
        action="store_true",
        help="approve the project immediately instead of leaving it pending",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=None,
        help="project SQLite path (default: data/projects.sqlite3)",
    )
    parser.add_argument(
        "--media-dir",
        type=Path,
        default=None,
        help="local media root (default: data/media)",
    )
    args = parser.parse_args()

    settings = Settings.from_env()
    kid_store = KidStore(
        settings.db_path, settings.team_name, settings.team_code
    )
    team = kid_store.team_for_code(settings.team_code)
    names = (
        tuple(member.nickname for member in kid_store.list_members(team.id))
        if team is not None
        else ()
    )
    store = ProjectStore(
        db_path=args.db or settings.data_dir / "projects.sqlite3",
        media_dir=args.media_dir or settings.media_dir,
        known_names=names,
    )
    record = import_manifest(
        args.manifest, approve=args.approve, store=store
    )
    print(f"imported {record.id}")
    print(f"title: {record.title}")
    print(f"status: {record.status}")
    print(f"session: {record.session}")
    if record.video_path:
        print(f"video: {record.video_path}")


if __name__ == "__main__":
    main()
