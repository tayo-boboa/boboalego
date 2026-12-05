"""Build the governed extended-learning source register (T-063)."""

from __future__ import annotations

from pathlib import Path

from bioglow.source_register import build_source_register, write_source_register

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = (
    ROOT
    / "docs"
    / "research"
    / "2026-12-05-extended-learning-resources-evidence-register.json"
)
OUTPUT = ROOT / "data" / "ontology" / "extended-learning-source-register.json"


def main() -> None:
    register = build_source_register(ROOT, RESEARCH)
    write_source_register(register, OUTPUT)
    print(f"wrote {OUTPUT} ({len(register.sources)} sources)")


if __name__ == "__main__":
    main()
