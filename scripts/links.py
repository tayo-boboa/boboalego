"""Extract, snapshot, and approve BIOGLOW index links."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.links import run_link_cli  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(run_link_cli())
