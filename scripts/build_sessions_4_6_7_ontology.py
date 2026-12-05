"""Build the Sessions 4, 6, and 7 content-ontology batch (T-058)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "data" / "chunks"
OUTPUT = ROOT / "data" / "ontology" / "sessions-4-6-7.json"

SOURCE_HASHES = {
    "session-guide": "1d75a04a887f4abb1e682619d2b92038b3fa6ef162972c3083204ec9948722db",
    "student-engineering-book": "5435cc0e815c947fbb4ed9d25dfc5d14fcfb30d7beb4e4e090994f46d9a1083b",
    "slides-4": "2eb82b72b468acecdb9a6727f5162e4b8752bdad0af651efb2ed693e220216b0",
    "slides-6": "329e32f4a352b7170118342b9fa06c36609481a51ae4c1db242b9b67bda91f24",
    "slides-7": "a64782841824889f571c0d93db683f4a4245c55047a2f3ea92a6c5b58f30d850",
    "team-reviewing-flowchart": "1d44224ceededcc01d5f2135d35b8a28643f0a97433ba7ab9578e978253ef98b",
    "team-scope-sequence": "158d6ac96ad7d833ff883f6bb24ce5052b1ca8c2358d01b75edd6f7612975e54",
    "video-4": "37064d79386ccb6b204072d32e2b611ebd2136a344daef780e0b7da4ee0f9e13",
    "video-6": "9f25288a97914e788e000e942ee0636928ce9390d03998538dfaff2e4405b067",
    "video-7": "6fbb7e08e99e20cabe8c8dcbb3abe09b51a69b3d395bd9245a7e04994a041079",
}

HOW = {
    "orient_recall": "Orient the team and connect the slide to what they already know.",
    "define_explain": "Define the term and connect it to the rainforest example.",
    "prompt_discussion": "Ask the guiding questions and let the team discuss.",
    "demonstrate": "Show the example and explain what it represents.",
    "build_code": "Guide the team to build and test the source model or program.",
    "practice_apply": "Have the team apply the skill using the source materials.",
    "design_create": "Invite the team to adapt or create with the available pieces.",
    "reflect_share": "Have the team share what they built or learned.",
    "logistics_safety_cleanup": "Give the logistics instruction and confirm materials are stored.",
}

ACTION = {
    "orient_recall": "Listen, recall, and connect to the team's prior experience.",
    "define_explain": "Listen, define the term, and give an example.",
    "prompt_discussion": "Discuss the guiding questions with the team.",
    "demonstrate": "Observe and describe the example.",
    "build_code": "Build and test the source model or program.",
    "practice_apply": "Practice the skill with the team.",
    "design_create": "Create or adapt a model and explain the choice.",
    "reflect_share": "Share the team's work and explain the story.",
    "logistics_safety_cleanup": "Store materials and prepare for the next session.",
}

ASSISTANT = {
    "orient_recall": ["explain"],
    "define_explain": ["explain"],
    "prompt_discussion": ["prompt_reflection"],
    "demonstrate": ["explain", "locate"],
    "build_code": ["guide_procedure", "locate"],
    "practice_apply": ["guide_procedure"],
    "design_create": ["brainstorm", "compare"],
    "reflect_share": ["summarize", "prompt_reflection"],
    "logistics_safety_cleanup": ["locate"],
}

SLIDE_MAP: dict[str, dict[int, tuple[str, tuple[str, ...], str]]] = {
    "slides-4": {
        1: ("orient_recall", ("outcome-4-1", "outcome-4-2"), "session opener"),
        2: ("orient_recall", ("outcome-4-1", "outcome-4-2"), "review"),
        3: ("define_explain", ("outcome-4-1", "outcome-4-2"), "vocabulary"),
        4: ("orient_recall", ("outcome-4-2",), "Core Values discussion"),
        5: ("prompt_discussion", ("outcome-4-1", "outcome-4-2"), "guiding questions"),
        6: ("build_code", ("outcome-4-1",), "Treehouse Camp lesson"),
        7: ("practice_apply", ("outcome-4-1", "outcome-4-2"), "motor program"),
        8: ("prompt_discussion", ("outcome-4-2",), "guiding questions"),
        9: ("design_create", ("outcome-4-2",), "camouflage challenge"),
        10: ("practice_apply", ("outcome-4-1",), "challenge"),
        11: ("reflect_share", ("outcome-4-1", "outcome-4-2"), "share"),
    },
    "slides-6": {
        1: ("orient_recall", ("outcome-6-1", "outcome-6-2"), "session opener"),
        2: ("orient_recall", ("outcome-6-1", "outcome-6-2"), "review"),
        3: ("define_explain", ("outcome-6-1", "outcome-6-2"), "vocabulary"),
        4: ("orient_recall", ("outcome-6-1",), "Core Values discussion"),
        5: ("prompt_discussion", ("outcome-6-1",), "guiding questions"),
        6: ("prompt_discussion", ("outcome-6-1",), "tool discussion"),
        7: ("design_create", ("outcome-6-1",), "tool build"),
        8: ("prompt_discussion", ("outcome-6-1", "outcome-6-2"), "guiding questions"),
        9: ("build_code", ("outcome-6-2",), "research device build"),
        10: ("practice_apply", ("outcome-6-2",), "sensor program"),
        11: ("define_explain", ("outcome-6-1",), "career connection"),
        12: ("define_explain", ("outcome-6-1",), "career connection"),
        13: ("reflect_share", ("outcome-6-1", "outcome-6-2"), "share"),
        14: ("logistics_safety_cleanup", (), "cleanup"),
    },
    "slides-7": {
        1: ("orient_recall", ("outcome-7-1", "outcome-7-2"), "session opener"),
        2: ("orient_recall", ("outcome-7-1", "outcome-7-2"), "review"),
        3: ("define_explain", ("outcome-7-1", "outcome-7-2"), "vocabulary"),
        4: ("orient_recall", ("outcome-7-1",), "Core Values discussion"),
        5: ("prompt_discussion", ("outcome-7-1",), "guiding questions"),
        6: ("prompt_discussion", ("outcome-7-1", "outcome-7-2"), "jobs and treehouse"),
        9: ("define_explain", ("outcome-7-1",), "career connection"),
        10: ("define_explain", ("outcome-7-1",), "career connection"),
        11: ("define_explain", ("outcome-7-1",), "career connection"),
        12: ("define_explain", ("outcome-7-1",), "career connection"),
        13: ("design_create", ("outcome-7-2",), "treehouse design"),
        14: ("design_create", ("outcome-7-2",), "tool build"),
        15: ("design_create", ("outcome-7-2",), "challenge"),
        16: ("reflect_share", ("outcome-7-1", "outcome-7-2"), "share"),
        17: ("logistics_safety_cleanup", (), "cleanup"),
    },
}


def chunks(source_id: str) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in (CHUNKS / f"{source_id}.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]


def source(
    source_id: str,
    *,
    kind: str,
    authority_role: str,
    label: str,
    audience: str,
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "kind": kind,
        "authority_role": authority_role,
        "label": label,
        "source_hash": SOURCE_HASHES[source_id],
        "rights_status": "provided",
        "approval_state": "approved",
        "audience": audience,
    }


def clean(text: str, limit: int = 220) -> str:
    return " ".join(text.split())[:limit].rstrip()


def slide_unit(
    source_id: str,
    row: dict[str, Any],
    *,
    no_direct_rationale: str,
) -> dict[str, Any]:
    slide = int(row["slide"])
    primary, outcome_ids, sequence_role = SLIDE_MAP[source_id][slide]
    no_direct = not outcome_ids
    return {
        "unit_id": f"{source_id}#s{slide:02d}",
        "unit_type": "slide",
        "source_id": source_id,
        "parent_id": None,
        "locator": {"slide": slide, "chunk_id": row["chunk_id"]},
        "pedagogical_intent": {
            "primary": primary,
            "secondary": [],
            "what": clean(str(row.get("text", ""))),
            "how": HOW[primary],
            "sequence_role": sequence_role,
            "learner_action": ACTION[primary],
            "outcome_ids": list(outcome_ids),
            "no_direct_outcome": no_direct,
            "no_direct_outcome_rationale": no_direct_rationale if no_direct else None,
        },
        "assistant_intents": ASSISTANT[primary],
        "facilitation_moves": ["ask_open_ended_question", "guide_not_tell"],
        "timing": {
            "source_stated_seconds": None,
            "estimate_seconds": None,
            "estimate_reviewer": None,
        },
        "review_state": "reviewed",
        "visual_role": None,
        "visual_message": None,
        "bounds": None,
    }


def page_unit(
    *,
    unit_id: str,
    source_id: str,
    locator: dict[str, Any],
    primary: str,
    outcome_ids: tuple[str, ...],
    section: str,
    text: str,
    no_direct_rationale: str,
) -> dict[str, Any]:
    no_direct = not outcome_ids
    return {
        "unit_id": unit_id,
        "unit_type": "page",
        "source_id": source_id,
        "parent_id": None,
        "locator": locator,
        "pedagogical_intent": {
            "primary": primary,
            "secondary": [],
            "what": clean(text),
            "how": HOW[primary],
            "sequence_role": section,
            "learner_action": ACTION[primary],
            "outcome_ids": list(outcome_ids),
            "no_direct_outcome": no_direct,
            "no_direct_outcome_rationale": no_direct_rationale if no_direct else None,
        },
        "assistant_intents": ASSISTANT[primary],
        "facilitation_moves": ["ask_open_ended_question", "guide_not_tell"],
        "timing": {
            "source_stated_seconds": None,
            "estimate_seconds": None,
            "estimate_reviewer": None,
        },
        "review_state": "reviewed",
        "visual_role": None,
        "visual_message": None,
        "bounds": None,
    }


def build() -> dict[str, Any]:
    outcomes = [
        _outcome(
            "outcome-4-1",
            "The team will build the LEGO model from the lesson and explore motor-coding blocks.",
            16,
        ),
        _outcome(
            "outcome-4-2",
            (
                "The team will discuss how scientists can observe and learn "
                "about wildlife from treehouses."
            ),
            16,
        ),
        _outcome(
            "outcome-6-1",
            "The team will build tools used by scientists to study animals in the rainforest.",
            20,
        ),
        _outcome(
            "outcome-6-2",
            "The team will add the sensor and hub to the research device model.",
            20,
        ),
        _outcome(
            "outcome-7-1",
            "The team will learn about jobs that study biodiversity.",
            22,
        ),
        _outcome(
            "outcome-7-2",
            "The team will design a treehouse where scientists can conduct their work.",
            22,
        ),
    ]

    units: list[dict[str, Any]] = []
    for source_id in ("slides-4", "slides-6", "slides-7"):
        for row in chunks(source_id):
            units.append(
                slide_unit(
                    source_id,
                    row,
                    no_direct_rationale=(
                        "Cleanup and logistics are not a Guide learning outcome."
                    ),
                )
            )

    notebook_rows = {row["chunk_id"]: row for row in chunks("student-engineering-book")}
    notebook_specs = (
        (
            "student-engineering-book#p014#c01",
            14,
            "Session 4 Activity 1",
            "practice_apply",
            ("outcome-4-1", "outcome-4-2"),
        ),
        (
            "student-engineering-book#p015#c01",
            15,
            "Session 4 Challenge",
            "practice_apply",
            ("outcome-4-1",),
        ),
        (
            "student-engineering-book#p019#c01",
            19,
            "Session 6 Activity 2 and Challenge",
            "build_code",
            ("outcome-6-2",),
        ),
        (
            "student-engineering-book#p020#c01",
            20,
            "Session 7 Activity 1 and 2",
            "design_create",
            ("outcome-7-2",),
        ),
        (
            "student-engineering-book#p028#c01",
            28,
            "Session 7 biodiversity jobs",
            "define_explain",
            ("outcome-7-1",),
        ),
        (
            "student-engineering-book#p029#c01",
            29,
            "Session 7 jobs and technology",
            "define_explain",
            ("outcome-7-1",),
        ),
    )
    for chunk_id, page, section, primary, outcome_ids in notebook_specs:
        row = notebook_rows[chunk_id]
        units.append(
            page_unit(
                unit_id=chunk_id.split("#c")[0],
                source_id="student-engineering-book",
                locator={"page": page, "section": section, "chunk_id": chunk_id},
                primary=primary,
                outcome_ids=outcome_ids,
                section=section,
                text=str(row.get("text", "")),
                no_direct_rationale="No builder outcome applies to this page.",
            )
        )

    for source_id, row in (
        ("team-reviewing-flowchart", chunks("reviewing-flowchart")[0]),
        ("team-scope-sequence", chunks("scope-sequence")[0]),
    ):
        units.append(
            page_unit(
                unit_id=f"{source_id}#p001",
                source_id=source_id,
                locator={
                    "page": int(row.get("page") or 1),
                    "chunk_id": row["chunk_id"],
                },
                primary="logistics_safety_cleanup",
                outcome_ids=(),
                section="Coach planning reference",
                text=str(row.get("text", "")),
                no_direct_rationale=(
                    "Coach planning material, not a learner Session 4/6/7 outcome."
                ),
            )
        )

    coverage = [
        {
            "source_kind": "guide",
            "status": "covered",
            "reason": (
                "Guide pages 16, 20, and 22 supply Session 4/6/7 outcomes; "
                "team planning pages are coach-only."
            ),
            "unit_ids": [
                "team-reviewing-flowchart#p001",
                "team-scope-sequence#p001",
            ],
        },
        {
            "source_kind": "slides",
            "status": "covered",
            "reason": (
                "Sessions 4, 6, and 7 only; Session 5 and Sessions 8-10 are "
                "outside this batch."
            ),
            "unit_ids": [
                unit["unit_id"]
                for unit in units
                if unit["source_id"].startswith("slides-")
            ],
        },
        {
            "source_kind": "notebook",
            "status": "covered",
            "reason": "Relevant Session 4/6/7 notebook pages are included.",
            "unit_ids": [
                unit["unit_id"]
                for unit in units
                if unit["source_id"] == "student-engineering-book"
            ],
        },
        {
            "source_kind": "transcript",
            "status": "unavailable",
            "reason": (
                "No transcript extraction is available for the Session 4/6/7 "
                "facilitator videos."
            ),
            "unit_ids": [],
        },
        {
            "source_kind": "build",
            "status": "needs_review",
            "reason": (
                "Book 2 research-device build steps for Session 6 are not "
                "typed in this batch."
            ),
            "unit_ids": [],
        },
        {
            "source_kind": "link",
            "status": "needs_review",
            "reason": "No approved canonical link sections are available.",
            "unit_ids": [],
        },
        {
            "source_kind": "vision",
            "status": "needs_review",
            "reason": "Visual regions for these decks are not typed yet.",
            "unit_ids": [],
        },
    ]

    return {
        "schema_version": "1.1",
        "program_purpose": (
            "To transform our culture by creating a world where science and "
            "technology are celebrated and young people dream of becoming "
            "science and technology leaders."
        ),
        "sources": [
            source(
                "session-guide",
                kind="guide",
                authority_role="curriculum_authority",
                label="bioglow-Team-Session-Guide.pdf",
                audience="coach",
            ),
            source(
                "slides-4",
                kind="slides",
                authority_role="instructional_delivery",
                label="fll-explore-bioglow-session-slides-4.pptx",
                audience="learner",
            ),
            source(
                "slides-6",
                kind="slides",
                authority_role="instructional_delivery",
                label="fll-explore-bioglow-session-slides-6.pptx",
                audience="learner",
            ),
            source(
                "slides-7",
                kind="slides",
                authority_role="instructional_delivery",
                label="fll-explore-bioglow-session-slides-7.pptx",
                audience="learner",
            ),
            source(
                "student-engineering-book",
                kind="notebook",
                authority_role="student_task_source",
                label="bioglow-student-engineering-book.pdf",
                audience="learner",
            ),
            source(
                "team-reviewing-flowchart",
                kind="guide",
                authority_role="supplemental",
                label="fll-explore-bioglow-reviewing-flowchart.pdf",
                audience="coach",
            ),
            source(
                "team-scope-sequence",
                kind="guide",
                authority_role="supplemental",
                label="scope-sequence-fle-30-hour-option.pdf",
                audience="coach",
            ),
            source(
                "video-4",
                kind="transcript",
                authority_role="instructional_delivery",
                label="Facilatator Videos-silde-4.mp4",
                audience="learner",
            ),
            source(
                "video-6",
                kind="transcript",
                authority_role="instructional_delivery",
                label="Facilatator Videos-silde-6.mp4",
                audience="learner",
            ),
            source(
                "video-7",
                kind="transcript",
                authority_role="instructional_delivery",
                label="Facilatator Videos-silde-7.mp4",
                audience="learner",
            ),
        ],
        "sessions": [
            {
                "session_id": "session-4",
                "number": 4,
                "title": "Treehouse Camp",
                "outcome_ids": ["outcome-4-1", "outcome-4-2"],
            },
            {
                "session_id": "session-6",
                "number": 6,
                "title": "Research Tools",
                "outcome_ids": ["outcome-6-1", "outcome-6-2"],
            },
            {
                "session_id": "session-7",
                "number": 7,
                "title": "Dream Treehouse",
                "outcome_ids": ["outcome-7-1", "outcome-7-2"],
            },
        ],
        "outcomes": outcomes,
        "units": units,
        "governance": [],
        "coverage": coverage,
    }


def _outcome(outcome_id: str, text: str, page: int) -> dict[str, Any]:
    return {
        "outcome_id": outcome_id,
        "text": text,
        "source_id": "session-guide",
        "review_state": "reviewed",
        "locator": {
            "page": page,
            "chunk_id": f"session-guide#p{page:03d}#c02",
        },
    }


def main() -> None:
    OUTPUT.write_text(
        json.dumps(build(), indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
