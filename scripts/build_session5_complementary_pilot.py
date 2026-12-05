from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    load_semantic_units,
)
from bioglow.complementary_annotations import (  # noqa: E402
    load_complementary_annotations,
)
from bioglow.session5_complementary import (  # noqa: E402
    build_session5_complementary_pilot,
    write_session5_complementary_pilot,
)
from bioglow.source_register import load_source_register  # noqa: E402

SESSION_5 = ROOT / "data" / "ontology" / "session-5.json"
REGISTER = ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
UNITS = ROOT / "data" / "ontology" / "complementary-semantic-units.json"
ANNOTATIONS = ROOT / "data" / "ontology" / "complementary-page-annotations.json"
OUTPUT = ROOT / "data" / "ontology" / "session-5-complementary.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    session5 = json.loads(SESSION_5.read_text(encoding="utf-8"))
    register = load_source_register(REGISTER)
    units = load_semantic_units(UNITS, register)
    annotations = load_complementary_annotations(ANNOTATIONS, register)
    pilot = build_session5_complementary_pilot(session5, register, units, annotations)
    write_session5_complementary_pilot(pilot, args.output)
    print(
        f"wrote {args.output.relative_to(ROOT).as_posix()}: "
        f"{len(pilot['sources'])} sources, {len(pilot['units'])} units"
    )


if __name__ == "__main__":
    main()
