"""Extract native part images and build display variants."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.assets.part_images import run_cli  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(run_cli())
