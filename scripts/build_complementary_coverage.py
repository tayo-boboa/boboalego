from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    load_semantic_units,
)
from bioglow.complementary_coverage import (  # noqa: E402
    build_complementary_coverage,
    write_complementary_coverage,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER = ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
UNITS = ROOT / "data" / "ontology" / "complementary-semantic-units.json"
OUTPUT = ROOT / "data" / "ontology" / "complementary-coverage.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    register = load_source_register(REGISTER)
    units = load_semantic_units(UNITS, register)
    coverage = build_complementary_coverage(register, units)
    write_complementary_coverage(coverage, args.output)
    summary = coverage.summary
    print(
        f"wrote {args.output.relative_to(ROOT).as_posix()}: "
        f"{summary['family_count']} families, "
        f"{summary['snapshot_count']} snapshots, "
        f"{summary['unit_count']} units"
    )


if __name__ == "__main__":
    main()
