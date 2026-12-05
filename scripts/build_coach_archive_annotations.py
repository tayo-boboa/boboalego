"""Build coach-practice and archived-FIRST annotations (T-065)."""

from __future__ import annotations

from pathlib import Path

from bioglow.coach_archive_annotations import (
    build_coach_archive_annotations,
    write_coach_archive_annotations,
)
from bioglow.source_register import load_source_register

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "data" / "ontology" / "extended-learning-source-register.json"
RESEARCH = (
    ROOT
    / "docs"
    / "research"
    / "2026-12-05-extended-learning-resources-evidence-register.json"
)
OUTPUT = ROOT / "data" / "ontology" / "coach-archive-semantic-units.json"


def main() -> None:
    register = load_source_register(REGISTER)
    batch = build_coach_archive_annotations(ROOT, RESEARCH, register)
    write_coach_archive_annotations(batch, OUTPUT)
    print(f"wrote {OUTPUT} ({len(batch.units)} units)")


if __name__ == "__main__":
    main()
