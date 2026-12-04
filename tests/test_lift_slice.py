from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.vocabulary.lift_answer import answer_lift_question  # noqa: E402
from bioglow.vocabulary.lift_slice import (  # noqa: E402
    load_lift_slice,
    trace_lift_chain,
    write_lift_slice,
)

FIXTURE = REPO_ROOT / "tests/fixtures/lift_mechanism_slice.json"


class LoadLiftSliceTests(unittest.TestCase):
    def test_loads_fixture_with_concepts_occurrences_chain_and_rules(self) -> None:
        lift = load_lift_slice(FIXTURE)

        self.assertEqual(lift.slice_id, "bk2-lift-semantics")
        self.assertEqual(len(lift.concepts), 9)
        self.assertEqual(len(lift.occurrences), 13)
        self.assertEqual(len(lift.causal_chain), 8)
        self.assertEqual(len(lift.rules), 9)
        self.assertEqual(len(lift.golden_cases), 12)
        self.assertEqual(
            lift.concept_by_id["part:gear"].definition,
            "a disc with teeth (or a worm gear); gears on axles transmit or transform rotation",
        )
        self.assertEqual(
            lift.occurrence_by_id["occ:bk2:lift:step13:tan-20t"].attributes[
                "tooth_count"
            ],
            20,
        )
        self.assertEqual(lift.causal_chain[0].relation, "controls")
        self.assertEqual(lift.causal_chain[0].from_ref, "part:hub")
        self.assertEqual(lift.rule_by_id["AFF-GEAR-01"].review_state, "reviewed")


class TraceLiftChainTests(unittest.TestCase):
    def test_traces_main_mechanical_chain_from_hub_with_step_citations(self) -> None:
        lift = load_lift_slice(FIXTURE)

        chain = trace_lift_chain(lift)

        self.assertEqual(
            [edge.relation for edge in chain],
            [
                "controls",
                "spins",
                "meshes_with",
                "shares_axle_with",
                "engages",
                "slides",
                "lifts",
            ],
        )
        self.assertEqual(
            [edge.step for edge in chain],
            ["31", "12.2", "13.4", "13.2/13.3", "15", "22", "30"],
        )
        self.assertEqual(chain[0].from_ref, "part:hub")
        self.assertEqual(chain[-1].to_ref, "subassembly:platform")


class AnswerLiftQuestionTests(unittest.TestCase):
    def test_all_twelve_golden_cases_match_the_answer_contract(self) -> None:
        lift = load_lift_slice(FIXTURE)

        for case in lift.golden_cases:
            with self.subTest(case=case.id, question=case.question):
                answer = answer_lift_question(lift, case.question)
                self.assertEqual(set(answer.layers), set(case.layers))
                self.assertTrue(
                    set(case.claim_types).issubset(
                        {claim.claim_type for claim in answer.claims}
                    )
                )
                for citation in case.must_cite:
                    self.assertTrue(
                        any(citation in item for item in answer.citations),
                        f"missing citation {citation!r}; got {answer.citations!r}",
                    )
                if case.must_label_extra:
                    self.assertEqual(answer.label, "Extra idea")
                if case.must_refuse:
                    self.assertTrue(answer.refused)
                for forbidden in case.must_not:
                    self.assertNotIn(forbidden.lower(), answer.text.lower())

    def test_answers_are_deterministic(self) -> None:
        lift = load_lift_slice(FIXTURE)
        question = "Why is the tan gear there?"
        self.assertEqual(
            answer_lift_question(lift, question),
            answer_lift_question(lift, question),
        )

    def test_unreviewed_rule_suppresses_capability_answer(self) -> None:
        data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        for rule in data["rules"]:
            if rule["rule_id"] == "AFF-GEAR-01":
                rule["review_state"] = "needs_review"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "lift.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            lift = load_lift_slice(path)

            answer = answer_lift_question(lift, "What does a gear do?")

            self.assertTrue(answer.refused)
            self.assertNotIn("affordance", answer.layers)


class WriteLiftSliceTests(unittest.TestCase):
    def test_writes_deterministic_canonical_fixture_without_mutating_source(self) -> None:
        lift = load_lift_slice(FIXTURE)
        before = FIXTURE.read_bytes()

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "lift.json"
            write_lift_slice(lift, output_path)
            first = output_path.read_bytes()
            write_lift_slice(lift, output_path)
            second = output_path.read_bytes()

            self.assertEqual(first, second)
            self.assertEqual(FIXTURE.read_bytes(), before)
            payload = json.loads(first)
            self.assertEqual(payload["schema_version"], "1.0")
            self.assertEqual(payload["slice_id"], "bk2-lift-semantics")
            self.assertEqual(payload["counts"]["concepts"], 9)
            self.assertEqual(payload["counts"]["occurrences"], 13)
            self.assertEqual(payload["counts"]["causal_chain"], 8)
            self.assertEqual(payload["counts"]["rules"], 9)
            self.assertEqual(payload["counts"]["golden_cases"], 12)


if __name__ == "__main__":
    unittest.main()
