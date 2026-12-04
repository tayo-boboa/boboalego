from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
BOOK2_PDF = (
    REPO_ROOT
    / "docs/source/First-Inspires/First-Inspires/Session Material"
    / "bioglow-building-instrction-Text-2.pdf"
)

from bioglow.ingest.step_records import (  # noqa: E402
    BUILD_RECORD_SCHEMA_VERSION,
    EvidenceSource,
    ReviewState,
    StepRecord,
    extract_build_records,
    parse_text_steps,
    parse_visual_page,
    verbalize,
)


def document(*page_texts: list[str]) -> dict:
    pages = [
        {"page": index, "blocks": [{"text": text} for text in texts]}
        for index, texts in enumerate(page_texts, start=1)
    ]
    return {
        "doc_id": "build-text-1",
        "source_path": "Session Material/biglow-buidling-instrction-Text-1.pdf",
        "page_count": len(pages),
        "pages": pages,
    }


def book2_document() -> dict | None:
    if not BOOK2_PDF.is_file():
        return None
    pdf = pymupdf.open(BOOK2_PDF)
    pages = [
        {
            "page": index + 1,
            "blocks": [
                {"text": pdf[index].get_text("text"), "bbox": list(pdf[index].rect)}
            ],
        }
        for index in range(pdf.page_count)
    ]
    return {
        "doc_id": "build-text-2",
        "source_path": str(BOOK2_PDF),
        "page_count": pdf.page_count,
        "pages": pages,
    }


