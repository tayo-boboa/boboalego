"""Deterministic golden questions over the supplement-build sidecar artifacts.

Each question resolves to a small actual-value dictionary that is compared
against the expected subset in ``tests/eval/supplement_build_qa.json``. The
suite is a self-check of the committed artifacts, not an approval.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from bioglow.build_guide_semantics import confidence_band

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "tests" / "eval" / "supplement_build_qa.json"
REGISTRY = ROOT / "data" / "ontology" / "supplement-build-registry.json"
PAGES = ROOT / "data" / "ontology" / "supplement-build-pages.json"
PARTS = ROOT / "data" / "ontology" / "supplement-build-parts.json"
SUBSTITUTIONS = ROOT / "data" / "ontology" / "part-substitutions.json"
RECONCILIATION = ROOT / "data" / "ontology" / "book2-inventory-reconciliation.json"


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_documents(root: Path = ROOT) -> dict[str, Any]:
    return {
        "registry": _load(root / REGISTRY.relative_to(ROOT)),
        "pages": _load(root / PAGES.relative_to(ROOT)),
        "parts": _load(root / PARTS.relative_to(ROOT)),
        "substitutions": _load(root / SUBSTITUTIONS.relative_to(ROOT)),
        "reconciliation": _load(root / RECONCILIATION.relative_to(ROOT)),
    }


def _find_build(documents: dict[str, Any], build_id: str) -> dict[str, Any]:
    for build in documents["registry"]["builds"]:
        if build["build_id"] == build_id:
            return build
    raise KeyError(f"unknown build: {build_id}")


def _find_page(documents: dict[str, Any], record_id: str) -> dict[str, Any]:
    for build in documents["pages"]["builds"]:
        for page in build["pages"]:
            if page["record_id"] == record_id:
                return page
    raise KeyError(f"unknown record: {record_id}")


def _find_piece(page: dict[str, Any], label: str) -> dict[str, Any]:
    for piece in page["pieces_needed"]:
        if label in str(piece["label"]):
            return piece
    raise KeyError(f"unknown piece label: {label}")


def _resolve(case: dict[str, Any], documents: dict[str, Any]) -> dict[str, Any]:
    kind = case["kind"]
    values = case.get("input") or {}
    expect = case.get("expect") or {}

    if kind == "build_lookup":
        build = _find_build(documents, values["build_id"])
        return {
            key: build.get(key)
            for key in expect
        }

    if kind == "page_lookup":
        page = _find_page(documents, values["record_id"])
        provenance = page["provenance"]
        return {
            "record_id": page["record_id"],
            "title_prefix": str(page["title"]).split(" — ")[0],
            "pdf_page": provenance["pdf_page"],
            "printed_page": provenance["printed_page"],
            "source_pdf": provenance["source_pdf"],
            "review_state": page["review_state"],
            "rights_status": page["rights_status"],
        }

    if kind == "part_candidate":
        page = _find_page(documents, values["record_id"])
        piece = _find_piece(page, values["label"])
        return {
            "candidate_design_id": piece["candidate_design_id"],
            "confidence": piece["confidence"],
            "confidence_band": piece["confidence_band"],
            "confidence_score": piece["confidence_score"],
        }

    if kind == "substitute_check":
        edges = [
            edge
            for edge in documents["substitutions"]["edges"]
            if edge["from_part_id"] == values["from_part_id"]
        ]
        return {
            "edge_count": len(edges),
            "relations": sorted({edge["relation"] for edge in edges}),
            "all_coach_confirmed": all(
                edge["requires_coach_confirmation"] for edge in edges
            ),
            "auto_apply": False,
            "review_states": sorted({edge["review_state"] for edge in edges}),
        }

    if kind == "substitute_edge":
        for edge in documents["substitutions"]["edges"]:
            if edge["edge_id"] == values["edge_id"]:
                return {
                    "relation": edge["relation"],
                    "to_part_id": edge["to_part_id"],
                    "availability": edge.get("availability"),
                    "availability_sources": edge.get("availability_sources"),
                    "requires_coach_confirmation": edge[
                        "requires_coach_confirmation"
                    ],
                    "review_state": edge["review_state"],
                    "rights_status": edge["rights_status"],
                }
        raise KeyError(f"unknown edge: {values['edge_id']}")

    if kind in {"verification_check", "safety_check"}:
        page = _find_page(documents, values["record_id"])
        field = (
            "verification_checks"
            if kind == "verification_check"
            else "safety_checks"
        )
        matches = [
            check
            for check in page[field]
            if values["contains"].lower() in check["text"].lower()
        ]
        if not matches:
            raise KeyError(f"no matching check in {values['record_id']}")
        check = matches[0]
        return {
            "claim_type": check["claim_type"],
            "coach_only": check["coach_only"],
            "section": check["citation"]["section"],
            "review_state": check["review_state"],
            "rights_status": check["rights_status"],
        }

    if kind == "inventory_reconciliation":
        return dict(documents["reconciliation"]["summary"])

    if kind == "confidence_band":
        band, score = confidence_band(values["confidence"])
        return {"band": band, "score": score}

    raise KeyError(f"unknown case kind: {kind}")


def evaluate(root: Path = ROOT) -> dict[str, Any]:
    cases = json.loads((root / CASES.relative_to(ROOT)).read_text(encoding="utf-8"))
    documents = load_documents(root)
    results: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for case in cases["cases"]:
        actual = _resolve(case, documents)
        expected = case.get("expect") or {}
        mismatches = {
            key: {"expected": value, "actual": actual.get(key)}
            for key, value in expected.items()
            if actual.get(key) != value
        }
        result = {
            "case_id": case["case_id"],
            "kind": case["kind"],
            "passed": not mismatches,
            "actual": actual,
        }
        if mismatches:
            result["mismatches"] = mismatches
            failures.append(result)
        results.append(result)
    return {
        "suite_id": cases["suite_id"],
        "cases": len(results),
        "passed": len(results) - len(failures),
        "failed": len(failures),
        "results": results,
        "failures": failures,
    }


def main() -> int:
    report = evaluate()
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
