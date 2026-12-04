"""Run the T-012 ingestion QA gate and optional atomic publish."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.qa import run_qa_cli  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(run_qa_cli())
