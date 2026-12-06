"""Promote linked Book 1 and Book 2 build visuals to typed diagrams."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.book_build_visuals import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