class ParseTextStepsTests(unittest.TestCase):
    def test_sub_build_header_scopes_step_numbers_and_ids(self) -> None:
        doc = {
            "doc_id": "build-text-2",
            "source_path": "Session Material/build-text-2.pdf",
            "page_count": 1,
            "pages": [
                {
                    "page": 1,
                    "blocks": [
                        {
                            "text": "\n".join(
                                [
                                    "Building Instructions:",
                                    "Sub-Build: Creature A",
                                    "1. Place a red 2x2 brick.",
                                    "Sub-Build: Creature B",
                                    "1. Place a blue 2x2 brick.",
                                ]
                            )
                        }
                    ],
                }
            ],
        }

        records = parse_text_steps(doc, source_hash="abc")

        self.assertEqual(
            [(record.sub_build, record.step, record.record_id) for record in records],
            [
                ("Creature A", 1, "build-text-2#p001-step01-creature-a"),
                ("Creature B", 1, "build-text-2#p001-step01-creature-b"),
            ],
        )
        self.assertTrue(all(record.book == 2 for record in records))

    def test_book2_preserves_five_sub_builds_and_104_top_level_steps(self) -> None:
        doc = book2_document()
        if doc is None:
            self.skipTest("Book 2 text PDF is not present")

        records = parse_text_steps(doc, source_hash="book2")

        step_keys = {
            (record.sub_build, record.step)
            for record in records
            if record.step is not None
        }
        self.assertEqual(len(step_keys), 104)
        self.assertEqual(
            {record.sub_build for record in records if record.step is not None},
            {
                "Black and White Flying Creature",
                "Colorful Flying Creature",
                "Amphibious Creature",
                "Lift Research Device",
                "Hub and Sensor Frame",
            },
        )
        self.assertEqual(
            {record.bag for record in records if record.step is not None},
            {4, 5, 6, 7, 8},
        )
        self.assertIn(21, {record.group for record in records if record.group is not None})
        self.assertTrue(all(record.book == 2 for record in records))

    def test_step_schema_contains_sub_build_and_no_required_caption(self) -> None:
        record = StepRecord(
            doc_id="build-text-2",
            source_path="Session Material/build-text-2.pdf",
            source_hash="source-sha",
            page=14,
            step=13,
            substep=None,
            sub_build="Lift Research Device",
            book=2,
            bag=7,
            group=18,
        )

        payload = record.to_dict()

        self.assertEqual(payload["sub_build"], "Lift Research Device")
        self.assertEqual(
            payload["record_id"],
            "build-text-2#p014-step13-lift-research-device",
        )
        self.assertEqual(payload["schema_version"], BUILD_RECORD_SCHEMA_VERSION)
        self.assertNotIn("caption", payload)

    def test_each_fact_carries_its_source_locator(self) -> None:
        sentence = "Place a red 2x2 brick on the previous piece."
        doc = {
            "doc_id": "build-text-1",
            "source_path": "Session Material/build-text-1.pdf",
            "page_count": 1,
            "pages": [
                {
                    "page": 7,
                    "blocks": [
                        {
                            "text": f"3. {sentence}",
                            "bbox": [10.0, 20.0, 200.0, 40.0],
                        }
                    ],
                }
            ],
        }

        records = parse_text_steps(doc, source_hash="source-sha")
        self.assertEqual(len(records), 1)
        record = records[0]

        for fact in [*record.parts, *record.actions, *record.relations]:
            self.assertEqual(fact.evidence.source_path, doc["source_path"])
            self.assertEqual(fact.evidence.source_hash, "source-sha")
            self.assertEqual(fact.evidence.page, 7)
            self.assertEqual(fact.evidence.text_span, sentence)
            self.assertEqual(fact.evidence.bbox, [10.0, 20.0, 200.0, 40.0])
            self.assertEqual(fact.source, EvidenceSource.TEXT)
            self.assertIn(
                fact.review, (ReviewState.SOURCE_STATED, ReviewState.NEEDS_REVIEW)
            )

    def test_parses_steps_with_bag_group_and_parts(self) -> None:
        doc = document(
            [
                "Bag 2 (3 groups of bricks)",
                "Group 5 contains the pieces for steps 23-30.",
                "1.1. Place a green 16x16 plate in front of you.",
                "2. Place a red 2x2 brick, centered vertically and horizontally, "
                "on the previous piece.",
            ]
        )

        records = parse_text_steps(doc, source_hash="abc")

        self.assertEqual(len(records), 2)
        first = records[0]
        self.assertEqual(first.step, 1)
        self.assertEqual(first.substep, "1")
        self.assertEqual(first.bag, 2)
        self.assertEqual(first.group, 5)
        self.assertEqual(first.parts[0].concept, "green 16x16 plate")
        self.assertEqual(first.parts[0].colour, "green")
        self.assertEqual(first.parts[0].shape, "16x16")
        self.assertEqual(first.parts[0].count, 1)
        self.assertEqual(first.parts[0].source, EvidenceSource.TEXT)
        self.assertIn("Place", [a.verb for a in first.actions])

    def test_unresolved_reference_is_flagged_for_review(self) -> None:
        doc = document(
            ["2. Place a red 2x2 brick on the previous piece."]
        )

        records = parse_text_steps(doc, source_hash="abc")

        self.assertEqual(records[0].step, 2)
        self.assertEqual(records[0].parts[0].concept, "red 2x2 brick")
        self.assertEqual(records[0].parts[0].review, ReviewState.SOURCE_STATED)
        self.assertTrue(any(n.field == "reference" for n in records[0].review))

    def test_previous_two_pieces_is_preserved_as_an_unresolved_reference(self) -> None:
        doc = document(["2. Place a red 2x2 brick between the previous two pieces."])

        record = parse_text_steps(doc, source_hash="abc")[0]

        self.assertTrue(any(note.field == "reference" for note in record.review))
        relation = next(item for item in record.relations if item.predicate == "between")
        self.assertIsNone(relation.object)
        self.assertEqual(relation.review, ReviewState.NEEDS_REVIEW)

    def test_extracts_relations(self) -> None:
        doc = document(
            ["2. Place a dark green 2x6 brick, vertically, to the left of the previous piece."]
        )

        records = parse_text_steps(doc, source_hash="abc")

        predicates = [r.predicate for r in records[0].relations]
        self.assertIn("to the left of", predicates)

    def test_part_type_matching_does_not_find_arch_inside_research(self) -> None:
        doc = document(
            ["1. Place a tan 1x6 plate on the front row of the lift research device."]
        )

        record = parse_text_steps(doc, source_hash="abc")[0]

        self.assertEqual(
            [part.concept_id for part in record.parts],
            ["part:plate"],
        )
        self.assertEqual(
            [action.object_ref for action in record.actions],
            ["tan 1x6 plate"],
        )

    def test_composite_colour_is_not_truncated_to_its_base_colour(self) -> None:
        doc = document(["1. Place a dark brown 1x2 brick behind the previous piece."])

        record = parse_text_steps(doc, source_hash="abc")[0]

        self.assertEqual(record.parts[0].colour, "dark brown")

    def test_action_targets_only_the_commanded_part_not_its_relation_anchor(self) -> None:
        doc = document(["1. Place a red 2x2 brick on a green 1x4 plate."])

        record = parse_text_steps(doc, source_hash="abc")[0]

        self.assertEqual(
            [action.object_ref for action in record.actions],
            ["red 2x2 brick"],
        )

    def test_legal_disclosure_number_is_not_a_part_count(self) -> None:
        doc = document(
            ["7.2. Bricks for the Blind is a registered tax exempt 501(c)(3) corporation."]
        )

        record = parse_text_steps(doc, source_hash="abc")[0]

        self.assertEqual(record.parts, [])

    def test_sensor_descriptors_enrich_one_sensor_and_context_actions_resolve(self) -> None:
        doc = document(
            [
                "1. Find an electric color sensor. This looks like a black and white "
                "3x3x3 cube with a cable on one side and a window on the opposite side.",
                "2. Rotate the sensor so the window is at the bottom and so there are "
                "two holes on the back side.",
                "3. Push the holes on the back side of the sensor to the two pins on "
                "the front side of the frame.",
                "4. Attach the cable to the right rectangular hole on the side of the box.",
            ]
        )

        records = parse_text_steps(doc, source_hash="abc")

        self.assertEqual(len(records[0].parts), 1)
        sensor = records[0].parts[0]
        self.assertEqual(sensor.concept_id, "part:colour-sensor")
        self.assertEqual(sensor.colours, ["black", "white"])
        self.assertEqual(sensor.shape, "3x3x3")
        self.assertEqual(records[0].actions[0].object_ref, "electric color sensor")
        self.assertEqual(records[1].actions[0].object_ref, "electric color sensor")
        self.assertEqual(
            records[2].actions[0].object_ref,
            "two holes on the back side of the sensor",
        )
        connected = next(
            relation
            for relation in records[2].relations
            if relation.predicate == "connected_to"
        )
        self.assertEqual(
            connected.subject,
            "two holes on the back side of the sensor",
        )
        self.assertEqual(
            connected.object,
            "two pins on the front side of the frame",
        )
        self.assertEqual(
            records[3].actions[0].object_ref,
            "cable on the electric color sensor",
        )
        attached = next(
            relation
            for relation in records[3].relations
            if relation.predicate == "attached_to"
        )
        self.assertEqual(attached.subject, "cable on the electric color sensor")
        self.assertEqual(
            attached.object,
            "right rectangular hole on the hub box",
        )

    def test_pair_wing_and_tree_contexts_resolve_as_relation_endpoints(self) -> None:
        doc = document(
            [
                "1. Place a red 2x2 brick in front of the front pair of 1x5x4 "
                "inverted half arches.",
                "2. Place a blue 1x2 plate on the leftmost column of the wing.",
                "3. Place a green 1x2 tile. The right side should touch the rest of the tree.",
            ]
        )

        records = parse_text_steps(doc, source_hash="abc")

        pair_relation = next(
            relation
            for relation in records[0].relations
            if relation.predicate == "in front of"
        )
        self.assertEqual(
            pair_relation.object,
            "front pair of 1x5x4 inverted half arches",
        )
        wing_relation = next(
            relation for relation in records[1].relations if relation.predicate == "on"
        )
        self.assertEqual(wing_relation.object, "wing")
        touch_relation = next(
            relation for relation in records[2].relations if relation.predicate == "touches"
        )
        self.assertEqual(touch_relation.subject, "green 1x2 tile")
        self.assertEqual(touch_relation.object, "rest of the tree")

    def test_relation_with_previous_piece_keeps_subject_and_marks_unknown_object(self) -> None:
        doc = document(["2. Place a red 2x2 brick on the previous piece."])

        record = parse_text_steps(doc, source_hash="abc")[0]
        relation = record.relations[0]

        self.assertEqual(relation.subject, "red 2x2 brick")
        self.assertIsNone(relation.object)
        self.assertEqual(relation.review, ReviewState.NEEDS_REVIEW)
        self.assertTrue(any(note.field == "reference" for note in record.review))
        self.assertIn("red 2x2 brick on unknown", verbalize(record))

    def test_previous_piece_resolves_to_the_preceding_action_target(self) -> None:
        doc = document(
            [
                "1. Place a red 2x2 brick.",
                "2. Place a blue 1x2 brick on the previous piece.",
            ]
        )

        records = parse_text_steps(doc, source_hash="abc")

        relation = next(
            item for item in records[1].relations if item.predicate == "on"
        )
        self.assertEqual(relation.subject, "blue 1x2 brick")
        self.assertEqual(relation.object, "red 2x2 brick")
        self.assertEqual(relation.review, ReviewState.SOURCE_STATED)

    def test_explicit_repeat_expands_one_part_and_links_the_repeat_action(self) -> None:
        doc = document(
            [
                "2. Place a dark green 2x6 brick to the left of the previous piece. "
                "Repeat on the right side.",
            ]
        )

        record = parse_text_steps(doc, source_hash="abc")[0]

        repeated = [part for part in record.parts if part.concept == "dark green 2x6 brick"]
        self.assertEqual(len(repeated), 2)
        self.assertEqual(repeated[1].count, 1)
        self.assertEqual(repeated[1].evidence.text_span, "Repeat on the right side.")
        repeat_action = next(action for action in record.actions if action.verb == "Repeat")
        self.assertEqual(repeat_action.object_ref, "dark green 2x6 brick")

    def test_centering_qualifiers_and_attachment_relation_are_both_preserved(self) -> None:
        doc = document(
            [
                "2. Place a red 2x2 brick, centered vertically and horizontally, "
                "on the previous piece."
            ]
        )

        record = parse_text_steps(doc, source_hash="abc")[0]
        relations = record.relations

        centered = next(relation for relation in relations if relation.predicate == "centered")
        attached = next(relation for relation in relations if relation.predicate == "on")
        self.assertEqual(centered.qualifiers["axes"], "vertically,horizontally")
        self.assertEqual(centered.review, ReviewState.SOURCE_STATED)
        self.assertEqual(attached.review, ReviewState.NEEDS_REVIEW)
        self.assertIsNone(attached.object)
        self.assertIn("axes=vertically,horizontally", verbalize(record))

    def test_step_without_facts_is_flagged(self) -> None:
        doc = document(["7. Continue building as shown."])

        records = parse_text_steps(doc, source_hash="abc")

        self.assertEqual(records[0].step, 7)
        self.assertTrue(any(n.field == "facts" for n in records[0].review))

    def test_part_count_remains_unknown_when_instruction_does_not_state_quantity(self) -> None:
        doc = document(["2. Red 2x2 brick is placed on the previous piece."])

        record = parse_text_steps(doc, source_hash="abc")[0]

        self.assertEqual(record.parts[0].count, None)

    def test_extracts_each_explicit_part_mention_in_a_step(self) -> None:
        doc = document(
            ["4. Place a red 2x2 brick and a green 1x4 plate on the previous piece."]
        )

        record = parse_text_steps(doc, source_hash="abc")[0]

        self.assertEqual(
            [part.concept for part in record.parts],
            ["red 2x2 brick", "green 1x4 plate"],
        )

    def test_part_attributes_do_not_bleed_across_instruction_sentences(self) -> None:
        doc = document(["4. Place a red 2x2 brick. Add a green 1x4 plate."])

        record = parse_text_steps(doc, source_hash="abc")[0]

        self.assertEqual(
            [(part.concept, part.colour, part.shape) for part in record.parts],
            [
                ("red 2x2 brick", "red", "2x2"),
                ("green 1x4 plate", "green", "1x4"),
            ],
        )

    def test_part_occurrences_link_to_reusable_source_taxonomy_concepts(self) -> None:
        doc = document(
            [
                "1. Place a red 2x2 brick.",
                "2. Add a green 1x4 brick.",
            ]
        )

        records = parse_text_steps(doc, source_hash="abc")

        self.assertEqual(records[0].parts[0].concept_id, "part:brick")
        self.assertEqual(records[1].parts[0].concept_id, "part:brick")
        self.assertNotEqual(records[0].parts[0].concept, records[1].parts[0].concept)
        uses = [relation for relation in records[0].relations if relation.predicate == "uses_part"]
        self.assertEqual(len(uses), 1)
        self.assertEqual(uses[0].subject, records[0].record_id)
        self.assertEqual(uses[0].object, "part:brick")
        self.assertEqual(uses[0].qualifiers["part_label"], "red 2x2 brick")
        self.assertEqual(uses[0].evidence.source_hash, "abc")

    def test_source_specific_part_terms_keep_distinct_taxonomy_concepts(self) -> None:
        doc = document(
            [
                "21. Find the brown 1x1 quarter circle tile.",
                "22. Find a brown 1x5x4 inverted half arch.",
            ]
        )

        records = parse_text_steps(doc, source_hash="abc")

        self.assertEqual(
            [record.parts[0].concept_id for record in records],
            ["part:quarter-circle-tile", "part:inverted-half-arch"],
        )

    def test_relation_endpoints_are_separate_part_occurrences(self) -> None:
        doc = document(["2. Place a red 2x2 brick on a green 1x4 plate."])

        record = parse_text_steps(doc, source_hash="abc")[0]

        self.assertEqual(
            [part.concept for part in record.parts],
            ["red 2x2 brick", "green 1x4 plate"],
        )

    def test_contextual_build_statement_is_not_misclassified_as_an_instruction(self) -> None:
        doc = document(["1.1. We are going to build a tree."])

        record = parse_text_steps(doc, source_hash="abc")[0]

        self.assertEqual(record.actions, [])

    def test_instruction_with_unresolved_action_target_is_marked_for_review(self) -> None:
        doc = document(["2. Place it in front of you."])

        action = parse_text_steps(doc, source_hash="abc")[0].actions[0]

        self.assertEqual(action.verb, "Place")
        self.assertIsNone(action.object_ref)
        self.assertEqual(action.review, ReviewState.NEEDS_REVIEW)

    def test_bag_comes_from_summary_group_map(self) -> None:
        doc = {
            "doc_id": "build-text-1",
            "source_path": "Session Material/biglow-buidling-instrction-Text-1.pdf",
            "page_count": 2,
            "pages": [
                {
                    "page": 1,
                    "blocks": [
                        {
                            "text": "Bag 1 (3 groups)\n"
                            "Group 1 contains the pieces for steps 1-6."
                        }
                    ],
                },
                {
                    "page": 2,
                    "blocks": [
                        {
                            "text": "Building Instructions:\n"
                            "Group 1.\n"
                            "1. Place a green 16x16 plate in front of you."
                        }
                    ],
                },
            ],
        }

        records = parse_text_steps(doc, source_hash="abc")

        self.assertEqual(records[0].step, 1)
        self.assertEqual(records[0].group, 1)
        self.assertEqual(records[0].bag, 1)

    def test_verbalize_includes_step_parts_and_actions(self) -> None:
        doc = document(["2. Place a red 2x2 brick on the previous piece."])

        record = parse_text_steps(doc, source_hash="abc")[0]
        text = verbalize(record)

        self.assertIn("Step 2", text)
        self.assertIn("Parts:", text)
        self.assertIn("red 2x2 brick", text)
        self.assertIn("Action: Place", text)
        self.assertIn("Source:", text)

    def test_record_serializes_to_stable_json_with_fact_provenance(self) -> None:
        doc = document(["2. Place a red 2x2 brick on the previous piece."])

        payload = parse_text_steps(doc, source_hash="abc")[0].to_dict()
        serialized = json.dumps(payload, sort_keys=True)
        part = payload["parts"][0]

        self.assertEqual(payload["record_id"], "build-text-1#p001-step02")
        self.assertEqual(payload["schema_version"], BUILD_RECORD_SCHEMA_VERSION)
        self.assertEqual(payload["visual_observations"], [])
        self.assertIn("Parts:", payload["text"])
        self.assertIn("Source:", payload["text"])
        self.assertIn('"source_hash": "abc"', serialized)
        self.assertEqual(part["evidence"]["source_path"], doc["source_path"])
        self.assertEqual(part["evidence"]["page"], 1)
        self.assertEqual(part["source"], EvidenceSource.TEXT)
        self.assertEqual(part["review"], ReviewState.SOURCE_STATED)

    def test_visual_page_produces_located_ocr_record_without_inventing_parts(self) -> None:
        page = {
            "doc_id": "build-visual-1",
            "source_path": "Session Material/build-visual-1.pdf",
            "page": 3,
            "width": 623.1,
            "height": 566.4,
            "low_confidence": False,
            "blocks": [
                {
                    "type": "image",
                    "text": "1X 1",
                    "bbox": [65.7, 46.5, 504.1, 428.9],
                    "spans": [
                        {"text": "1X", "bbox": [80.0, 60.0, 90.0, 68.0], "confidence": 0.9},
                        {"text": "1", "bbox": [48.0, 200.0, 62.0, 225.0], "confidence": 0.99},
                    ],
                },
                {"type": "number", "text": "3", "bbox": [567.0, 508.6, 573.2, 516.5]},
                {"type": "footer", "text": "footer 3", "bbox": [45.1, 554.1, 135.3, 559.9]},
            ],
        }

        records = parse_visual_page(
            page,
            source_hash="visual-sha",
            crop_paths=["data/media/build/build-visual-1/page-3-step-01.png"],
        )

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record.doc_id, "build-visual-1")
        self.assertEqual(record.source_hash, "visual-sha")
        self.assertEqual(record.page, 3)
        self.assertEqual(record.step, 1)
        self.assertEqual(record.crop_path, "data/media/build/build-visual-1/page-3-step-01.png")
        self.assertIn("1X", record.ocr_text)
        self.assertNotIn("1\n", record.ocr_text)
        self.assertEqual(record.parts, [])
        self.assertEqual(record.actions, [])
        self.assertEqual(record.relations, [])
        self.assertTrue(any(note.field == "facts" for note in record.review))

    def test_build_record_extraction_combines_text_and_visual_sources(self) -> None:
        text_doc = document(["2. Place a red 2x2 brick on the previous piece."])
        visual_page = {
            "doc_id": "build-visual-1",
            "source_path": "Session Material/build-visual-1.pdf",
            "page": 3,
            "width": 623.1,
            "height": 566.4,
            "low_confidence": False,
            "blocks": [
                {
                    "type": "image",
                    "text": "1X 1",
                    "bbox": [65.7, 46.5, 504.1, 428.9],
                    "spans": [
                        {"text": "1X", "bbox": [80.0, 60.0, 90.0, 68.0], "confidence": 0.9},
                        {"text": "1", "bbox": [48.0, 200.0, 62.0, 225.0], "confidence": 0.99},
                    ],
                },
                {"type": "number", "text": "3", "bbox": [567.0, 508.6, 573.2, 516.5]},
            ],
        }
        fallback_page = {
            **visual_page,
            "page": 4,
            "blocks": [
                {"type": "image", "text": "cover diagram", "bbox": [30.0, 20.0, 200.0, 300.0]}
            ],
        }

        records = extract_build_records(
            text_doc,
            [visual_page, fallback_page],
            source_hashes={"build-text-1": "text-sha", "build-visual-1": "visual-sha"},
            crop_paths={"build-visual-1#p003-step01": "media/visual-1/page-3-step-1.png"},
        )
        reversed_records = extract_build_records(
            text_doc,
            [fallback_page, visual_page],
            source_hashes={"build-text-1": "text-sha", "build-visual-1": "visual-sha"},
            crop_paths={"build-visual-1#p003-step01": "media/visual-1/page-3-step-1.png"},
        )

        serialized = json.dumps(records, sort_keys=True)
        self.assertEqual(records, reversed_records)
        self.assertIn('"build-text-1#p001-step02"', serialized)
        self.assertIn('"build-visual-1#p003-step01"', serialized)
        self.assertEqual(records[0]["parts"][0]["evidence"]["source_hash"], "text-sha")
        self.assertEqual(records[1]["source_hash"], "visual-sha")
        self.assertEqual(records[1]["crop_path"], "media/visual-1/page-3-step-1.png")
        self.assertEqual(records[2]["record_id"], "build-visual-1#p004")
        self.assertIsNone(records[2]["step"])
        self.assertTrue(any(note["field"] == "step" for note in records[2]["review"]))


if __name__ == "__main__":
    unittest.main()
