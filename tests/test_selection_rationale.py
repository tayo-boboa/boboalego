from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.vocabulary.registry import (  # noqa: E402
    PartConcept,
    explain_part_selection,
    load_vocabulary,
    write_registry,
)


def base_seed(schema_version: str = "0.3") -> dict:
    return {
        "schema_version": schema_version,
        "sources": {"book_2_text": "build-text-2"},
        "counts": {"text_concepts": 1, "occurrences": 1},
        "text_concepts": [
            {
                "concept_id": "part:motor",
                "category": "motor",
                "colour": "grey",
                "dimensions": None,
                "books": [2],
                "derived_capabilities": ["drive"],
                "derived_roles": ["actuator"],
                "review_state": "source_stated",
                "claim_type": "source_stated",
                "pages": [12],
            }
        ],
        "occurrences": [
            {
                "occurrence_id": "occ:bag7:motor",
                "project_id": "book2",
                "sub_build_id": "bag7-lift",
                "step": "book2:bag7:step:12",
                "substep": None,
                "concept_id": "part:motor",
                "quantity": 1,
                "attributes": {"colour": "grey"},
                "review_state": "source_stated",
                "provenance": {"doc_id": "build-text-2", "page": 12},
            }
        ],
    }


def seed_with_rationale() -> dict:
    seed = base_seed()
    seed["function_claims"] = [
        {
            "claim_id": "fn:bag7:motor",
            "occurrence_id": "occ:bag7:motor",
            "role": "actuator",
            "goal": "power the lift",
            "step": "book2:bag7:step:12",
            "claim_type": "source_stated",
            "review_state": "source_stated",
            "evidence": {
                "source_id": "build-text-2",
                "page": 12,
                "span": "The motor turns the axle.",
            },
        }
    ]
    seed["selection_rationales"] = [
        {
            "rationale_id": "rat:bag7:motor",
            "occurrence_id": "occ:bag7:motor",
            "step_id": "book2:bag7:step:12",
            "goal": "power the lift",
            "rationale_text": "The motor is chosen because it drives the gear train.",
            "basis_claim_ids": [
                "concept:part:motor:grey:unknown:capability:drive"
            ],
            "function_claim_id": "fn:bag7:motor",
            "outcome_ids": [],
            "no_direct_outcome": True,
            "no_direct_outcome_rationale": "No Guide outcome names this mechanical step.",
            "claim_type": "source_stated",
            "review_state": "source_stated",
            "evidence": {
                "source_id": "build-text-2",
                "page": 12,
                "step": "12",
                "span": "Place the motor on the hub.",
            },
        }
    ]
    return seed


def seed_with_session_link() -> dict:
    seed = seed_with_rationale()
    seed["step_sessions"] = [
        {
            "step_id": "book2:bag7:step:12",
            "session_id": "session-5",
            "claim_type": "source_stated",
            "review_state": "reviewed",
            "evidence": {
                "source_id": "guide",
                "page": 18,
                "span": "Build the Lift Research Device.",
            },
        }
    ]
    return seed


def seed_with_unresolved_concept_rationale() -> dict:
    seed = base_seed()
    seed["counts"]["occurrences"] = 2
    seed["occurrences"].append(
        {
            "occurrence_id": "occ:bag7:unknown-arm",
            "project_id": "book2",
            "sub_build_id": "bag7-lift",
            "step": "book2:bag7:step:14",
            "substep": None,
            "concept_id": None,
            "quantity": 1,
            "attributes": {"source_label": "lift arm"},
            "review_state": "source_stated",
            "provenance": {"doc_id": "build-text-2", "page": 14},
        }
    )
    seed["selection_rationales"] = [
        {
            "rationale_id": "rat:bag7:unknown-arm",
            "occurrence_id": "occ:bag7:unknown-arm",
            "step_id": "book2:bag7:step:14",
            "goal": None,
            "rationale_text": "The lift arm reaches the platform.",
            "basis_claim_ids": [],
            "function_claim_id": None,
            "outcome_ids": ["outcome:session-5:build"],
            "no_direct_outcome": False,
            "no_direct_outcome_rationale": None,
            "claim_type": "source_stated",
            "review_state": "source_stated",
            "evidence": {
                "source_id": "build-text-2",
                "page": 14,
                "span": "Attach the lift arm.",
            },
        }
    ]
    return seed


