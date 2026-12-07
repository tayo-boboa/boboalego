"""Build metadata-only retrieval chunks for approved complementary units (T-081)."""

from __future__ import annotations

import argparse
from pathlib import Path

from bioglow.coach_archive_annotations import load_semantic_units
from bioglow.complementary_chunks import (
    build_complementary_chunks,
    write_complementary_chunks,
)
from bioglow.complementary_review import load_review_evidence
from bioglow.source_register import load_source_register

ROOT = Path(__file__).resolve().parents[1]
REGISTER = (
    ROOT
    / "data"
    / "ontology"
    / "complementary-learning-source-register.json"
)
UNITS = (
    ROOT / "data" / "ontology" / "complementary-semantic-units.json"
)
EVIDENCE = (
    ROOT / "data" / "ontology" / "complementary-review-evidence.json"
)
OUTPUT = ROOT / "data" / "chunks" / "complementary-units.jsonl"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    register = load_source_register(REGISTER)
    units = load_semantic_units(UNITS, register)
    evidence = load_review_evidence(EVIDENCE, register, units)
    chunks = build_complementary_chunks(register, units, evidence)
    write_complementary_chunks(chunks, args.output)
    print(f"wrote {args.output} ({len(chunks)} chunks)")


if __name__ == "__main__":
    main()
