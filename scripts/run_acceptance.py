"""Run the ten-session acceptance harness and write the release report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.acceptance import REPORT_PATH, run_acceptance  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    args = parser.parse_args(argv)

    report = run_acceptance(write=False)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"acceptance: {len(report['entries'])} entries, "
        f"{len(report['failures'])} failure(s)"
    )
    print(f"gates: {report['gates']}")
    print(f"report: {args.report}")
    print(
        f"release: blocked (allowed={report['release_allowed']}); "
        f"{'; '.join(report['release_blocked_reasons'])}"
    )
    if report["acceptance_blocked"]:
        print("ACCEPTANCE BLOCKED", file=sys.stderr)
        return 1
    print("acceptance gate: pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
