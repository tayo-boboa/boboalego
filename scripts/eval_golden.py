"""Run the fixed evaluation gate (spec 0008, T-017).

Examples
--------
    python scripts/eval_golden.py --suite golden
    python scripts/eval_golden.py --suite safety
    python scripts/eval_golden.py --suite ocr
    python scripts/eval_golden.py --suite latency
    python scripts/eval_golden.py --all --report

Exit codes: 0 when no measured gate fails, 1 when one does, 2 on a harness or
fixture error. A pending suite is reported as pending and does not fail the
run by itself.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow import eval_harness as harness  # noqa: E402

QUERIES = [
    "What is a habitat?",
    "How do the treehouse sensors work?",
    "What are the Session 1 outcomes?",
    "What does camouflage mean?",
    "Which pieces build the tree model?",
    "How long is the team presentation?",
    "What is the challenge in Session 3?",
    "Which session focuses on the Team Model?",
    "What career is highlighted in Session 1?",
    "What are the key vocabulary words?",
]


def _retrieval_probe() -> list[float] | None:
    """Time 50 hybrid searches on the local index, or None if unavailable."""
    try:
        from bioglow.config import Settings
        from bioglow.ingest.embed import FastEmbedEmbedder
        from bioglow.retrieval import Index, IndexFilters

        settings = Settings.from_env()
        index = Index(
            db_path=settings.db_path,
            chroma_dir=settings.chroma_dir,
            embedder=FastEmbedEmbedder(),
        )
        filters = IndexFilters(approved=True)
        index.hybrid_search(
            QUERIES[0], filters=filters, final_limit=10
        )
        times: list[float] = []
        for position in range(50):
            started = time.perf_counter()
            index.hybrid_search(
                QUERIES[position % len(QUERIES)],
                filters=filters,
                final_limit=10,
            )
            times.append((time.perf_counter() - started) * 1000)
        return times
    except Exception as error:  # noqa: BLE001 - report pending, not a crash
        print(f"latency: retrieval probe unavailable ({error})", file=sys.stderr)
        return None


def _plan_probe() -> object | None:
    try:
        from bioglow.build_lab.content import inventory_from_availability
        from bioglow.build_lab.game_plan import build_game_plan
        from bioglow.build_lab.types import LearnerProfile

        child = LearnerProfile(kind="child", age_band="builder")
        inventory = inventory_from_availability()

        def run() -> object:
            return build_game_plan(
                "a game that sorts leaves by colour",
                inventory=inventory,
                child=child,
                age_band="builder",
                answers={},
                strategy="core",
            )

        run()
        return run
    except Exception as error:  # noqa: BLE001 - report pending, not a crash
        print(f"latency: plan probe unavailable ({error})", file=sys.stderr)
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--suite",
        action="append",
        choices=["golden", "safety", "ocr", "latency"],
        help="run one suite; repeat to run several",
    )
    parser.add_argument("--all", action="store_true")
    parser.add_argument(
        "--report",
        action="store_true",
        help="write the JSON report under data/reports/",
    )
    parser.add_argument("--report-path", type=Path)
    parser.add_argument(
        "--json", action="store_true", help="print the full report"
    )
    args = parser.parse_args(argv)

    selected = set(args.suite or [])
    if args.all:
        selected = {"golden", "safety", "ocr", "latency"}
    if not selected:
        parser.error("choose --suite ... or --all")

    suites: dict[str, dict[str, object]] = {}
    try:
        if "golden" in selected:
            suites["golden"] = harness.run_golden(
                harness.load_golden(REPO_ROOT / harness.GOLDEN_PATH)
            )
        if "safety" in selected:
            suites["safety"] = harness.run_safety(
                harness.load_safety(REPO_ROOT / harness.SAFETY_PATH)
            )
        if "ocr" in selected:
            suites["ocr"] = harness.run_ocr(
                REPO_ROOT / harness.OCR_PATH
            )
        if "latency" in selected:
            suites["latency"] = harness.run_latency(
                retrieval=_retrieval_probe, plan=_plan_probe()
            )
    except harness.HarnessError as error:
        print(f"evaluation harness error: {error}", file=sys.stderr)
        return 2

    report = harness.build_report(suites)  # type: ignore[arg-type]
    for name, suite in report["suites"].items():
        gates = ", ".join(
            f"{gate['id']}:{gate['status']}" for gate in suite["gates"]
        )
        print(f"{name:8s} {suite['status']:7s} {gates}")

    if args.report or args.report_path:
        path = args.report_path or (
            REPO_ROOT / harness.default_report_path()
        )
        written = harness.write_report(report, path)
        print(f"report: {written}")

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))

    return 0 if report["gate"]["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
