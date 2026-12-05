"""Build reviewed visual descriptions for text-missing extracted layers (T-069)."""

from __future__ import annotations

from pathlib import Path

from bioglow.extended_extraction import load_extended_extraction
from bioglow.source_register import load_source_register
from bioglow.visual_descriptions import (
    build_visual_descriptions,
    write_visual_descriptions,
)

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "data" / "ontology" / "extended-learning-source-register.json"
EXTRACTION = ROOT / "data" / "ontology" / "extended-learning-extraction.json"
OUTPUT = ROOT / "data" / "ontology" / "extended-learning-visual-descriptions.json"


def main() -> None:
    register = load_source_register(REGISTER)
    extraction = load_extended_extraction(EXTRACTION, register)
    batch = build_visual_descriptions(extraction)
    write_visual_descriptions(batch, OUTPUT)
    print(f"wrote {OUTPUT} ({len(batch.descriptions)} descriptions)")


if __name__ == "__main__":
    main()
