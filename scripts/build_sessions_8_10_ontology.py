"""Build the Sessions 8-10 content-ontology batch (T-059)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "data" / "chunks"
OUTPUT = ROOT / "data" / "ontology" / "sessions-8-10.json"
RAW_BOOK = ROOT / "data" / "raw" / "student-engineering-book" / "pages.json"

SOURCE_HASHES = {
    "session-guide": "1d75a04a887f4abb1e682619d2b92038b3fa6ef162972c3083204ec9948722db",
    "student-engineering-book": "5435cc0e815c947fbb4ed9d25dfc5d14fcfb30d7beb4e4e090994f46d9a1083b",
    "slides-8": "a262002c556ba53c021da95b48723b4ae6da86d4b917327f882c5b2f2fa6112c",
    "slides-9": "ebd0373d1e3a5aff60dc7dff03f45ad09b23f7ef535f11599c57fe979f1ebd98",
    "slides-10": "8893add4366e187ae6800600a59e9827e258980be603be4d724a219757880d18",
    "team-reviewing-flowchart": "1d44224ceededcc01d5f2135d35b8a28643f0a97433ba7ab9578e978253ef98b",
    "team-scope-sequence": "158d6ac96ad7d833ff883f6bb24ce5052b1ca8c2358d01b75edd6f7612975e54",
    "video-8": "316ad0349758564f91d4dc92d5248b1a85baea607ee89f7d0dfaed15a83946ef",
    "video-9": "e6912addd97741e12b9f3512592eed5515fbb7e8bb2e8bd63be1002187ab7305",
    "video-10": "5a447193db7da1d83712361b4c83c120297754b51a9d1df4c4748a13f795e4cc",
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
    "slides-8": {
        1: ("orient_recall", ("outcome-8-1", "outcome-8-2"), "session opener"),
        2: ("orient_recall", ("outcome-8-1", "outcome-8-2"), "review"),
        3: ("define_explain", ("outcome-8-1", "outcome-8-2"), "vocabulary"),
        4: ("orient_recall", ("outcome-8-1", "outcome-8-2"), "Core Values discussion"),
        5: ("prompt_discussion", ("outcome-8-1", "outcome-8-2"), "guiding questions"),
        6: ("prompt_discussion", ("outcome-8-1", "outcome-8-2"), "model requirements"),
        7: ("design_create", ("outcome-8-1",), "model design"),
        8: ("prompt_discussion", ("outcome-8-1", "outcome-8-2"), "design review"),
        9: ("build_code", ("outcome-8-2",), "team model build"),
        10: ("reflect_share", ("outcome-8-2",), "share"),
        11: ("reflect_share", ("outcome-8-2",), "festival share"),
        12: ("logistics_safety_cleanup", (), "cleanup"),
    },
    "slides-9": {
        1: ("orient_recall", ("outcome-9-1", "outcome-9-2", "outcome-9-3"), "session opener"),
        2: ("orient_recall", ("outcome-9-1", "outcome-9-2", "outcome-9-3"), "review"),
        3: ("define_explain", ("outcome-9-1", "outcome-9-2", "outcome-9-3"), "vocabulary"),
        4: ("orient_recall", ("outcome-9-2",), "Core Values discussion"),
        5: ("prompt_discussion", ("outcome-9-1", "outcome-9-2"), "guiding questions"),
        6: ("practice_apply", ("outcome-9-1",), "poster plan"),
        7: ("design_create", ("outcome-9-2",), "poster creation"),
        8: ("prompt_discussion", ("outcome-9-3",), "presentation plan"),
        9: ("reflect_share", ("outcome-9-3",), "share"),
        10: ("reflect_share", ("outcome-9-3",), "festival share"),
        11: ("logistics_safety_cleanup", (), "cleanup"),
    },
    "slides-10": {
        1: ("orient_recall", ("outcome-10-1", "outcome-10-2"), "session opener"),
        2: ("orient_recall", ("outcome-10-1", "outcome-10-2"), "review"),
        3: ("orient_recall", ("outcome-10-1", "outcome-10-2"), "Core Values discussion"),
        4: ("prompt_discussion", ("outcome-10-2",), "guiding questions"),
        5: ("practice_apply", ("outcome-10-2",), "presentation roles"),
        6: ("reflect_share", ("outcome-10-1", "outcome-10-2"), "notebook reflection"),
        7: ("reflect_share", ("outcome-10-1", "outcome-10-2"), "notebook reflection"),
        8: ("prompt_discussion", ("outcome-10-2",), "event preparation"),
        9: ("prompt_discussion", ("outcome-10-2",), "program explanation"),
        10: ("practice_apply", ("outcome-10-2",), "presentation practice"),
        11: ("logistics_safety_cleanup", (), "cleanup"),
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


def build() -> dict[str, Any]:
    outcomes = [
        _outcome(
            "outcome-8-1",
            "The team will draw their team model and label the different parts.",
            24,
        ),
        _outcome(
            "outcome-8-2",
            (
                "The team will create a team model to share what they learned "
                "about biodiversity throughout the sessions."
            ),
            24,
        ),
        _outcome(
            "outcome-9-1",
            "The team will create a plan for what they will include on their team poster.",
            26,
        ),
        _outcome(
            "outcome-9-2",
            "The team will design and create their team poster.",
            26,
        ),
        _outcome(
            "outcome-9-3",
            "The team will practice presenting their poster.",
            26,
        ),
        _outcome(
            "outcome-10-1",
            "The team will reflect on their BIOGLOW experience.",
            28,
        ),
        _outcome(
            "outcome-10-2",
            "The team will create a plan and practice what they will share at the festival.",
            28,
        ),
    ]

    units: list[dict[str, Any]] = []
    for source_id in ("slides-8", "slides-9", "slides-10"):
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
            "student-engineering-book#p022#c01",
            22,
            "Session 8 Team Model drawing",
            "design_create",
            ("outcome-8-1",),
            [22, 24],
        ),
        (
            "student-engineering-book#p022#c01",
            23,
            "Session 8 Team Model requirements",
            "design_create",
            ("outcome-8-2",),
            [22, 24],
        ),
        (
            "student-engineering-book#p025#c01",
            25,
            "Session 9 Team Poster plan",
            "practice_apply",
            ("outcome-9-1",),
            None,
        ),
        (
            "student-engineering-book#p026#c01",
            26,
            "Session 9 festival roles",
            "reflect_share",
            ("outcome-9-2", "outcome-9-3"),
            None,
        ),
        (
            "student-engineering-book#p027#c01",
            27,
            "Session 10 festival reflection",
            "reflect_share",
            ("outcome-10-1", "outcome-10-2"),
            None,
        ),
    )
    for chunk_id, page, section, primary, outcome_ids, page_span in notebook_specs:
        row = notebook_rows[chunk_id]
        text = (
            notebook_page_text(page)
            if page in {22, 23}
            else str(row.get("text", ""))
        )
        units.append(
            page_unit(
                unit_id=f"student-engineering-book#p{page:03d}",
                source_id="student-engineering-book",
                locator={
                    "page": page,
                    **({"page_span": page_span} if page_span is not None else {}),
                    "section": section,
                    "chunk_id": chunk_id,
                },
                primary=primary,
                outcome_ids=outcome_ids,
                section=section,
                text=text,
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
                    "Coach planning material, not a learner Session 8-10 outcome."
                ),
            )
        )

    coverage = [
        {
            "source_kind": "guide",
            "status": "covered",
            "reason": (
                "Guide pages 24, 26, and 28 supply Session 8-10 outcomes; "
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
                "Sessions 8-10 only; the intro and Sessions 1-7 are outside "
                "this batch."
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
            "reason": (
                "Relevant Session 8-10 notebook pages are included; page 23 "
                "is absent from the current extraction."
            ),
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
                "No transcript extraction is available for the Session 8-10 "
                "facilitator videos."
            ),
            "unit_ids": [],
        },
        {
            "source_kind": "build",
            "status": "not_applicable",
            "reason": (
                "Sessions 8-10 reuse the team model and prior builds; no new "
                "build instructions are typed in this batch."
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
                "slides-8",
                kind="slides",
                authority_role="instructional_delivery",
                label="fll-explore-bioglow-session-slides-8.pptx",
                audience="learner",
            ),
            source(
                "slides-9",
                kind="slides",
                authority_role="instructional_delivery",
                label="fll-explore-bioglow-session-slides-9.pptx",
                audience="learner",
            ),
            source(
                "slides-10",
                kind="slides",
                authority_role="instructional_delivery",
                label="fll-explore-bioglow-session-slides-10.pptx",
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
                "video-8",
                kind="transcript",
                authority_role="instructional_delivery",
                label="Facilatator Videos-silde-8.mp4",
                audience="learner",
            ),
            source(
                "video-9",
                kind="transcript",
                authority_role="instructional_delivery",
                label="Facilatator Videos-silde-9.mp4",
                audience="learner",
            ),
            source(
                "video-10",
                kind="transcript",
                authority_role="instructional_delivery",
                label="Facilatator Videos-silde-10.mp4",
                audience="learner",
            ),
        ],
        "sessions": [
            {
                "session_id": "session-8",
                "number": 8,
                "title": "Team Model",
                "outcome_ids": ["outcome-8-1", "outcome-8-2"],
            },
            {
                "session_id": "session-9",
                "number": 9,
                "title": "Team Poster",
                "outcome_ids": [
                    "outcome-9-1",
                    "outcome-9-2",
                    "outcome-9-3",
                ],
            },
            {
                "session_id": "session-10",
                "number": 10,
                "title": "Prepare for Your Event",
                "outcome_ids": ["outcome-10-1", "outcome-10-2"],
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
