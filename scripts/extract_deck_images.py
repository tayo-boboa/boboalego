"""Extract slide-deck images locally and write a manifest."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.deck_images import (  # noqa: E402
    SCHEMA_VERSION,
    extract_deck_images,
    result_to_dict,
)

DECK_DIR = (
    REPO_ROOT
    / "docs"
    / "source"
    / "First-Inspires"
    / "First-Inspires"
    / "Team-Curricullum"
    / "Session-Slides"
)
OUTPUT_DIR = REPO_ROOT / "data" / "media" / "decks"
MANIFEST_PATH = REPO_ROOT / "data" / "ontology" / "deck-image-manifest.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deck-dir", type=Path, default=DECK_DIR)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--deck", action="append", default=None)
    args = parser.parse_args()

    decks = sorted(args.deck_dir.glob("*.pptx"))
    if args.deck:
        wanted = set(args.deck)
        decks = [path for path in decks if path.name in wanted or path.stem in wanted]
    if not decks:
        raise SystemExit("no decks found")

    results = []
    for deck in decks:
        result = extract_deck_images(deck, args.output_dir)
        results.append(result_to_dict(result))
        print(deck.name, result.summary)

    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(
        json.dumps(
            {
                "schema_version": SCHEMA_VERSION,
                "decks": results,
            },
            indent=2,
            ensure_ascii=False,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    print("manifest", args.manifest)


if __name__ == "__main__":
    main()
