"""Build the page-to-step index for the human-verify build corpus.

The source page records carry a step hint that is neither unique nor complete:

- many pages hold more than one step ("Steps 1-2");
- a few step numbers span more than one page ("Step 25, substeps 4-5");
- some pages have no step number because they are covers, references or
  unnumbered steps.

This script resolves all three cases deterministically and writes
``data/ontology/build-step-page-index.json``. Each page also records the
resolved page image, so the crop builder never has to re-derive media paths.
It reads only existing artifacts and changes no source data.

Run::

    python scripts/build_step_page_index.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bioglow.build_media import (  # noqa: E402
    BUILD_MEDIA_DIR,
    available_page_numbers,
    page_image_path,
)

PAGES_PATH = ROOT / "data" / "ontology" / "supplement-build-pages.json"
REGISTRY_PATH = ROOT / "data" / "ontology" / "supplement-build-registry.json"
OUT_PATH = ROOT / "data" / "ontology" / "build-step-page-index.json"

SUB_BUILD_RE = re.compile(r"^([A-Z]\d+)\b")
PAGE_RE = re.compile(r"#p(\d+)")
SUBSTEP_RE = re.compile(r"substeps?\s*\d+(?:\s*[-\u2013]\s*\d+)?", re.IGNORECASE)
RANGE_RE = re.compile(r"\bsteps?\s+(\d+)\s*[-\u2013]\s*(\d+)", re.IGNORECASE)
STEP_RE = re.compile(r"\bstep\s+(\d+)", re.IGNORECASE)

NON_STEP_RE = re.compile(
    r"back cover|end of instructions|no assembly|completed model reference|"
    r"finished (?:model|grabber|launcher|cooling fan)|^cover\b|\boverview\b|"
    r"^preparation\b|^printed page \d+|demonstration",
    re.IGNORECASE,
)


def parse_steps(title: str | None, step_field: str | None) -> tuple[list[int], str]:
    """Return the source step numbers named on one page, and how they were found.

    Substeps are removed first, so "Step 25, substeps 4-5" is one step, not a
    range. A range needs an explicit "Steps N-M" phrase.
    """
    text = SUBSTEP_RE.sub(" ", title or "")

    range_match = RANGE_RE.search(text)
    if range_match:
        first, last = int(range_match.group(1)), int(range_match.group(2))
        if first <= last and last - first < 40:
            return list(range(first, last + 1)), "range"

    named = sorted({int(n) for n in STEP_RE.findall(text)})
    if named:
        return named, "named"

    if step_field not in (None, ""):
        try:
            return [int(float(step_field))], "field"
        except (TypeError, ValueError):
            pass

    return [], "none"


def classify_page(
    title: str | None, steps: list[int], current_sub_build: str | None
) -> tuple[str, str | None]:
    """Classify one page and return (kind, sub_build_for_this_page).

    ``kind`` is one of ``step``, ``section``, ``reference``, ``needs_review``.
    """
    text = (title or "").strip()
    code_match = SUB_BUILD_RE.match(text)
    code = code_match.group(1) if code_match else None

    if steps:
        return "step", code or current_sub_build

    if NON_STEP_RE.search(text):
        return "reference", code or current_sub_build

    # A page that introduces a new sub-build code is its cover or reference page.
    if code and code != current_sub_build:
        return "section", code

    # A page with an existing code and no step number is an unnumbered step.
    if code and code == current_sub_build:
        return "step", code

    if re.search(r"\bstep\b|\bsteps\b", text, re.IGNORECASE):
        return "needs_review", code or current_sub_build

    return "needs_review", code or current_sub_build


def build_index() -> dict:
    pages_artifact = json.loads(PAGES_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    registry_by_id = {build["build_id"]: build for build in registry["builds"]}

    builds_out = []
    review_queue = []
    totals = defaultdict(int)

    for build in pages_artifact["builds"]:
        build_id = build["build_id"]
        media_rel = BUILD_MEDIA_DIR.get(build_id)
        available_pages = available_page_numbers(build_id)
        record_pages: set[int] = set()
        pdf_pages: set[int] = set()
        for record in build["pages"]:
            match = PAGE_RE.search(record["record_id"])
            if match:
                record_pages.add(int(match.group(1)))
            pdf_page = (record.get("provenance") or {}).get("pdf_page")
            if pdf_page:
                pdf_pages.add(int(pdf_page))
        # The PNG files are named after one of the two page numbers. Pick the
        # numbering that covers the files best: book-page images (bobsled) use
        # the record page, standalone PDFs (catapult, crazy floors) use pdf_page.
        use_pdf_page = (
            record_pages != pdf_pages
            and len(pdf_pages & available_pages) > len(record_pages & available_pages)
        )
        current_sub_build: str | None = None
        pages_out = []
        ordinal = 0

        for record in build["pages"]:
            page_match = PAGE_RE.search(record["record_id"])
            record_page = int(page_match.group(1)) if page_match else None
            provenance = record.get("provenance") or {}
            pdf_page = int(provenance["pdf_page"]) if provenance.get("pdf_page") else None
            page = pdf_page if use_pdf_page and pdf_page is not None else record_page
            printed_page = provenance.get("printed_page", record_page)
            title = record.get("title")
            steps, method = parse_steps(title, record.get("step"))
            kind, sub_build = classify_page(title, steps, current_sub_build)
            if sub_build and sub_build != current_sub_build:
                current_sub_build = sub_build
            elif sub_build is None and current_sub_build and kind == "step":
                sub_build = current_sub_build

            if kind == "step":
                ordinal += 1
            image = page_image_path(build_id, page) if page is not None else None
            pages_out.append(
                {
                    "page": page,
                    "printed_page": printed_page,
                    "record_id": record["record_id"],
                    "kind": kind,
                    "sub_build": sub_build,
                    "source_steps": steps,
                    "method": method,
                    "ordinal": ordinal if kind == "step" else None,
                    "title": title,
                    "media_dir": media_rel,
                    "image": image.relative_to(ROOT).as_posix() if image else None,
                }
            )

            totals[kind] += 1
            if image is None and page is not None:
                totals["pages_without_image"] += 1
            if kind == "needs_review":
                review_queue.append(
                    {
                        "build_id": build_id,
                        "record_id": record["record_id"],
                        "page": page,
                        "title": title,
                        "reason": "page has build content but no resolvable step",
                    }
                )

        # Invert pages -> steps. A step is (sub_build, source number) when
        # numbered, otherwise (sub_build, ordinal) for an unnumbered page.
        steps_by_key: dict[str, dict] = {}
        for page_record in pages_out:
            if page_record["kind"] != "step":
                continue
            if page_record["source_steps"]:
                for number in page_record["source_steps"]:
                    key = f"{page_record['sub_build'] or '-'}:{number}"
                    step = steps_by_key.setdefault(
                        key,
                        {
                            "step_key": key,
                            "step_id": f"{build_id}#{key}",
                            "step_number": number,
                            "sub_build": page_record["sub_build"],
                            "ordinal": page_record["ordinal"],
                            "pages": [],
                            "status": "numbered",
                        },
                    )
                    if page_record["page"] not in step["pages"]:
                        step["pages"].append(page_record["page"])
            else:
                key = f"{page_record['sub_build'] or '-'}:u{page_record['ordinal']}"
                steps_by_key[key] = {
                    "step_key": key,
                    "step_id": f"{build_id}#{key}",
                    "step_number": None,
                    "sub_build": page_record["sub_build"],
                    "ordinal": page_record["ordinal"],
                    "pages": [page_record["page"]],
                    "status": "unnumbered",
                }

        steps_out = sorted(
            steps_by_key.values(),
            key=lambda s: (
                min(s["pages"]),
                s["sub_build"] or "",
                s["step_number"] if s["step_number"] is not None else 0,
                s["ordinal"] if s["ordinal"] is not None else 0,
            ),
        )
        for step in steps_out:
            step["pages"] = sorted(step["pages"])
            if len(step["pages"]) > 1:
                totals["steps_spanning_pages"] += 1
        for page_record in pages_out:
            if len(page_record["source_steps"]) > 1:
                totals["pages_with_multiple_steps"] += 1

        builds_out.append(
            {
                "build_id": build_id,
                "title": registry_by_id.get(build_id, {}).get("title"),
                "media_dir": media_rel,
                "page_count": len(pages_out),
                "step_count": len(steps_out),
                "sub_builds": sorted({s["sub_build"] for s in steps_out if s["sub_build"]}),
                "pages": pages_out,
                "steps": steps_out,
            }
        )

    totals["builds"] = len(builds_out)
    totals["pages"] = sum(b["page_count"] for b in builds_out)
    totals["steps"] = sum(b["step_count"] for b in builds_out)
    totals["needs_review"] = len(review_queue)

    return {
        "artifact_id": "build-step-page-index",
        "schema_version": "1.0",
        "source": {
            "pages": "data/ontology/supplement-build-pages.json",
            "registry": "data/ontology/supplement-build-registry.json",
        },
        "rules": {
            "substeps": "removed before parsing; a substep clause is never a page step",
            "range": "an explicit 'Steps N-M' phrase yields every number in the range",
            "sub_build": "carried forward from the last leading code such as A1 or C1",
            "unnumbered": (
                "a page under an existing sub-build code with no step number "
                "is its own step"
            ),
            "section": (
                "a leading code that differs from the current sub-build is a "
                "cover or reference page"
            ),
        },
        "summary": dict(totals),
        "builds": builds_out,
        "review_queue": review_queue,
    }


def main() -> None:
    index = build_index()
    OUT_PATH.write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    summary = index["summary"]
    print(f"wrote {OUT_PATH.relative_to(ROOT)}")
    print(
        f"builds={summary['builds']} pages={summary['pages']} steps={summary['steps']} "
        f"multi_step_pages={summary['pages_with_multiple_steps']} "
        f"spanning_steps={summary['steps_spanning_pages']} "
        f"review={summary['needs_review']}"
    )


if __name__ == "__main__":
    main()
