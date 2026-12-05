from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.vocabulary.registry import (  # noqa: E402
    explain_part_selection,
    load_vocabulary,
)

PILOT_PATH = REPO_ROOT / "data" / "ontology" / "bag7-selection-rationales.json"
CHUNKS_PATH = REPO_ROOT / "data" / "chunks" / "build-text-2.jsonl"
ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "session-5.json"
BUILD_PDF = (
    REPO_ROOT
    / "docs"
    / "source"
    / "First-Inspires"
    / "First-Inspires"
    / "Session Material"
    / "bioglow-building-instrction-Text-2.pdf"
)


def normalize(text: str) -> str:
    return " ".join(
        text.replace("\ufffd", "'")
        .replace("\u2019", "'")
        .replace("\u2018", "'")
        .split()
    ).casefold()


def production_chunks() -> dict[str, dict]:
    return {
        json.loads(line)["chunk_id"]: json.loads(line)
        for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def pdf_pages() -> dict[int, str]:
    document = pymupdf.open(BUILD_PDF)
    try:
        return {
            page + 1: normalize(document[page].get_text("text"))
            for page in range(document.page_count)
        }
    finally:
        document.close()


class Bag7SelectionPilotDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not PILOT_PATH.is_file():
            raise unittest.SkipTest("Bag 7 pilot data is not present")
        cls.registry = load_vocabulary(PILOT_PATH)
        cls.chunks = production_chunks()
        cls.pages = pdf_pages()
        cls.ontology = json.loads(ONTOLOGY_PATH.read_text(encoding="utf-8"))
        cls.outcomes = {
            outcome["outcome_id"]: outcome for outcome in cls.ontology["outcomes"]
        }
        cls.build_units = {
            unit["unit_id"]: unit
            for unit in cls.ontology["units"]
            if unit["unit_type"] == "build_step"
        }

    def test_pilot_loads_as_version_0_3_with_expected_collections(self) -> None:
        self.assertEqual(self.registry.schema_version, "0.3")
        self.assertEqual(len(self.registry.occurrences), 12)
        self.assertEqual(len(self.registry.selection_rationales), 10)
        self.assertEqual(len(self.registry.function_claims), 10)
        self.assertEqual(len(self.registry.step_sessions), 12)

    def test_every_step_is_a_real_production_build_chunk(self) -> None:
        steps = {occurrence.step for occurrence in self.registry.occurrences}
        self.assertEqual(len(steps), 12)
        for step in steps:
            self.assertIsNotNone(step)
            assert step is not None
            self.assertIn(step, self.chunks)
            self.assertIn("Bag 7", self.chunks[step]["title"])
            self.assertIn("Lift Research Device", self.chunks[step]["title"])
        for link in self.registry.step_sessions:
            self.assertIn(link.step_id, self.chunks)

    def test_every_pilot_step_has_reviewed_session_5_evidence(self) -> None:
        pilot_steps = {occurrence.step for occurrence in self.registry.occurrences}
        self.assertTrue(set(self.build_units).issubset(pilot_steps))
        for step in pilot_steps:
            assert step is not None
            self.assertEqual(self.registry.session_ids_for_step(step), ("session-5",))
            if step in self.build_units:
                unit = self.build_units[step]
                self.assertEqual(unit["review_state"], "reviewed")
                self.assertEqual(unit["locator"]["bag"], "7")
                self.assertIn(
                    "outcome-5-1", unit["pedagogical_intent"]["outcome_ids"]
                )

    def test_every_occurrence_label_appears_on_its_source_page(self) -> None:
        for occurrence in self.registry.occurrences:
            page = int(occurrence.provenance["page"])
            label = normalize(str(occurrence.attributes["source_label"]))
            self.assertIn(label, self.pages[page], occurrence.occurrence_id)

    def test_every_rationale_span_is_in_the_production_source(self) -> None:
        for rationale in self.registry.selection_rationales:
            page = int(rationale.evidence["page"])
            span = normalize(str(rationale.evidence["span"]))
            self.assertIn(span, self.pages[page], rationale.rationale_id)

    def test_every_step_session_cites_the_guide_outcome_evidence(self) -> None:
        outcome = self.outcomes["outcome-5-1"]
        expected_span = normalize(outcome["text"])
        for link in self.registry.step_sessions:
            self.assertEqual(link.session_id, "session-5")
            self.assertEqual(link.evidence["source_id"], "session-guide")
            self.assertEqual(int(link.evidence["page"]), 18)
            self.assertIn(normalize(str(link.evidence["span"])), expected_span)

    def test_rationale_outcomes_are_only_linked_when_they_name_the_step(self) -> None:
        for rationale in self.registry.selection_rationales:
            if rationale.outcome_ids:
                self.assertEqual(rationale.outcome_ids, ("outcome-5-1",))
                self.assertFalse(rationale.no_direct_outcome)
                self.assertIn(
                    rationale.step_id,
                    {
                        "build-text-2#p015-step23.1-lift-research-device",
                    },
                )
            else:
                self.assertTrue(rationale.no_direct_outcome)
                self.assertTrue(rationale.no_direct_outcome_rationale)

    def test_unsupported_steps_have_no_rationale_claim(self) -> None:
        plate = self.registry.occurrence_by_id[
            "occ:bag7:step01.1-tan-2x8-plate"
        ]
        pin = self.registry.occurrence_by_id["occ:bag7:step30-pin"]

        for occurrence in (plate, pin):
            explanation = explain_part_selection(
                self.registry, occurrence.occurrence_id
            )
            self.assertEqual(explanation.state, "unknown")
            self.assertEqual(explanation.rationales, ())
            self.assertEqual(explanation.session_ids, ("session-5",))

    def test_repeated_pin_is_grouped_with_source_supported_count(self) -> None:
        occurrence = self.registry.occurrence_by_id[
            "occ:bag7:step14-green-1l-pin"
        ]
        rationales = [
            rationale
            for rationale in self.registry.selection_rationales
            if rationale.occurrence_id == occurrence.occurrence_id
        ]

        self.assertEqual(occurrence.quantity, 4)
        self.assertEqual(len(rationales), 1)
        self.assertIn("each of these four holes", self.pages[14])

    def test_motor_rationale_explains_why_it_powers_the_lift(self) -> None:
        explanation = explain_part_selection(
            self.registry, "occ:bag7:step12.1-electric-motor"
        )

        self.assertEqual(explanation.state, "supported")
        self.assertEqual(explanation.session_ids, ("session-5",))
        self.assertEqual(len(explanation.rationales), 1)
        rationale = explanation.rationales[0]
        self.assertEqual(rationale.goal, "power the lift research device")
        self.assertIn("powers the lift research device", rationale.rationale_text)
        self.assertEqual(rationale.evidence["source_id"], "build-text-2")
        self.assertEqual(int(rationale.evidence["page"]), 14)
        self.assertIn("motor", normalize(str(rationale.evidence["span"])))
        self.assertEqual(len(explanation.function_claims), 1)
        self.assertEqual(explanation.function_claims[0].role, "actuator")

    def test_session_use_never_lands_on_a_global_concept(self) -> None:
        for occurrence in self.registry.occurrences:
            self.assertIsNone(occurrence.concept_id)
        for concept in self.registry.concepts:
            self.assertFalse(hasattr(concept, "session_ids"))


if __name__ == "__main__":
    unittest.main()
