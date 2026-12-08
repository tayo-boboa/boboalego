"""Build the intro and Sessions 1-3 content-ontology batch (T-055).

This is a deterministic annotation batch over existing first-party chunks. It
does not rewrite source media and does not invent visual, transcript, build, or
link claims that the current ingestion has not produced.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "data" / "chunks"
OUTPUT = ROOT / "data" / "ontology" / "intro-sessions-1-3.json"
RAW_BOOK = ROOT / "data" / "raw" / "student-engineering-book" / "pages.json"

SOURCE_HASHES = {
    "session-guide": "1d75a04a887f4abb1e682619d2b92038b3fa6ef162972c3083204ec9948722db",
    "student-engineering-book": "5435cc0e815c947fbb4ed9d25dfc5d14fcfb30d7beb4e4e090994f46d9a1083b",
    "slides-intro": "ecdff655537ea1f7a8a9e3da7af3fbc0f85581ececb6d843bf36ee9d116cbfa9",
    "slides-1": "a86a0a8c9a878a844f3ec7812c78caefb75e0abb3c7f599836e8e5638b765a60",
    "slides-2": "19d991b0f7a5115d456e5698c7ec0f792334f16a99286bbae3bb00f127f549cf",
    "slides-3": "cc7c8b03c3cab17a13ce20c154d075d21ab444d3532507900ad5a50e2a7637dd",
    "team-reviewing-flowchart": "1d44224ceededcc01d5f2135d35b8a28643f0a97433ba7ab9578e978253ef98b",
    "team-scope-sequence": "158d6ac96ad7d833ff883f6bb24ce5052b1ca8c2358d01b75edd6f7612975e54",
    "video-intro": "2b530c988fb803a630ee16958456230c07f0f4d9518633dca346da19fd484bf4",
    "video-1": "63d41fe51e76577e71662ba5c489013e7720a32c88f0d7947ee26c0db65a689b",
    "video-2": "4f604830b81d84f8f98b2a990d5c1ad07ac64f59c4426770afcdf638e0ee0f7e",
    "video-3": "636f1a9ebf1b156ad10cc4646a04852a18c192ec3cc827d28fa479e5ad30ef85",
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

# (primary intent, outcome ids, sequence role). Empty outcomes means explicit
# no-direct-outcome. This table is the reviewed annotation for the batch.
SLIDE_MAP: dict[str, dict[int, tuple[str, tuple[str, ...], str]]] = {
    "slides-intro": {
        1: ("orient_recall", (), "opening"),
        2: ("demonstrate", (), "orientation"),
        3: ("demonstrate", (), "orientation"),
        4: ("demonstrate", (), "orientation"),
        5: ("prompt_discussion", (), "program overview"),
        6: ("demonstrate", (), "program overview"),
        7: ("demonstrate", (), "program overview"),
        8: ("define_explain", (), "team roles"),
        9: ("practice_apply", (), "setup"),
        10: ("reflect_share", (), "goal setting"),
        11: ("define_explain", (), "Core Values"),
        12: ("logistics_safety_cleanup", (), "materials"),
        13: ("demonstrate", (), "media"),
        14: ("logistics_safety_cleanup", (), "cleanup"),
    },
    "slides-1": {
        1: ("orient_recall", ("outcome-1-1",), "session opener"),
        2: ("prompt_discussion", ("outcome-1-1",), "Core Values discussion"),
        3: ("define_explain", ("outcome-1-1",), "vocabulary"),
        4: ("prompt_discussion", ("outcome-1-1",), "guiding questions"),
        5: ("practice_apply", ("outcome-1-1",), "Explore Story"),
        6: ("reflect_share", ("outcome-1-1",), "notebook response"),
        7: ("prompt_discussion", ("outcome-1-1",), "guiding questions"),
        8: ("build_code", ("outcome-1-2",), "tree build"),
        9: ("practice_apply", ("outcome-1-2",), "habitat discussion"),
        10: ("design_create", ("outcome-1-2",), "challenge"),
        11: ("reflect_share", ("outcome-1-3",), "share"),
        12: ("define_explain", ("outcome-1-1",), "career connection"),
        13: ("logistics_safety_cleanup", (), "cleanup"),
    },
    "slides-2": {
        1: ("orient_recall", ("outcome-2-1",), "session opener"),
        2: ("orient_recall", ("outcome-2-1",), "review"),
        3: ("define_explain", ("outcome-2-1",), "vocabulary"),
        4: ("prompt_discussion", ("outcome-2-1",), "guiding questions"),
        5: ("orient_recall", ("outcome-2-1",), "Core Values discussion"),
        6: ("build_code", ("outcome-2-1",), "animal build"),
        7: ("prompt_discussion", ("outcome-2-1",), "animal discussion"),
        8: ("practice_apply", ("outcome-2-1",), "animal parts"),
        9: ("prompt_discussion", ("outcome-2-1",), "guiding questions"),
        10: ("practice_apply", ("outcome-2-1",), "habitat mat"),
        11: ("design_create", ("outcome-2-2",), "challenge"),
        12: ("reflect_share", ("outcome-2-2",), "share"),
        13: ("logistics_safety_cleanup", (), "cleanup"),
    },
    "slides-3": {
        1: ("orient_recall", ("outcome-3-1", "outcome-3-2"), "session opener"),
        2: ("orient_recall", ("outcome-3-1", "outcome-3-2"), "review"),
        3: ("define_explain", ("outcome-3-1", "outcome-3-2"), "vocabulary"),
        4: ("orient_recall", ("outcome-3-2",), "Core Values discussion"),
        5: ("prompt_discussion", ("outcome-3-1",), "guiding questions"),
        6: ("build_code", ("outcome-3-1",), "Animal Alarm lesson"),
        7: ("practice_apply", ("outcome-3-1",), "sensor program"),
        8: ("prompt_discussion", ("outcome-3-2",), "guiding questions"),
        9: ("practice_apply", ("outcome-3-2",), "sound program"),
        10: ("design_create", ("outcome-3-2",), "challenge"),
        11: ("reflect_share", ("outcome-3-2",), "share"),
        12: ("logistics_safety_cleanup", (), "cleanup"),
    },
}


def chunks(source_id: str) -> list[dict[str, Any]]:
    path = CHUNKS / f"{source_id}.jsonl"
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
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
    value = " ".join(text.split())
    return value[:limit].rstrip()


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




def notebook_page_text(page_number: int) -> str:
    document = json.loads(RAW_BOOK.read_text(encoding="utf-8"))
    page = next(item for item in document["pages"] if int(item["page"]) == page_number)
    blocks = [str(block.get("text", "")).strip() for block in page.get("blocks", [])]
    return chr(10).join(text for text in blocks if text)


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
        {
            "outcome_id": "outcome-1-1",
            "text": (
                "The team will use discovery to explore the BIOGLOW theme "
                "and share what they know about biodiversity."
            ),
            "source_id": "session-guide",
            "review_state": "reviewed",
            "locator": {"page": 10, "chunk_id": "session-guide#p010#c02"},
        },
        {
            "outcome_id": "outcome-1-2",
            "text": "The team will build the tree model from the Explore Set.",
            "source_id": "session-guide",
            "review_state": "reviewed",
            "locator": {"page": 10, "chunk_id": "session-guide#p010#c02"},
        },
        {
            "outcome_id": "outcome-1-3",
            "text": "The team will share what they built to tell their story.",
            "source_id": "session-guide",
            "review_state": "reviewed",
            "locator": {"page": 10, "chunk_id": "session-guide#p010#c02"},
        },
        {
            "outcome_id": "outcome-2-1",
            "text": "The team will build the animals from the Explore set.",
            "source_id": "session-guide",
            "review_state": "reviewed",
            "locator": {"page": 12, "chunk_id": "session-guide#p012#c02"},
        },
        {
            "outcome_id": "outcome-2-2",
            "text": "The team will create new animals.",
            "source_id": "session-guide",
            "review_state": "reviewed",
            "locator": {"page": 12, "chunk_id": "session-guide#p012#c02"},
        },
        {
            "outcome_id": "outcome-3-1",
            "text": "The team will build the LEGO model from the lesson and explore sensor blocks.",
            "source_id": "session-guide",
            "review_state": "reviewed",
            "locator": {"page": 14, "chunk_id": "session-guide#p014#c02"},
        },
        {
            "outcome_id": "outcome-3-2",
            "text": "The team will learn about how biologists detect animals in the rainforest.",
            "source_id": "session-guide",
            "review_state": "reviewed",
            "locator": {"page": 14, "chunk_id": "session-guide#p014#c02"},
        },
    ]

    no_direct_intro = (
        "Intro deck orientation; no numbered Session 1–3 Guide outcome applies."
    )
    no_direct_cleanup = "Cleanup and logistics are not a Guide learning outcome."

    units: list[dict[str, Any]] = []
    for source_id in ("slides-intro", "slides-1", "slides-2", "slides-3"):
        rationale = no_direct_intro if source_id == "slides-intro" else no_direct_cleanup
        for row in chunks(source_id):
            units.append(
                slide_unit(source_id, row, no_direct_rationale=rationale)
            )

    notebook_rows = {row["chunk_id"]: row for row in chunks("student-engineering-book")}
    for chunk_id, locator, primary, outcome_ids, section in (
        (
            "student-engineering-book#p008#c01",
            {
                "page": 8,
                "page_span": [8, 9],
                "section": "Session 1 Activity 1",
                "chunk_id": "student-engineering-book#p008#c01",
            },
            "practice_apply",
            ("outcome-1-1",),
            "Session 1 Activity 1 notebook task",
        ),
        (
            "student-engineering-book#p008#c01",
            {
                "page": 9,
                "page_span": [8, 9],
                "section": "Session 1 Activity 2",
                "chunk_id": "student-engineering-book#p008#c01",
            },
            "practice_apply",
            ("outcome-1-2",),
            "Session 1 Activity 2 notebook task",
        ),
        (
            "student-engineering-book#p011#c01",
            {
                "page": 11,
                "section": "Session 2 Challenge",
                "chunk_id": "student-engineering-book#p011#c01",
            },
            "design_create",
            ("outcome-2-2",),
            "Session 2 challenge",
        ),
        (
            "student-engineering-book#p012#c01",
            {
                "page": 12,
                "section": "Session 3 Activity 1",
                "chunk_id": "student-engineering-book#p012#c01",
            },
            "build_code",
            ("outcome-3-1",),
            "Session 3 coding task",
        ),
        (
            "student-engineering-book#p013#c01",
            {
                "page": 13,
                "section": "Session 3 Challenge",
                "chunk_id": "student-engineering-book#p013#c01",
            },
            "design_create",
            ("outcome-3-2",),
            "Session 3 challenge",
        ),
        (
            "student-engineering-book#p030#c01",
            {
                "page": 30,
                "section": "The Layers of the Rainforest",
                "chunk_id": "student-engineering-book#p030#c01",
            },
            "define_explain",
            ("outcome-1-1",),
            "Rainforest layers reference",
        ),
    ):
        row = notebook_rows[chunk_id]
        page_number = int(locator["page"])
        text = (
            notebook_page_text(page_number)
            if page_number in {8, 9}
            else str(row.get("text", ""))
        )
        units.append(
            page_unit(
                unit_id=f"student-engineering-book#p{page_number:03d}",
                source_id="student-engineering-book",
                locator=locator,
                primary=primary,
                outcome_ids=outcome_ids,
                section=section,
                text=text,
                no_direct_rationale="No builder outcome applies to this page.",
            )
        )

    team_rows = {
        "team-reviewing-flowchart": chunks("reviewing-flowchart")[0],
        "team-scope-sequence": chunks("scope-sequence")[0],
    }
    for source_id, row in team_rows.items():
        units.append(
            page_unit(
                unit_id=f"{source_id}#p001",
                source_id=source_id,
                locator={"page": int(row.get("page") or 1), "chunk_id": row["chunk_id"]},
                primary="logistics_safety_cleanup",
                outcome_ids=(),
                section="Coach planning reference",
                text=str(row.get("text", "")),
                no_direct_rationale=(
                    "Coach planning material, not a learner Session 1–3 outcome."
                ),
            )
        )

    coverage = [
        {
            "source_kind": "guide",
            "status": "covered",
            "reason": (
                "Guide pages 10-15 supply Session 1-3 outcomes; team "
                "planning pages are coach-only."
            ),
            "unit_ids": [
                "team-reviewing-flowchart#p001",
                "team-scope-sequence#p001",
            ],
        },
        {
            "source_kind": "slides",
            "status": "covered",
            "reason": "Intro and Sessions 1-3 decks only; Sessions 4-10 are outside this batch.",
            "unit_ids": [
                unit["unit_id"]
                for unit in units
                if unit["source_id"].startswith("slides-")
            ],
        },
        {
            "source_kind": "notebook",
            "status": "covered",
            "reason": "Relevant Session 1-3 notebook pages are included.",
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
                "No transcript extraction is available for the "
                "intro/Session 1-3 facilitator videos."
            ),
            "unit_ids": [],
        },
        {
            "source_kind": "build",
            "status": "not_applicable",
            "reason": "Session 1 tree-build records are outside this text batch.",
            "unit_ids": [],
        },
        {
            "source_kind": "link",
            "status": "needs_review",
            "reason": "T-057 link candidates remain unapproved; no link sections are released.",
            "unit_ids": [],
        },
        {
            "source_kind": "vision",
            "status": "needs_review",
            "reason": (
                "Visual regions for these decks are not typed yet; "
                "no visual claims are released."
            ),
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
                "slides-intro",
                kind="slides",
                authority_role="instructional_delivery",
                label="fll-explore-bioglow-session-slides-intro.pptx",
                audience="coach",
            ),
            source(
                "slides-1",
                kind="slides",
                authority_role="instructional_delivery",
                label="fll-explore-bioglow-session-slides-1.pptx",
                audience="learner",
            ),
            source(
                "slides-2",
                kind="slides",
                authority_role="instructional_delivery",
                label="fll-explore-bioglow-session-slides-2.pptx",
                audience="learner",
            ),
            source(
                "slides-3",
                kind="slides",
                authority_role="instructional_delivery",
                label="fll-explore-bioglow-session-slides-3.pptx",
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
                "video-intro",
                kind="transcript",
                authority_role="instructional_delivery",
                label="Facilatator Videos-silde-Intro.mp4",
                audience="learner",
            ),
            source(
                "video-1",
                kind="transcript",
                authority_role="instructional_delivery",
                label="Facilatator Videos-silde-1.mp4",
                audience="learner",
            ),
            source(
                "video-2",
                kind="transcript",
                authority_role="instructional_delivery",
                label="Facilatator Videos-silde-2.mp4",
                audience="learner",
            ),
            source(
                "video-3",
                kind="transcript",
                authority_role="instructional_delivery",
                label="Facilatator Videos-silde-3.mp4",
                audience="learner",
            ),
        ],
        "sessions": [
            {
                "session_id": "session-1",
                "number": 1,
                "title": "Canopy Connections",
                "outcome_ids": ["outcome-1-1", "outcome-1-2", "outcome-1-3"],
            },
            {
                "session_id": "session-2",
                "number": 2,
                "title": "Creature Creators",
                "outcome_ids": ["outcome-2-1", "outcome-2-2"],
            },
            {
                "session_id": "session-3",
                "number": 3,
                "title": "Animal Alarm",
                "outcome_ids": ["outcome-3-1", "outcome-3-2"],
            },
        ],
        "outcomes": outcomes,
        "units": units,
        "governance": [],
        "coverage": coverage,
    }


def main() -> None:
    OUTPUT.write_text(
        json.dumps(build(), indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
