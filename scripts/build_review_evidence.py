"""Build per-record review evidence and migrate the 63-unit XLR evidence."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.review_evidence import (  # noqa: E402
    EVIDENCE_PATH,
    MIGRATION_PATH,
    migrate_complementary_evidence,
    write_evidence,
    write_migration_report,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=EVIDENCE_PATH)
    parser.add_argument("--migration", type=Path, default=MIGRATION_PATH)
    args = parser.parse_args(argv)

    batch, report = migrate_complementary_evidence()
    write_evidence(batch, args.evidence)
    write_migration_report(report, args.migration)
    print(
        f"wrote {args.evidence}: {len(batch.content_reviews)} content records, "
        f"{len(batch.rights_clearances)} rights records"
    )
    print(
        f"migrated {report['units']} units, {report['families']} families, "
        f"{report['snapshots']} snapshots; rights={report['rights_status']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