def seed_with_rationale_claim(claim_type: str, review_state: str) -> dict:
    seed = seed_with_session_link()
    seed["selection_rationales"][0]["claim_type"] = claim_type
    seed["selection_rationales"][0]["review_state"] = review_state
    return seed


def seed_with_session_only() -> dict:
    seed = seed_with_session_link()
    seed["selection_rationales"] = []
    seed["function_claims"] = []
    return seed


def seed_with_two_rationales() -> dict:
    seed = seed_with_session_link()
    second = dict(seed["selection_rationales"][0])
    second["rationale_id"] = "rat:bag7:motor:second"
    second["rationale_text"] = "The motor's shaft fits the hub."
    seed["selection_rationales"].append(second)
    return seed


def write_seed(root: Path, seed: dict) -> Path:
    path = root / "seed.json"
    path.write_text(json.dumps(seed), encoding="utf-8")
    return path


class VersionCompatibilityTests(unittest.TestCase):
    def test_version_0_2_seed_has_no_selection_rationales_or_step_sessions(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir), base_seed("0.2")))

            self.assertEqual(registry.schema_version, "0.2")
            self.assertEqual(registry.selection_rationales, ())
            self.assertEqual(registry.step_sessions, ())

    def test_version_0_3_seed_without_rationales_loads_empty_collections(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir), base_seed("0.3")))

            self.assertEqual(registry.schema_version, "0.3")
            self.assertEqual(registry.selection_rationales, ())
            self.assertEqual(registry.step_sessions, ())


class SelectionRationaleLoadingTests(unittest.TestCase):
    def test_loads_source_stated_rationale_with_all_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir), seed_with_rationale()))

            self.assertEqual(len(registry.selection_rationales), 1)
            rationale = registry.rationale_by_id["rat:bag7:motor"]
            self.assertEqual(rationale.occurrence_id, "occ:bag7:motor")
            self.assertEqual(rationale.step_id, "book2:bag7:step:12")
            self.assertEqual(rationale.goal, "power the lift")
            self.assertEqual(
                rationale.rationale_text,
                "The motor is chosen because it drives the gear train.",
            )
            self.assertEqual(
                rationale.basis_claim_ids,
                ("concept:part:motor:grey:unknown:capability:drive",),
            )
            self.assertEqual(rationale.function_claim_id, "fn:bag7:motor")
            self.assertEqual(rationale.outcome_ids, ())
            self.assertTrue(rationale.no_direct_outcome)
            self.assertEqual(
                rationale.no_direct_outcome_rationale,
                "No Guide outcome names this mechanical step.",
            )
            self.assertEqual(rationale.claim_type, "source_stated")
            self.assertEqual(rationale.review_state, "source_stated")
            self.assertEqual(rationale.evidence["source_id"], "build-text-2")
            self.assertEqual(rationale.evidence["page"], 12)
            self.assertEqual(rationale.evidence["span"], "Place the motor on the hub.")

    def test_loads_declared_function_claim_referenced_by_rationale(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir), seed_with_rationale()))

            function_claim = registry.function_claim_by_id["fn:bag7:motor"]
            self.assertEqual(function_claim.occurrence_id, "occ:bag7:motor")
            self.assertEqual(function_claim.role, "actuator")
            self.assertEqual(function_claim.claim_type, "source_stated")
            self.assertEqual(
                registry.rationale_by_id["rat:bag7:motor"].function_claim_id,
                function_claim.claim_id,
            )


