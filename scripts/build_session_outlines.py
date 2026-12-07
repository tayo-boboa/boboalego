"""Generate the ten-session outline and index from the ontology."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.session_outline import (  # noqa: E402
    DEFAULT_OUT_DIR,
    build_index,
    build_session_outline,
    load_bundle,
    write_outlines,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument(
        "--check",
        action="store_true",
        help="regenerate in memory and fail if the committed files differ",
    )
    args = parser.parse_args(argv)

    bundle = load_bundle()
    if args.check:
        problems: list[str] = []
        expected = {
            args.out / f"session-{number}.md": build_session_outline(
                bundle, f"session-{number}"
            )
            for number in range(1, 11)
        }
        expected[args.out / "index.md"] = build_index(bundle)
        for path, content in expected.items():
            if not path.is_file():
                problems.append(f"{path} (missing)")
            elif path.read_text(encoding="utf-8") != content:
                problems.append(str(path))
        if problems:
            print("outline files are stale:", file=sys.stderr)
            for problem in problems:
                print(f"  {problem}", file=sys.stderr)
            return 1
        print("outline files match the ontology")
        return 0

    written = write_outlines(bundle, args.out)
    print(f"wrote {len(written)} outline files to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
