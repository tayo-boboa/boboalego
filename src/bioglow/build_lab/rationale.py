"""Source-stated rationale projection for the Bag 7 pilot.

The text is quoted. The function returns None when the source lists the part but
gives no reason; the caller says the guide does not say why.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from bioglow.build_lab.resolver import canonical_hash
from bioglow.build_lab.types import Provenance, Rationale

RATIONALE_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "ontology"
    / "bag7-selection-rationales.json"
)


def rationale_for_step(step_id: str) -> Rationale | None:
    raw = json.loads(RATIONALE_PATH.read_text(encoding="utf-8"))
    for record in raw.get("selection_rationales", []):
        if record.get("step_id") != step_id:
            continue
        evidence = record.get("evidence") or {}
        provenance = Provenance(
            klass="source_step",
            source_kind="build_guide",
            locator={
                "source_id": evidence.get("source_id"),
                "source_path": evidence.get("source_id"),
                "source_pdf": evidence.get("source_id"),
                "pdf_page": evidence.get("page"),
                "printed_page": evidence.get("page"),
                "step_key": str(evidence.get("step") or ""),
                "step_id": step_id,
                "chunk_id": evidence.get("chunk_id"),
                "hash": canonical_hash(record),
            },
            review_state=str(record.get("review_state") or "source_stated"),
            approval_state="approved",
            rights_status="provided",
            badge="Source-stated",
            evidence_tier="build_backed",
        )
        return Rationale(
            rationale_id=str(record["rationale_id"]),
            occurrence_id=str(record["occurrence_id"]),
            goal=str(record.get("goal") or ""),
            rationale_text=str(record.get("rationale_text") or ""),
            claim_type=str(record.get("claim_type") or "source_stated"),
            review_state=str(record.get("review_state") or "source_stated"),
            availability_independent=True,
            rationale_status="source_stated",
            evidence={
                "source_id": evidence.get("source_id"),
                "page": evidence.get("page"),
                "step": evidence.get("step"),
                "span": evidence.get("span"),
            },
            provenance=provenance,
        )
    return None


def rationale_coverage() -> Mapping[str, Any]:
    return {
        "sub_build_id": "lift-research-device",
        "sub_build_steps": 41,
        "occurrences": 12,
        "rationales": 10,
        "absent": 2,
        "complete_bom": False,
        "scope": "pilot",
    }