class StepSessionLinkTests(unittest.TestCase):
    def test_occurrence_inherits_session_through_its_step(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(
                write_seed(Path(temp_dir), seed_with_session_link())
            )

            self.assertEqual(len(registry.step_sessions), 1)
            link = registry.step_sessions[0]
            self.assertEqual(link.step_id, "book2:bag7:step:12")
            self.assertEqual(link.session_id, "session-5")
            self.assertEqual(link.review_state, "reviewed")
            self.assertEqual(link.evidence["source_id"], "guide")
            self.assertEqual(
                registry.session_ids_for_step("book2:bag7:step:12"), ("session-5",)
            )
            self.assertEqual(
                registry.session_ids_for_occurrence("occ:bag7:motor"), ("session-5",)
            )

    def test_session_use_is_not_stored_on_the_global_concept(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(
                write_seed(Path(temp_dir), seed_with_session_link())
            )

            self.assertNotIn("session", PartConcept.__dataclass_fields__)
            concept = registry.concept_by_id["part:motor:grey:unknown"]
            self.assertFalse(hasattr(concept, "session_ids"))


class UnresolvedConceptTests(unittest.TestCase):
    def test_rationale_survives_unresolved_concept_without_inferring_identity(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(
                write_seed(Path(temp_dir), seed_with_unresolved_concept_rationale())
            )

            occurrence = registry.occurrence_by_id["occ:bag7:unknown-arm"]
            self.assertIsNone(occurrence.concept_id)
            rationale = registry.rationale_by_id["rat:bag7:unknown-arm"]
            self.assertEqual(rationale.occurrence_id, occurrence.occurrence_id)
            self.assertEqual(rationale.outcome_ids, ("outcome:session-5:build",))
            self.assertFalse(rationale.no_direct_outcome)
            self.assertEqual(
                rationale.evidence["span"], "Attach the lift arm."
            )


class ValidationTests(unittest.TestCase):
    def load(self, seed: dict):
        with tempfile.TemporaryDirectory() as temp_dir:
            return load_vocabulary(write_seed(Path(temp_dir), seed))

    def test_rejects_duplicate_rationale_ids(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"].append(
            dict(seed["selection_rationales"][0])
        )

        with self.assertRaisesRegex(ValueError, "Duplicate rationale_id"):
            self.load(seed)

    def test_rejects_unknown_occurrence_reference(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["occurrence_id"] = "occ:missing"

        with self.assertRaisesRegex(ValueError, "unknown occurrence_id"):
            self.load(seed)

    def test_rejects_step_that_does_not_match_the_occurrence(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["step_id"] = "book2:bag7:step:99"

        with self.assertRaisesRegex(ValueError, "does not match occurrence"):
            self.load(seed)

    def test_rejects_rationale_without_evidence(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0].pop("evidence")

        with self.assertRaisesRegex(ValueError, "missing required evidence"):
            self.load(seed)

    def test_rejects_evidence_without_a_source_identifier(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["evidence"] = {"page": 12}

        with self.assertRaisesRegex(ValueError, "identify a source"):
            self.load(seed)

    def test_rejects_evidence_without_a_locator(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["evidence"] = {"source_id": "build-text-2"}

        with self.assertRaisesRegex(ValueError, "include a locator"):
            self.load(seed)

    def test_rejects_unsupported_claim_type(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["claim_type"] = "guess"

        with self.assertRaisesRegex(ValueError, "unsupported claim_type"):
            self.load(seed)

    def test_rejects_unsupported_review_state(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["review_state"] = "maybe"

        with self.assertRaisesRegex(ValueError, "unsupported review_state"):
            self.load(seed)

    def test_rejects_no_direct_outcome_with_outcome_ids(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["outcome_ids"] = ["outcome:x"]

        with self.assertRaisesRegex(ValueError, "also lists outcome_ids"):
            self.load(seed)

    def test_rejects_no_direct_outcome_without_rationale(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["no_direct_outcome_rationale"] = None

        with self.assertRaisesRegex(ValueError, "without no_direct_outcome_rationale"):
            self.load(seed)

    def test_rejects_missing_outcome_without_no_direct_outcome_flag(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["no_direct_outcome"] = False

        with self.assertRaisesRegex(ValueError, "must list outcome_ids"):
            self.load(seed)

    def test_rejects_duplicate_step_session_link(self) -> None:
        seed = seed_with_session_link()
        seed["step_sessions"].append(dict(seed["step_sessions"][0]))

        with self.assertRaisesRegex(ValueError, "Duplicate step-session link"):
            self.load(seed)

    def test_rejects_step_session_without_evidence(self) -> None:
        seed = seed_with_session_link()
        seed["step_sessions"][0].pop("evidence")

        with self.assertRaisesRegex(ValueError, "missing required evidence"):
            self.load(seed)

    def test_rejects_step_session_for_unknown_step(self) -> None:
        seed = seed_with_session_link()
        seed["step_sessions"][0]["step_id"] = "book2:bag7:step:99"

        with self.assertRaisesRegex(ValueError, "unknown step_id"):
            self.load(seed)

    def test_rejects_rationale_for_occurrence_without_a_step(self) -> None:
        seed = seed_with_rationale()
        seed["occurrences"][0]["step"] = None

        with self.assertRaisesRegex(ValueError, "occurrence has no step"):
            self.load(seed)

    def test_rejects_blank_basis_claim_id(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["basis_claim_ids"] = [""]

        with self.assertRaisesRegex(ValueError, "basis_claim_ids"):
            self.load(seed)

    def test_rejects_duplicate_outcome_ids(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["outcome_ids"] = ["outcome:x", "outcome:x"]
        seed["selection_rationales"][0]["no_direct_outcome"] = False
        seed["selection_rationales"][0]["no_direct_outcome_rationale"] = None

        with self.assertRaisesRegex(ValueError, "duplicate outcome_ids"):
            self.load(seed)

    def test_rejects_dangling_basis_claim_reference(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["basis_claim_ids"] = [
            "concept:missing:capability:drive"
        ]

        with self.assertRaisesRegex(ValueError, "unknown basis_claim_id"):
            self.load(seed)

    def test_rejects_dangling_function_claim_reference(self) -> None:
        seed = seed_with_rationale()
        seed["selection_rationales"][0]["function_claim_id"] = "fn:missing"

        with self.assertRaisesRegex(ValueError, "unknown function_claim_id"):
            self.load(seed)

    def test_rejects_function_claim_for_unknown_occurrence(self) -> None:
        seed = seed_with_rationale()
        seed["function_claims"][0]["occurrence_id"] = "occ:missing"

        with self.assertRaisesRegex(ValueError, "unknown occurrence_id"):
            self.load(seed)

    def test_rejects_function_claim_for_a_different_occurrence(self) -> None:
        seed = seed_with_rationale()
        other = dict(seed["occurrences"][0])
        other["occurrence_id"] = "occ:bag7:other"
        other["step"] = "book2:bag7:step:13"
        seed["occurrences"].append(other)
        seed["counts"]["occurrences"] = 2
        seed["function_claims"][0]["occurrence_id"] = "occ:bag7:other"
        seed["function_claims"][0]["step"] = "book2:bag7:step:13"

        with self.assertRaisesRegex(
            ValueError, "does not match rationale occurrence"
        ):
            self.load(seed)

    def test_rejects_rationale_count_mismatch(self) -> None:
        seed = seed_with_rationale()
        seed["counts"]["selection_rationales"] = 2

        with self.assertRaisesRegex(ValueError, "counts.selection_rationales"):
            self.load(seed)

    def test_rejects_function_claim_count_mismatch(self) -> None:
        seed = seed_with_rationale()
        seed["counts"]["function_claims"] = 2

        with self.assertRaisesRegex(ValueError, "counts.function_claims"):
            self.load(seed)

    def test_rejects_step_session_count_mismatch(self) -> None:
        seed = seed_with_session_link()
        seed["counts"]["step_sessions"] = 2

        with self.assertRaisesRegex(ValueError, "counts.step_sessions"):
            self.load(seed)


class WriteRegistryTests(unittest.TestCase):
    def test_writes_rationales_and_step_sessions_deterministically(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            seed_path = write_seed(root, seed_with_session_link())
            seed_before = seed_path.read_bytes()
            registry = load_vocabulary(seed_path)
            output_path = root / "registry.json"

            write_registry(registry, output_path)
            first = output_path.read_bytes()
            write_registry(registry, output_path)

            self.assertEqual(first, output_path.read_bytes())
            self.assertEqual(seed_path.read_bytes(), seed_before)
            payload = json.loads(first)
            self.assertEqual(
                payload["selection_rationales"][0]["rationale_id"],
                "rat:bag7:motor",
            )
            self.assertEqual(payload["step_sessions"][0]["session_id"], "session-5")
            self.assertEqual(
                payload["function_claims"][0]["claim_id"], "fn:bag7:motor"
            )
            self.assertEqual(payload["counts"]["function_claims"], 1)
            self.assertEqual(payload["counts"]["selection_rationales"], 1)
            self.assertEqual(payload["counts"]["step_sessions"], 1)


class ExplainPartSelectionTests(unittest.TestCase):
    def load(self, seed: dict):
        with tempfile.TemporaryDirectory() as temp_dir:
            return load_vocabulary(write_seed(Path(temp_dir), seed))

    def test_returns_source_stated_rationale_with_evidence_and_inherited_session(
        self,
    ) -> None:
        registry = self.load(seed_with_session_link())

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(explanation.state, "supported")
        self.assertEqual(explanation.occurrence_id, "occ:bag7:motor")
        self.assertEqual(explanation.step_id, "book2:bag7:step:12")
        self.assertEqual(explanation.concept_id, "part:motor:grey:unknown")
        self.assertEqual(explanation.session_ids, ("session-5",))
        self.assertEqual(explanation.suppressed, ())
        self.assertEqual(len(explanation.rationales), 1)
        rationale = explanation.rationales[0]
        self.assertEqual(rationale.rationale_id, "rat:bag7:motor")
        self.assertEqual(rationale.goal, "power the lift")
        self.assertEqual(
            rationale.rationale_text,
            "The motor is chosen because it drives the gear train.",
        )
        self.assertEqual(
            rationale.basis_claim_ids,
            ("concept:part:motor:grey:unknown:capability:drive",),
        )
        self.assertEqual(rationale.evidence["source_id"], "build-text-2")
        self.assertEqual(rationale.evidence["page"], 12)
        self.assertEqual(rationale.evidence["span"], "Place the motor on the hub.")

    def test_returns_reviewed_rationale(self) -> None:
        registry = self.load(seed_with_rationale_claim("reviewed", "reviewed"))

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(explanation.state, "supported")
        self.assertEqual(len(explanation.rationales), 1)
        self.assertEqual(explanation.rationales[0].review_state, "reviewed")

    def test_suppresses_derived_rationale_that_is_not_reviewed(self) -> None:
        registry = self.load(seed_with_rationale_claim("derived", "needs_review"))

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(explanation.state, "needs_review")
        self.assertEqual(explanation.rationales, ())
        self.assertEqual(len(explanation.suppressed), 1)
        self.assertEqual(explanation.suppressed[0].kind, "rationale")
        self.assertEqual(explanation.suppressed[0].claim_id, "rat:bag7:motor")
        self.assertIn("derived", explanation.suppressed[0].reason)

    def test_suppresses_needs_review_rationale(self) -> None:
        registry = self.load(seed_with_rationale_claim("source_stated", "needs_review"))

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(explanation.state, "needs_review")
        self.assertEqual(explanation.rationales, ())
        self.assertEqual(explanation.suppressed[0].review_state, "needs_review")

    def test_suppresses_unknown_review_state_rationale(self) -> None:
        registry = self.load(seed_with_rationale_claim("source_stated", "unknown"))

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(explanation.state, "needs_review")
        self.assertEqual(explanation.rationales, ())
        self.assertEqual(explanation.suppressed[0].review_state, "unknown")

    def test_suppresses_unverified_rationale(self) -> None:
        registry = self.load(seed_with_rationale_claim("unverified", "source_stated"))

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(explanation.rationales, ())
        self.assertEqual(explanation.suppressed[0].claim_type, "unverified")

    def test_returns_unknown_without_inventing_a_reason_from_capability(self) -> None:
        registry = self.load(base_seed("0.3"))

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(explanation.state, "unknown")
        self.assertEqual(explanation.rationales, ())
        self.assertEqual(explanation.suppressed, ())

    def test_inherits_session_even_when_no_rationale_is_recorded(self) -> None:
        registry = self.load(seed_with_session_only())

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(explanation.state, "unknown")
        self.assertEqual(explanation.rationales, ())
        self.assertEqual(explanation.session_ids, ("session-5",))

    def test_keeps_rationale_when_global_concept_is_unresolved(self) -> None:
        registry = self.load(seed_with_unresolved_concept_rationale())

        explanation = explain_part_selection(registry, "occ:bag7:unknown-arm")

        self.assertEqual(explanation.state, "supported")
        self.assertIsNone(explanation.concept_id)
        self.assertEqual(len(explanation.rationales), 1)
        self.assertEqual(
            explanation.rationales[0].rationale_text,
            "The lift arm reaches the platform.",
        )

    def test_returns_multiple_rationales_separately(self) -> None:
        registry = self.load(seed_with_two_rationales())

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(
            [rationale.rationale_id for rationale in explanation.rationales],
            ["rat:bag7:motor", "rat:bag7:motor:second"],
        )

    def test_preserves_explicit_no_direct_outcome_state(self) -> None:
        registry = self.load(seed_with_session_link())

        rationale = explain_part_selection(registry, "occ:bag7:motor").rationales[0]

        self.assertTrue(rationale.no_direct_outcome)
        self.assertEqual(rationale.outcome_ids, ())
        self.assertEqual(
            rationale.no_direct_outcome_rationale,
            "No Guide outcome names this mechanical step.",
        )

    def test_returns_approved_function_claim_distinct_from_rationale(self) -> None:
        registry = self.load(seed_with_session_link())

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(len(explanation.function_claims), 1)
        self.assertEqual(explanation.function_claims[0].claim_id, "fn:bag7:motor")
        self.assertEqual(explanation.function_claims[0].role, "actuator")
        self.assertNotEqual(
            explanation.function_claims[0].role,
            explanation.rationales[0].rationale_text,
        )

    def test_suppresses_unreviewed_function_claim(self) -> None:
        seed = seed_with_session_link()
        seed["function_claims"][0]["review_state"] = "needs_review"
        registry = self.load(seed)

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(explanation.state, "supported")
        self.assertEqual(explanation.function_claims, ())
        self.assertTrue(
            any(item.kind == "function_claim" for item in explanation.suppressed)
        )

    def test_suppresses_unapproved_session_link(self) -> None:
        seed = seed_with_session_link()
        seed["step_sessions"][0]["review_state"] = "needs_review"
        registry = self.load(seed)

        explanation = explain_part_selection(registry, "occ:bag7:motor")

        self.assertEqual(explanation.session_ids, ())
        self.assertTrue(
            any(item.kind == "step_session" for item in explanation.suppressed)
        )

    def test_raises_for_unknown_occurrence(self) -> None:
        registry = self.load(seed_with_session_link())

        with self.assertRaisesRegex(KeyError, "Unknown occurrence_id"):
            explain_part_selection(registry, "occ:missing")


if __name__ == "__main__":
    unittest.main()
