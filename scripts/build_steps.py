"""Build step records, vision captions, and Build Mode assets."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.build_steps import run_cli  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(run_cli())
