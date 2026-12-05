"""Deterministic first-pass complementary-source corpus (T-076)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bioglow.coach_archive_annotations import (
    AnnotatedSourceUnit,
    AnnotationAudience,
    AnnotationEvidence,
    CoachArchiveAnnotationBatch,
    SourceAnnotationCoverage,
    write_semantic_units,
)
from bioglow.source_register import (
    PROCESSING_OUTCOMES,
    RegisterAudience,
    Snapshot,
    SourceFamily,
    SourceRegister,
    write_source_register,
)
from bioglow.source_register import (
    _summary as _register_summary,
)

REGISTER_ID = "complementary-learning-resources"
ANNOTATION_ID = "complementary-source-semantic-units"
RETRIEVED_AT = "2026-12-05T00:00:00Z"

# Landing-page/PDF snapshots fetched during the first-pass review. Only metadata
# and hashes are stored; no copyrighted source file is committed.
SNAPSHOTS: tuple[dict[str, Any], ...] = (
    {
        "snapshot_id": "XLR-001-S001",
        "source_id": "XLR-001",
        "url": "https://www.rainforest-alliance.org/environmental-curriculum",
        "http_status": 200,
        "media_type": "text/html",
        "content_hash": "63edfed79ad507a8d22fb0cd4b78336e0d4c0a9d8cd9623444269d8c6ca4d0eb",
        "locator": {"scope": "curriculum landing page"},
    },
    {
        "snapshot_id": "XLR-002-S001",
        "source_id": "XLR-002",
        "url": "https://c402277.ssl.cf1.rackcdn.com/educators_toolkit_files/96/toolkit_files/original/Educators_ToolKit_BIODIVERSITY_LPR2020.pdf",
        "http_status": 200,
        "media_type": "application/pdf",
        "content_hash": "98374e2107825a36ba43729782d342279d83a32ff3dc36b124aeb2c42387a855",
        "locator": {"scope": "biodiversity educator guide"},
    },
    {
        "snapshot_id": "XLR-003-S001",
        "source_id": "XLR-003",
        "url": "https://pbskids.org/designsquad/",
        "http_status": 200,
        "media_type": "text/html",
        "content_hash": "1555f5a371ccc83028b3111fdb4a8337b82a6d262182cbcea3f1e95e4a87ec13",
        "locator": {"scope": "Design Squad landing page"},
    },
    {
        "snapshot_id": "XLR-004-S001",
        "source_id": "XLR-004",
        "url": "https://www.exploratorium.edu/tinkering/projects",
        "http_status": 200,
        "media_type": "text/html",
        "content_hash": "e45ec0bcb5570e908e45c1c28780e99ce47d49e751271c0ee20a1e51b123930e",
        "locator": {"scope": "Tinkering projects index"},
    },
    {
        "snapshot_id": "XLR-004-S002",
        "source_id": "XLR-004",
        "url": "https://www.exploratorium.edu/snacks",
        "http_status": 200,
        "media_type": "text/html",
        "content_hash": "c1a47ecafbf13d09c9babe851e3d6f1f78226365c013e9f92a5c9c9f7ef22495",
        "locator": {"scope": "Science Snacks index"},
    },
    {
        "snapshot_id": "XLR-005-S001",
        "source_id": "XLR-005",
        "url": "https://www.lego.com/en-us/sustainability/children/build-the-change",
        "http_status": 200,
        "media_type": "text/html",
        "content_hash": "5eba07fccdd30bdbd37661f30ffd420a034bc820c71b0fdad6b627657655096c",
        "locator": {"scope": "Build the Change landing page"},
    },
    {
        "snapshot_id": "XLR-005-S002",
        "source_id": "XLR-005",
        "url": "https://www.lego.com/sustainability/buildthechange/courses",
        "http_status": 200,
        "media_type": "text/html",
        "content_hash": "b05b01da1714a8c115e745eaf44156ba09cac6465751a3169dc8312bd092e75a",
        "locator": {"scope": "Build the Change courses page"},
    },
    {
        "snapshot_id": "XLR-006-S001",
        "source_id": "XLR-006",
        "url": "https://clalliance.org/institute-of-play/",
        "http_status": 200,
        "media_type": "text/html",
        "content_hash": "701f972b56e589eb5bdbec0f0eb222880372d16067b8a6ec8fabbda987e42e58",
        "locator": {"scope": "Institute of Play resource page"},
    },
    {
        "snapshot_id": "XLR-006-S002",
        "source_id": "XLR-006",
        "url": "https://clalliance.org/wp-content/uploads/2020/02/Design-Pack-Games-And-Learning.pdf",
        "http_status": 200,
        "media_type": "application/pdf",
        "content_hash": "0bba8b5760bed92e930c55d1af4d6e9797336982dd271b0cec6c625185f2fc33",
        "locator": {"scope": "Games and Learning design pack"},
    },
)

FAMILIES: tuple[dict[str, Any], ...] = (
    {
        "source_id": "XLR-001",
        "title": "Rainforest Alliance Environmental Curriculum",
        "publisher": "Rainforest Alliance",
        "canonical_url": "https://www.rainforest-alliance.org/environmental-curriculum",
        "rights_basis": "free_access",
        "licence": "Rainforest Alliance curriculum terms",
        "attribution": "Rainforest Alliance Environmental Curriculum",
        "audience": "mixed",
        "scope": ["ages 5-8", "ages 8-11"],
        "snapshots": ["XLR-001-S001"],
    },
    {
        "source_id": "XLR-002",
        "title": "WWF Wild Classroom Biodiversity Toolkit",
        "publisher": "WWF",
        "canonical_url": "https://www.worldwildlife.org/teaching-resources/toolkits/biodiversity",
        "rights_basis": "free_access",
        "licence": "WWF Wild Classroom terms",
        "attribution": "WWF Wild Classroom",
        "audience": "learner",
        "scope": ["grades 3-8", "PreK-2", "3-5", "6-8"],
        "snapshots": ["XLR-002-S001"],
    },
    {
        "source_id": "XLR-003",
        "title": "PBS Kids Design Squad",
        "publisher": "PBS/WGBH",
        "canonical_url": "https://pbskids.org/designsquad/",
        "rights_basis": "free_access",
        "licence": "PBS/WGBH educational terms",
        "attribution": "PBS Kids Design Squad",
        "audience": "learner",
        "scope": ["ages 9-12"],
        "snapshots": ["XLR-003-S001"],
    },
    {
        "source_id": "XLR-004",
        "title": "Exploratorium Tinkering Studio and Science Snacks",
        "publisher": "Exploratorium",
        "canonical_url": "https://www.exploratorium.edu/tinkering/projects",
        "rights_basis": "free_access",
        "licence": "Science Snacks CC BY-NC-SA 4.0; Tinkering free educational use",
        "attribution": "Exploratorium",
        "audience": "mixed",
        "scope": ["PreK-12"],
        "snapshots": ["XLR-004-S001", "XLR-004-S002"],
    },
    {
        "source_id": "XLR-005",
        "title": "LEGO Build the Change",
        "publisher": "LEGO Group",
        "canonical_url": "https://www.lego.com/en-us/sustainability/children/build-the-change",
        "rights_basis": "free_access",
        "licence": "LEGO Build the Change terms",
        "attribution": "LEGO Build the Change",
        "audience": "mixed",
        "scope": ["ages 7-12"],
        "snapshots": ["XLR-005-S001", "XLR-005-S002"],
    },
    {
        "source_id": "XLR-006",
        "title": "Institute of Play — Games and Learning",
        "publisher": "Institute of Play / Connected Learning Alliance",
        "canonical_url": "https://clalliance.org/institute-of-play/",
        "rights_basis": "open_license",
        "licence": "CC BY-NC-SA 4.0",
        "attribution": "Institute of Play",
        "audience": "coach",
        "scope": ["educator/game-design reference"],
        "snapshots": ["XLR-006-S001", "XLR-006-S002"],
    },
)

DEFAULTS: dict[str, dict[str, Any]] = {
    "XLR-001": {
        "audience": "learner",
        "age": "5-11",
        "materials": ["printed_paper", "household_consumable"],
        "material_items": ["worksheets", "paint", "paper"],
        "minutes": 45,
        "source_use": ["curriculum_subject"],
        "lane": ["course"],
        "disposition": "course_candidate",
        "snapshot": "XLR-001-S001",
        "extraction": "manual_web_review",
    },
    "XLR-002": {
        "audience": "learner",
        "age": "5-14",
        "materials": ["printed_paper", "digital"],
        "material_items": ["printables", "slides", "species cards"],
        "minutes": 45,
        "source_use": ["curriculum_subject", "optional_learner_activity"],
        "lane": ["course", "coach_challenge"],
        "disposition": "course_candidate",
        "snapshot": "XLR-002-S001",
        "extraction": "native_pdf_text",
    },
    "XLR-003": {
        "audience": "learner",
        "age": "9-12",
        "materials": ["household_reusable", "household_consumable"],
        "material_items": ["cardboard", "tape", "straws", "recyclables"],
        "minutes": 60,
        "source_use": ["optional_learner_activity", "game_inspiration"],
        "lane": ["coach_challenge"],
        "disposition": "coach_challenge_candidate",
        "snapshot": "XLR-003-S001",
        "extraction": "manual_web_review",
    },
    "XLR-004": {
        "audience": "mixed",
        "age": "5-12",
        "materials": ["household_reusable", "household_consumable"],
        "material_items": ["cardboard", "tape", "found objects"],
        "minutes": 45,
        "source_use": ["optional_learner_activity"],
        "lane": ["coach_challenge", "family"],
        "disposition": "coach_challenge_candidate",
        "snapshot": "XLR-004-S001",
        "extraction": "manual_web_review",
    },
    "XLR-005": {
        "audience": "mixed",
        "age": "7-12",
        "materials": ["household_reusable", "household_consumable"],
        "material_items": ["paper", "cardboard", "glue", "recyclables"],
        "minutes": 45,
        "source_use": ["optional_learner_activity", "game_inspiration"],
        "lane": ["course", "coach_challenge", "family"],
        "disposition": "coach_challenge_candidate",
        "snapshot": "XLR-005-S002",
        "extraction": "manual_web_review",
    },
    "XLR-006": {
        "audience": "coach",
        "age": "adult facilitator",
        "materials": ["printed_paper", "digital"],
        "material_items": ["paper", "pen", "templates"],
        "minutes": 45,
        "source_use": ["game_inspiration", "coach_practice"],
        "lane": ["game_design"],
        "disposition": "game_design_reference",
        "snapshot": "XLR-006-S002",
        "extraction": "native_pdf_text",
    },
}

UNITS: dict[str, list[dict[str, Any]]] = {
    "XLR-001": [
        {
            "title": "Ages 5-8, Lesson 1: What Animals Live in the Rainforest?",
            "type": "lesson",
            "age": "5-8",
            "intents": ["define_explain", "orient_recall", "practice_apply", "design_create"],
        },
        {
            "title": "Ages 5-8, Lesson 2: Fruits from the Rainforest",
            "type": "lesson",
            "age": "5-8",
            "intents": ["define_explain", "practice_apply", "design_create"],
            "safety": ["food_allergen", "paint"],
        },
        {
            "title": "Ages 5-8, Lesson 3: People of the Rainforest",
            "type": "lesson",
            "age": "5-8",
            "intents": ["define_explain", "prompt_discussion", "practice_apply", "design_create"],
        },
        {
            "title": "Ages 8-11, Lesson 1: The Layers of the Rainforest",
            "type": "lesson",
            "age": "8-11",
            "intents": ["define_explain", "orient_recall", "practice_apply", "design_create"],
        },
        {
            "title": "Ages 8-11, Lesson 2: Farming in Harmony with Nature",
            "type": "lesson",
            "age": "8-11",
            "intents": ["define_explain", "prompt_discussion", "practice_apply", "design_create"],
            "game": {
                "structure": "relay",
                "mechanic": "sorting",
                "scoring_policy": "source_scored_reference_only",
                "players": "small_group",
                "end_condition": "time_end",
                "reflection_prompt": "Which farming choice helps the forest?",
            },
        },
        {
            "title": "Ages 8-11, Lesson 3: How Can We Protect the Rainforest?",
            "type": "lesson",
            "age": "8-11",
            "intents": ["define_explain", "prompt_discussion", "reflect_share", "design_create"],
        },
    ],
    "XLR-002": [
        {
            "title": "Educator’s Resource Guide + Classroom Presentation",
            "type": "activity",
            "age": "grades 3-8",
            "intents": ["define_explain", "prompt_discussion"],
        },
        {
            "title": "Room to Grow",
            "type": "activity",
            "age": "PreK-2",
            "intents": ["design_create", "reflect_share"],
        },
        {
            "title": "If You Can’t Say Anything Nice...",
            "type": "activity",
            "age": "PreK-5",
            "intents": ["prompt_discussion", "reflect_share"],
        },
        {
            "title": "Biodiversity Escape Room",
            "type": "game",
            "age": "3-5",
            "intents": ["practice_apply", "prompt_discussion"],
            "game": {
                "structure": "puzzle",
                "mechanic": "mystery_identification",
                "scoring_policy": "no_score",
                "players": "small_group",
                "end_condition": "cooperative",
                "reflection_prompt": "Which clue connected the species?",
            },
        },
        {
            "title": "Conservation Calculations: Species of Asia",
            "type": "activity",
            "age": "3-5",
            "intents": ["practice_apply"],
        },
        {
            "title": "The “Good Guys” of Ecosystems",
            "type": "activity",
            "age": "3-5",
            "intents": ["define_explain", "prompt_discussion"],
        },
        {
            "title": "Don’t Judge a Snake by Its Scales",
            "type": "activity",
            "age": "3-5",
            "intents": ["prompt_discussion", "reflect_share"],
        },
        {
            "title": "Animal Adaptations Presentation + ID Game",
            "type": "activity",
            "age": "3-5",
            "intents": ["define_explain", "practice_apply"],
            "game": {
                "structure": "matching",
                "mechanic": "matching",
                "scoring_policy": "no_score",
                "players": "small_group",
                "end_condition": "cooperative",
                "reflection_prompt": "Which adaptation surprised you?",
            },
        },
        {
            "title": "The Connections Between Us",
            "type": "activity",
            "age": "6-8",
            "intents": ["prompt_discussion", "reflect_share", "practice_apply"],
        },
        {
            "title": "This Just In: News Report",
            "type": "activity",
            "age": "6-8",
            "intents": ["define_explain", "design_create"],
        },
        {
            "title": "The Future of Species",
            "type": "activity",
            "age": "6-8",
            "intents": ["practice_apply"],
        },
        {
            "title": "Biodiversity Audit",
            "type": "practice",
            "age": "6-8",
            "intents": ["practice_apply", "reflect_share"],
        },
        {
            "title": "Biomimicry Design Challenge",
            "type": "challenge",
            "age": "6-8",
            "intents": ["design_create", "reflect_share"],
            "game": {
                "structure": "build_challenge",
                "mechanic": "cause_and_effect",
                "scoring_policy": "no_score",
                "players": "small_group",
                "end_condition": "cooperative",
                "reflection_prompt": "What did nature help you solve?",
            },
        },
        {
            "title": "Biodiversity Mosaic",
            "type": "activity",
            "age": "6-8",
            "intents": ["design_create", "reflect_share"],
        },
        {
            "title": "Measuring Biodiversity: Tech Tactics",
            "type": "activity",
            "age": "6-8",
            "intents": ["define_explain", "practice_apply"],
        },
        {
            "title": "Climate Change and Biodiversity",
            "type": "activity",
            "age": "6-12",
            "intents": ["define_explain", "prompt_discussion"],
        },
        {
            "title": "Species ABCs + Wildlife Species Cards",
            "type": "activity",
            "age": "PreK-5",
            "intents": ["orient_recall", "define_explain"],
        },
    ],
    "XLR-003": [
        {
            "title": "Watercraft",
            "type": "challenge",
            "age": "9-12",
            "intents": ["practice_apply", "design_create", "reflect_share"],
            "safety": ["water"],
            "game": "build",
        },
        {
            "title": "Paper Table",
            "type": "challenge",
            "age": "9-12",
            "intents": ["practice_apply", "design_create", "reflect_share"],
            "game": "build",
        },
        {
            "title": "Zip Line",
            "type": "challenge",
            "age": "9-12",
            "intents": ["practice_apply", "design_create", "reflect_share"],
            "safety": ["scissors", "skewers"],
            "game": "build",
        },
        {
            "title": "Paddle Power",
            "type": "challenge",
            "age": "9-12",
            "intents": ["practice_apply", "design_create", "reflect_share"],
            "safety": ["water"],
            "game": "build",
        },
        {
            "title": "Helping Hand",
            "type": "challenge",
            "age": "9-12",
            "intents": ["practice_apply", "design_create", "reflect_share"],
            "safety": ["scissors", "skewers"],
            "game": "build",
        },
        {
            "title": "Kinetic Sculpture",
            "type": "challenge",
            "age": "9-12",
            "intents": ["design_create", "practice_apply"],
            "game": "build",
        },
        {
            "title": "High Rise",
            "type": "challenge",
            "age": "9-12",
            "intents": ["design_create", "practice_apply"],
            "game": "build",
        },
        {
            "title": "Rubber Band Car",
            "type": "challenge",
            "age": "9-12",
            "intents": ["design_create", "practice_apply"],
            "game": "build",
        },
        {
            "title": "Pop Fly",
            "type": "challenge",
            "age": "9-12",
            "intents": ["design_create", "practice_apply"],
            "game": "build",
        },
        {
            "title": "Hidden Alarm",
            "type": "challenge",
            "age": "9-12",
            "intents": ["design_create", "practice_apply"],
            "safety": ["electrical"],
            "game": "build",
        },
    ],
    "XLR-004": [
        {
            "title": "Cardboard Automata",
            "type": "challenge",
            "age": "8-12",
            "intents": ["practice_apply", "design_create", "reflect_share"],
            "safety": ["hot_glue", "sharp_skewers"],
            "game": "build",
        },
        {
            "title": "Creature Construction",
            "type": "activity",
            "age": "5-12",
            "intents": ["design_create", "practice_apply", "reflect_share"],
            "safety": ["scissors"],
        },
        {
            "title": "Shadow Skyline",
            "type": "activity",
            "age": "5-12",
            "intents": ["design_create", "practice_apply", "prompt_discussion"],
        },
        {
            "title": "Balancing Sculptures",
            "type": "challenge",
            "age": "5-12",
            "intents": ["design_create", "practice_apply"],
            "game": "build",
        },
        {
            "title": "Chain Reaction",
            "type": "challenge",
            "age": "5-12",
            "intents": ["design_create", "practice_apply"],
            "game": "build",
        },
        {
            "title": "Circuit Boards",
            "type": "challenge",
            "age": "8-12",
            "intents": ["practice_apply", "design_create"],
            "safety": ["electrical"],
            "game": "build",
        },
        {
            "title": "Science Snack: Outdoor Shadows",
            "type": "activity",
            "age": "5-12",
            "intents": ["practice_apply", "prompt_discussion"],
            "snapshot": "XLR-004-S002",
        },
        {
            "title": "Science Snack: See Inside a Seed",
            "type": "activity",
            "age": "5-12",
            "intents": ["practice_apply", "define_explain"],
            "snapshot": "XLR-004-S002",
        },
        {
            "title": "Science Snack: Secret Bells",
            "type": "activity",
            "age": "5-12",
            "intents": ["practice_apply", "prompt_discussion"],
            "snapshot": "XLR-004-S002",
        },
        {
            "title": "Science Snack: Make Your Own Rainstick",
            "type": "activity",
            "age": "5-12",
            "intents": ["design_create", "practice_apply"],
            "snapshot": "XLR-004-S002",
        },
        {
            "title": "Science Snack: Parachute Plummet",
            "type": "activity",
            "age": "5-12",
            "intents": ["practice_apply", "design_create"],
            "snapshot": "XLR-004-S002",
        },
        {
            "title": "Science Snack: Balancing Ball",
            "type": "activity",
            "age": "5-12",
            "intents": ["practice_apply", "define_explain"],
            "snapshot": "XLR-004-S002",
        },
    ],
    "XLR-005": [
        {
            "title": "Playful Cities Challenge",
            "type": "challenge",
            "age": "7-12",
            "intents": ["design_create", "prompt_discussion", "reflect_share"],
            "safety": ["scissors"],
            "game": "build",
        },
        {
            "title": "Designing Places for People",
            "type": "activity",
            "age": "7-12",
            "intents": ["design_create", "prompt_discussion", "reflect_share"],
        },
        {
            "title": "Playful Schools Challenge",
            "type": "challenge",
            "age": "7-12",
            "intents": ["design_create", "prompt_discussion", "reflect_share"],
            "safety": ["scissors"],
            "game": "build",
        },
        {
            "title": "Think Outside The Bus",
            "type": "activity",
            "age": "7-12",
            "intents": ["define_explain", "design_create", "reflect_share"],
        },
        {
            "title": "Biodiversity and Climate Change",
            "type": "challenge",
            "age": "7-12",
            "intents": ["define_explain", "design_create", "prompt_discussion", "reflect_share"],
            "safety": ["scissors"],
            "game": "build",
        },
        {
            "title": "Human Impact: Saving Today’s Dinosaurs",
            "type": "challenge",
            "age": "7-12",
            "intents": ["define_explain", "design_create", "prompt_discussion", "reflect_share"],
            "safety": ["scissors"],
            "game": "build",
        },
        {
            "title": "A Future Without Waste",
            "type": "challenge",
            "age": "7-12",
            "intents": ["define_explain", "design_create", "prompt_discussion", "reflect_share"],
            "safety": ["scissors"],
            "game": "build",
        },
    ],
    "XLR-006": [
        {
            "title": "Setting the Groundwork",
            "type": "practice",
            "intents": ["define_explain", "prompt_discussion"],
        },
        {
            "title": "Intro to Game Design",
            "type": "practice",
            "intents": ["define_explain", "design_create"],
        },
        {"title": "Six Parts of a Game", "type": "reference", "intents": ["define_explain"]},
        {
            "title": "Game Design Process",
            "type": "practice",
            "intents": ["design_create", "practice_apply"],
        },
        {"title": "Game Design Process Organizer", "type": "template", "intents": []},
        {"title": "Game Idea Generator", "type": "template", "intents": ["design_create"]},
        {"title": "Parts of a Game Template", "type": "template", "intents": []},
        {
            "title": "Playtest Guide + Reflection",
            "type": "practice",
            "intents": ["practice_apply", "reflect_share"],
        },
        {"title": "Game Roll-Out Checklist", "type": "reference", "intents": []},
        {
            "title": "Game Play Reflection + Classroom Observation + Teacher Reflection",
            "type": "reference",
            "intents": ["reflect_share"],
        },
        {
            "title": "Seven Game-Like Learning Principles",
            "type": "reference",
            "intents": ["define_explain"],
        },
    ],
}


@dataclass(frozen=True)
class ComplementaryCorpus:
    register: SourceRegister
    units: CoachArchiveAnnotationBatch

    def write(self, register_path: Path, units_path: Path) -> None:
        write_source_register(self.register, register_path)
        write_semantic_units(self.units, units_path)


def _audience(value: str) -> RegisterAudience:
    return RegisterAudience(
        declared=None,
        inferred=value,
        confidence="medium",
        review_state="inferred_needs_owner_review",
    )


def _build_register() -> SourceRegister:
    snapshots = tuple(
        Snapshot(
            retrieved_at=RETRIEVED_AT,
            storage="metadata_only",
            rights_state="pending",
            approval_state="candidate",
            review_state="needs_review",
            **snapshot,
        )
        for snapshot in SNAPSHOTS
    )
    families = tuple(
        SourceFamily(
            source_id=family["source_id"],
            title=family["title"],
            publisher=family["publisher"],
            canonical_url=family["canonical_url"],
            source_type="web",
            source_kind="supplemental",
            authority_role="supplemental",
            rights_state="pending",
            rights_basis=family["rights_basis"],
            license_id=family["licence"],
            attribution=family["attribution"],
            redistribution="not_allowed",
            adaptation="permission_required",
            approval_state="candidate",
            review_state="needs_review",
            audience=_audience(family["audience"]),
            scope=tuple(family["scope"]),
            snapshot_ids=tuple(family["snapshots"]),
            related_sources=(),
        )
        for family in FAMILIES
    )
    return SourceRegister(
        schema_version="1.1",
        register_id=REGISTER_ID,
        scope="six reviewed complementary source families",
        manifest_policy={
            "mutates_manifest": False,
            "source_approval": "not_granted",
        },
        sources=(),
        summary=_register_summary(
            (),
            tuple(sorted(families, key=lambda item: item.source_id)),
            tuple(sorted(snapshots, key=lambda item: item.snapshot_id)),
        ),
        processing_outcomes=dict(PROCESSING_OUTCOMES),
        source_families=tuple(sorted(families, key=lambda item: item.source_id)),
        snapshots=tuple(sorted(snapshots, key=lambda item: item.snapshot_id)),
    )


def _unit(
    source_id: str,
    index: int,
    spec: dict[str, Any],
    snapshots: dict[str, Snapshot],
) -> AnnotatedSourceUnit:
    defaults = DEFAULTS[source_id]
    snapshot_id = spec.get("snapshot", defaults["snapshot"])
    snapshot = snapshots[snapshot_id]
    safety = spec.get("safety", [])
    safety_profile = {
        "hazards": list(safety),
        "supervision": (
            "adult_required" if "hot_glue" in safety or "electrical" in safety else "coach_nearby"
        ),
        "mitigations": "Review materials, supervision, and cleanup before use.",
        "review_state": "needs_review",
    }
    game = spec.get("game")
    if game == "build":
        game_profile = {
            "structure": "build_challenge",
            "mechanic": "build_to_constraint",
            "scoring_policy": "no_score",
            "players": "small_group",
            "end_condition": "cooperative",
            "reflection_prompt": "What would you change next time?",
        }
    elif isinstance(game, dict):
        game_profile = game
    else:
        game_profile = None
    age = spec.get("age", defaults["age"])
    minutes = spec.get("minutes", defaults["minutes"])
    return AnnotatedSourceUnit(
        unit_id=f"{source_id}-U{index:03d}",
        source_id=source_id,
        source_path="",
        sha256=snapshot.content_hash,
        unit_type=spec["type"],
        title=spec["title"],
        source_locator=spec["title"],
        audience=AnnotationAudience(
            controlled_value=defaults["audience"],
            inferred_audience=defaults["audience"],
            confidence="medium",
            review_state="inferred_needs_owner_review",
        ),
        source_intent=spec["title"],
        source_intent_evidence="source_stated",
        inference="Candidate complementary unit; no BIOGLOW outcome link established.",
        inference_review_state="needs_review",
        what=spec["title"],
        how="Use the publisher's described activity or prompt.",
        sequence_role="Standalone source unit.",
        learner_action="Participate in the source activity.",
        coach_action="Review materials, safety, age, and fit before use.",
        action_evidence="source_stated",
        controlled_intent_values=tuple(spec.get("intents", [])),
        controlled_intent_review_state="candidate_needs_review",
        assistant_intents=("explain", "locate"),
        evidence=AnnotationEvidence(
            text_or_paraphrase="First-pass source review; confirm at content review.",
            exact_locator=spec["title"],
            review_state="needs_review",
        ),
        bioglow_alignment="not_established",
        proposed_application=("Supplemental course/coach candidate; T-041 excluded by default."),
        review_state="needs_review",
        visual_review_status="not_visually_reviewed",
        disposition=defaults["disposition"],
        extraction_method=defaults["extraction"],
        materials=", ".join(defaults["material_items"]),
        time=f"{minutes} min (estimate)",
        age=age,
        safety=", ".join(safety) if safety else None,
        accessibility=None,
        snapshot_id=snapshot_id,
        approval_state="candidate",
        reviewer=None,
        material_profile={
            "material_class": list(defaults["materials"]),
            "items": list(defaults["material_items"]),
            "substitutions": [],
            "availability": "common",
            "cost": "low",
            "prep": "review",
        },
        time_profile={
            "source_stated_minutes": None,
            "estimate_minutes": minutes,
            "time_band": "40_plus" if minutes >= 40 else "20_40",
        },
        age_profile={"source_stated": age, "reviewed": None},
        safety_profile=safety_profile,
        adaptation_profile={
            "tags": ["visual", "language"],
            "notes": "Offer visual and oral alternatives; review access needs.",
        },
        game_profile=game_profile,
        source_use=tuple(spec.get("source_use", defaults["source_use"])),
        delivery_lane=tuple(spec.get("lane", defaults["lane"])),
    )


def _summary(
    coverage: tuple[SourceAnnotationCoverage, ...],
    units: tuple[AnnotatedSourceUnit, ...],
) -> dict[str, Any]:
    by_type: dict[str, int] = {}
    for unit in units:
        by_type[unit.unit_type] = by_type.get(unit.unit_type, 0) + 1
    return {
        "source_count": len(coverage),
        "unit_count": len(units),
        "by_type": dict(sorted(by_type.items())),
        "comparative_only_units": 0,
        "coach_units": sum(1 for unit in units if unit.audience.controlled_value == "coach"),
        "approved_units": 0,
        "needs_review_units": len(units),
    }


def _build_units(register: SourceRegister) -> CoachArchiveAnnotationBatch:
    snapshots = {snapshot.snapshot_id: snapshot for snapshot in register.snapshots}
    units: list[AnnotatedSourceUnit] = []
    for source_id, specs in UNITS.items():
        for index, spec in enumerate(specs, start=1):
            units.append(_unit(source_id, index, spec, snapshots))
    units_tuple = tuple(sorted(units, key=lambda unit: unit.unit_id))
    coverage = tuple(
        SourceAnnotationCoverage(
            source_id=source_id,
            meaningful_unit_count=len(specs),
            unit_ids=tuple(f"{source_id}-U{index:03d}" for index in range(1, len(specs) + 1)),
            disposition=DEFAULTS[source_id]["disposition"],
            review_state="needs_review",
        )
        for source_id, specs in sorted(UNITS.items())
    )
    return CoachArchiveAnnotationBatch(
        schema_version="1.1",
        annotation_id=ANNOTATION_ID,
        source_register_id=REGISTER_ID,
        scope="six complementary source families",
        sources=coverage,
        units=units_tuple,
        summary=_summary(coverage, units_tuple),
    )


def build_complementary_corpus() -> ComplementaryCorpus:
    register = _build_register()
    return ComplementaryCorpus(register=register, units=_build_units(register))
