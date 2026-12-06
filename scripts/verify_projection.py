"""Fail when the chunk projection drops or invents ontology facts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.index_projection import (  # noqa: E402
    default_projection_ontology,
    project_chunks,
    validate_projection,
)


def load_chunks(chunks_dir: Path) -> list[dict[str, object]]:
    chunks: list[dict[str, object]] = []
    for path in sorted(chunks_dir.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                chunks.append(json.loads(line))
    return chunks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify the index projection.")
    parser.add_argument(
        "--chunks",
        type=Path,
        default=REPO_ROOT / "data" / "chunks",
    )
    args = parser.parse_args(argv)

    ontology = default_projection_ontology()
    chunks = project_chunks(load_chunks(args.chunks), ontology=ontology)
    problems = validate_projection(chunks, ontology=ontology)
    if problems:
        print("projection problems:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1
    present = {
        chunk["session_id"]
        for chunk in chunks
        if chunk.get("session_id")
    }
    missing = sorted(set(ontology.session_ids) - present)
    if missing:
        print(f"missing sessions: {', '.join(missing)}", file=sys.stderr)
        return 1
    print(
        f"projection ok: {len(chunks)} chunks, "
        f"{len(present)} sessions, {len(ontology.units)} units"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
