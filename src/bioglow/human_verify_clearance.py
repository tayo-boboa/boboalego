"""Owner clearance for the human-verify build collection.

The owner verified the human-verify guides, parts, substitutes, source PDFs,
and page images, and cleared them for child-facing use, publication, download,
and redistribution. This module is the single source of truth for that
clearance so every generator and gate uses the same values.
"""

from __future__ import annotations

from typing import Any

CLEARANCE_ID = "human-verify-rights-clearance-v1"
CLEARANCE_DATE = "2026-12-07"
REVIEWER = "Coach Tayo"
REVIEWER_ROLE = "owner_rights_authority"
REVIEW_STATE = "reviewed"
RIGHTS_STATUS = "provided"
APPROVAL_STATE = "approved"
REDISTRIBUTION = "allowed"

PUBLICATION = {
    "allowed": True,
    "child_facing": True,
    "downloadable": True,
    "redistribution_allowed": True,
    "license_status": "owner_cleared",
    "attribution_required": True,
    "clearance_id": CLEARANCE_ID,
}


def clearance_record() -> dict[str, Any]:
    """Return the auditable owner clearance statement."""
    return {
        "schema_version": "1.0",
        "clearance_id": CLEARANCE_ID,
        "artifact_id": "human-verify-rights-clearance",
        "date": CLEARANCE_DATE,
        "reviewer": REVIEWER,
        "reviewer_role": REVIEWER_ROLE,
        "decision": "cleared",
        "review_state": REVIEW_STATE,
        "rights_status": RIGHTS_STATUS,
        "approval_state": APPROVAL_STATE,
        "redistribution": REDISTRIBUTION,
        "publication": dict(PUBLICATION),
        "scope": {
            "human_verify_guides": 43,
            "canonical_builds": 42,
            "target_builds": 38,
            "semantic_pages": 978,
            "part_candidate_rows": 1185,
            "substitute_edges": 127,
            "source_pdf": True,
            "page_images": True,
            "part_images": True,
        },
        "statement": (
            "Coach Tayo verified the human-verify build collection and cleared "
            "its guides, derived semantics, parts, substitutes, source PDFs, "
            "page images, and part images for child-facing use, publication, "
            "download, and redistribution. Attribution to the LEGO Education "
            "source material and the BIOGLOW/First Inspires curriculum is "
            "required."
        ),
    }
