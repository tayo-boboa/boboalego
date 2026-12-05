"""Build optional family-engagement annotations (T-067)."""

from __future__ import annotations

from pathlib import Path

from bioglow.family_engagement_annotations import (
    build_family_engagement_annotations,
    write_family_engagement_annotations,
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
OUTPUT = ROOT / "data" / "ontology" / "family-engagement-semantic-units.json"


def main() -> None:
    register = load_source_register(REGISTER)
    batch = build_family_engagement_annotations(ROOT, RESEARCH, register)
    write_family_engagement_annotations(batch, OUTPUT)
    print(f"wrote {OUTPUT} ({len(batch.units)} units)")


if __name__ == "__main__":
    main()
