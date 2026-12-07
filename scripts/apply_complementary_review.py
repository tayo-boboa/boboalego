"""Apply the T-081 complementary review evidence to governed artifacts."""

from __future__ import annotations

from pathlib import Path

from bioglow.coach_archive_annotations import (
    load_semantic_units,
    write_semantic_units,
)
from bioglow.complementary_coverage import (
    build_complementary_coverage,
    write_complementary_coverage,
)
from bioglow.complementary_review import (
    apply_review_evidence,
    load_review_evidence,
)
from bioglow.source_register import (
    load_source_register,
    write_source_register,
)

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
COVERAGE = ROOT / "data" / "ontology" / "complementary-coverage.json"


def main() -> None:
    register = load_source_register(REGISTER)
    units = load_semantic_units(UNITS, register)
    evidence = load_review_evidence(EVIDENCE, register, units)
    applied_register, applied_units = apply_review_evidence(
        register, units, evidence
    )

    write_source_register(applied_register, REGISTER)
    register = load_source_register(REGISTER)
    write_source_register(register, REGISTER)

    write_semantic_units(applied_units, UNITS)
    units = load_semantic_units(UNITS, register)
    write_semantic_units(units, UNITS)

    coverage = build_complementary_coverage(register, units)
    write_complementary_coverage(coverage, COVERAGE)
    print(
        f"applied review evidence to {len(register.source_families)} families, "
        f"{len(register.snapshots)} snapshots, {len(units.units)} units"
    )


if __name__ == "__main__":
    main()
