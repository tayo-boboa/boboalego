"""Bind extracted deck images to activities as canonical slide visuals."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.deck_visuals import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
