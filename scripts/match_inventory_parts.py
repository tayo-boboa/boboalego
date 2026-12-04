"""Report inventory image-to-concept match coverage and review queue."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.matching.part_matching import (  # noqa: E402
    load_inventory_assets,
    load_links,
    matching_report,
)
from bioglow.vocabulary.registry import load_vocabulary  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-046 inventory/concept matching QA.")
    parser.add_argument(
        "--seed",
        type=Path,
        default=REPO_ROOT / "data/media/build/parts/_vocabulary.seed.json",
    )
    parser.add_argument(
        "--assets-root",
        type=Path,
        default=REPO_ROOT / "data/media/build",
    )
    parser.add_argument(
        "--links",
        type=Path,
        default=None,
        help="optional reviewed/candidate link JSON",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=REPO_ROOT / "data/reports/t046-inventory-matching.json",
    )
    args = parser.parse_args(argv)

    try:
        registry = load_vocabulary(args.seed)
        assets = load_inventory_assets(registry, args.assets_root)
        links = load_links(args.links) if args.links else ()
        report = matching_report(registry, links, registry.occurrences)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"T-046 error: {exc}", file=sys.stderr)
        return 2

    report["inventory_assets"] = len(assets)
    report["links"] = [
        {
            "element_id": link.element_id,
            "concept_id": link.concept_id,
            "match_method": link.match_method,
            "confidence": link.confidence,
            "review_state": link.review_state,
            "match_evidence": dict(link.match_evidence),
        }
        for link in links
    ]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        "T-046: "
        f"{report['reviewed_links']} reviewed, "
        f"{report['pending_links']} pending, "
        f"{report['unmatched_elements']} unmatched, "
        f"{report['unsupported_links']} unsupported -> {args.report}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
