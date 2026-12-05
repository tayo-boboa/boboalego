from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bioglow.complementary_corpus import build_complementary_corpus  # noqa: E402

REGISTER = ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
UNITS = ROOT / "data" / "ontology" / "complementary-semantic-units.json"


def main() -> None:
    corpus = build_complementary_corpus()
    corpus.write(REGISTER, UNITS)
    print(
        f"wrote {REGISTER.name} "
        f"({len(corpus.register.source_families)} families, "
        f"{len(corpus.register.snapshots)} snapshots) and "
        f"{UNITS.name} ({len(corpus.units.units)} units)"
    )


if __name__ == "__main__":
    main()
