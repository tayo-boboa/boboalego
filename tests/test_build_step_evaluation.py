from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.evaluation.build_step_qa import (  # noqa: E402
    evaluate_build_step_qa,
    run_cli,
    score_build_step_qa,
)
from bioglow.ingest.step_records import BUILD_RECORD_SCHEMA_VERSION  # noqa: E402


def write_complete_gate_fixture(root: Path, *, detected_step: int) -> tuple[Path, Path]:
    data_dir = root / "data"
    text_path = "Session Material/build-text-1.pdf"
    visual_path = "Session Material/build-visual-1.pdf"
    text_hash = "text-sha"
    visual_hash = "visual-sha"
    data_dir.mkdir(parents=True)
    (data_dir / "manifest.json").write_text(
        json.dumps(
            {
                "files": [
                    {"path": text_path, "sha256": text_hash, "kind": "pdf"},
                    {"path": visual_path, "sha256": visual_hash, "kind": "pdf_scanned"},
                ]
            }
        ),
        encoding="utf-8",
    )

    text_record_id = "build-text-1#p001-step01"
    visual_record_id = "build-visual-1#p001-step01"
    text_evidence = {
        "source_path": text_path,
        "source_hash": text_hash,
        "page": 1,
        "text_span": "Place a green 1x2 brick on the red 1x1 brick.",
        "bbox": None,
    }
    data = root / "data" / "raw"
    text_dir = data / "build-text-1"
    visual_dir = data / "build-visual-1"
    text_dir.mkdir(parents=True)
    visual_dir.mkdir(parents=True)
    (text_dir / "steps.json").write_text(
        json.dumps(
            [
                {
                    "doc_id": "build-text-1",
                    "record_id": text_record_id,
                    "schema_version": BUILD_RECORD_SCHEMA_VERSION,
                    "source_path": text_path,
                    "source_hash": text_hash,
                    "page": 1,
                    "step": 1,
                    "book": 1,
                    "bag": 1,
                    "parts": [
                        {
                            "concept_id": "part:brick",
                            "wording": "red 1x1 brick",
                            "colour": "red",
                            "shape": "1x1",
                            "count": None,
                            "evidence": {
                                **text_evidence,
                                "text_span": "the red 1x1 brick",
                            },
                        },
                        {
                            "concept_id": "part:brick",
                            "wording": "green 1x2 brick",
                            "colour": "green",
                            "shape": "1x2",
                            "count": 1,
                            "evidence": text_evidence,
                        },
                    ],
                    "actions": [
                        {
                            "verb": "Place",
                            "object_ref": "green 1x2 brick",
                            "evidence": text_evidence,
                        }
                    ],
                    "relations": [
                        {
                            "predicate": "on",
                            "subject": "green 1x2 brick",
                            "object": "red 1x1 brick",
                            "review": "source_stated",
                            "evidence": text_evidence,
                        }
                    ],
                }
            ]
        ),
        encoding="utf-8",
    )
    (visual_dir / "steps.json").write_text(
        json.dumps(
            [
                {
                    "doc_id": "build-visual-1",
                    "record_id": visual_record_id,
                    "schema_version": BUILD_RECORD_SCHEMA_VERSION,
                    "source_path": visual_path,
                    "source_hash": visual_hash,
                    "page": 1,
                    "step": detected_step,
                    "bbox": [1.0, 1.0, 50.0, 50.0],
                    "crop_path": "data/media/build/build-visual-1/crop.png",
                }
            ]
        ),
        encoding="utf-8",
    )
    (visual_dir / "page-1.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "doc_id": "build-visual-1",
                "page": 1,
                "source_path": visual_path,
                "blocks": [
                    {
                        "text": "1×",
                        "bbox": [10.0, 10.0, 20.0, 20.0],
                        "spans": [
                            {"text": "1×", "bbox": [10.0, 10.0, 20.0, 20.0]}
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (visual_dir / "page-1.png").write_bytes(b"page")
    crop = root / "data" / "media" / "build" / "build-visual-1" / "crop.png"
    crop.parent.mkdir(parents=True)
    crop.write_bytes(b"crop")

    fixture_path = root / "tests" / "eval" / "fixture.json"
    fixture_path.parent.mkdir(parents=True)
    fixture_path.write_text(
        json.dumps(
            {
                "sample_id": "complete-sample",
                "status": "self_adjudicated",
                "sources": {
                    "build-text-1": {"path": text_path, "sha256": text_hash},
                    "build-visual-1": {"path": visual_path, "sha256": visual_hash},
                },
                "cases": [
                    {
                        "case_id": "book-1-page-1-step-1",
                        "annotation_status": "self_adjudicated",
                        "source_locators": {
                            "text": {
                                "doc_id": "build-text-1",
                                "record_ids": [text_record_id],
                            },
                            "visual": {
                                "doc_id": "build-visual-1",
                                "page": 1,
                                "page_image": "data/raw/build-visual-1/page-1.png",
                                "focal_bbox": [0.0, 0.0, 100.0, 100.0],
                            },
                        },
                        "expected": {
                            "visual_step_markers": {"values": [1]},
                            "visual_ocr_transcription": {"text": "1x"},
                            "text_record_metadata": {"book": 1, "bag": 1},
                            "facts": {
                                "parts": [
                                    {
                                        "occurrence_id": "anchor-01",
                                        "concept_id": "part:brick",
                                        "source_phrase": "red 1x1 brick",
                                        "colour": "red",
                                        "dimensions": "1x1",
                                        "count": {"status": "unknown", "value": None},
                                        "role": "anchor",
                                        "evidence": {
                                            "doc_id": "build-text-1",
                                            "page": 1,
                                            "text_span": "the red 1x1 brick",
                                        },
                                    },
                                    {
                                        "occurrence_id": "part-01",
                                        "concept_id": "part:brick",
                                        "source_phrase": "green 1x2 brick",
                                        "colour": "green",
                                        "dimensions": "1x2",
                                        "count": {"status": "known", "value": 1},
                                        "role": "new",
                                        "evidence": {
                                            "doc_id": "build-text-1",
                                            "page": 1,
                                            "text_span": text_evidence["text_span"],
                                        },
                                    },
                                ],
                                "counts": [
                                    {
                                        "part_occurrence_id": "part-01",
                                        "status": "known",
                                        "value": 1,
                                        "evidence": {
                                            "doc_id": "build-text-1",
                                            "page": 1,
                                            "text_span": text_evidence["text_span"],
                                        },
                                    }
                                ],
                                "actions": [
                                    {
                                        "verb": "place",
                                        "object_ref": "part-01",
                                        "evidence": {
                                            "doc_id": "build-text-1",
                                            "page": 1,
                                            "text_span": text_evidence["text_span"],
                                        },
                                    }
                                ],
                                "relations": [
                                    {
                                        "predicate": "on",
                                        "subject_ref": "part-01",
                                        "object_ref": "anchor-01",
                                        "evidence": {
                                            "doc_id": "build-text-1",
                                            "page": 1,
                                            "text_span": text_evidence["text_span"],
                                        },
                                    }
                                ],
                            },
                        },
                        "adjudication_log": [],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return fixture_path, data_dir


class BuildStepQAScoringTests(unittest.TestCase):
    def test_step_marker_scores_are_exact_and_limited_to_sample_pages(self) -> None:
        gold = {
            "cases": [
                {
                    "case_id": "book-1-page-4",
                    "source_locators": {
                        "visual": {"doc_id": "build-visual-1", "page": 4}
                    },
                    "expected": {
                        "visual_step_markers": {"values": [2]},
                    },
                },
                {
                    "case_id": "book-2-page-39",
                    "source_locators": {
                        "visual": {"doc_id": "build-visual-2", "page": 39}
                    },
                    "expected": {
                        "visual_step_markers": {"values": [4, 5]},
                    },
                },
            ]
        }
        detected = {
            "build-visual-1": [
                {"doc_id": "build-visual-1", "page": 4, "step": 2},
                {"doc_id": "build-visual-1", "page": 4, "step": 9},
                {"doc_id": "build-visual-1", "page": 4, "step": None},
                {"doc_id": "build-visual-1", "page": 99, "step": 6},
            ],
            "build-visual-2": [
                {"doc_id": "build-visual-2", "page": 39, "step": 4},
                {"doc_id": "build-visual-2", "page": 39, "step": None},
            ],
        }

        report = score_build_step_qa(gold, detected)

        self.assertEqual(
            report["metrics"]["step_detection"],
            {
                "tp": 2,
                "fp": 1,
                "fn": 1,
                "precision": 2 / 3,
                "recall": 2 / 3,
            },
        )

    def test_visual_step_text_uses_focal_spans_and_normalizes_multiplication_sign(self) -> None:
        gold = {
            "cases": [
                {
                    "case_id": "book-1-page-12",
                    "source_locators": {
                        "visual": {
                            "doc_id": "build-visual-1",
                            "page": 12,
                            "focal_bbox": [0.0, 0.0, 100.0, 100.0],
                        }
                    },
                    "expected": {
                        "visual_step_markers": {"values": [10]},
                        "visual_ocr_transcription": {"text": "2x 1x"},
                    },
                }
            ]
        }
        detected = {
            "build-visual-1": [
                {"doc_id": "build-visual-1", "page": 12, "step": 10},
            ]
        }
        ocr_pages = {
            "build-visual-1": [
                {
                    "page": 12,
                    "blocks": [
                        {
                            "spans": [
                                {"text": "2×", "bbox": [10.0, 10.0, 20.0, 20.0]},
                                {"text": "10", "bbox": [22.0, 10.0, 28.0, 20.0]},
                                {"text": "1X", "bbox": [30.0, 10.0, 40.0, 20.0]},
                                {"text": "footer", "bbox": [10.0, 110.0, 40.0, 120.0]},
                            ]
                        }
                    ],
                }
            ]
        }

        report = score_build_step_qa(gold, detected, ocr_pages=ocr_pages)

        self.assertEqual(
            report["metrics"]["step_text_accuracy"],
            {
                "reference_words": 2,
                "errors": 0,
                "wer": 0.0,
                "word_accuracy": 1.0,
            },
        )

    def test_new_part_identity_ignores_count_and_excludes_source_matched_anchors(self) -> None:
        gold = {
            "cases": [
                {
                    "case_id": "book-1-step-2",
                    "source_locators": {
                        "text": {
                            "doc_id": "build-text-1",
                            "record_ids": ["build-text-1#p002-step02"],
                        },
                        "visual": {"doc_id": "build-visual-1", "page": 4},
                    },
                    "expected": {
                        "visual_step_markers": {"values": [2]},
                        "visual_ocr_transcription": {"text": ""},
                        "facts": {
                            "parts": [
                                {
                                    "occurrence_id": "anchor-01",
                                    "concept_id": "part:brick",
                                    "source_phrase": "red 2x2 brick",
                                    "colour": "red",
                                    "dimensions": "2x2",
                                    "role": "anchor",
                                    "evidence": {
                                        "text_span": "previous red 2x2 brick",
                                    },
                                },
                                {
                                    "occurrence_id": "part-01",
                                    "concept_id": "part:brick",
                                    "source_phrase": "green 1x2 brick",
                                    "colour": "green",
                                    "dimensions": "1x2",
                                    "count": {"status": "known", "value": 1},
                                    "role": "new",
                                    "evidence": {
                                        "text_span": "Place a green 1x2 brick.",
                                    },
                                },
                            ],
                            "counts": [],
                            "actions": [],
                            "relations": [],
                        },
                    },
                }
            ]
        }
        detected = {
            "build-text-1": [
                {
                    "doc_id": "build-text-1",
                    "record_id": "build-text-1#p002-step02",
                    "page": 2,
                    "parts": [
                        {
                            "concept_id": "part:brick",
                            "wording": "previous red 2x2 brick",
                            "colour": "blue",
                            "shape": "2x2",
                            "count": 1,
                            "evidence": {"text_span": "previous red 2x2 brick"},
                        },
                        {
                            "concept_id": "part:brick",
                            "wording": "green 1x2 brick",
                            "colour": "green",
                            "shape": "1x2",
                            "count": 3,
                            "evidence": {"text_span": "Place a green 1x2 brick."},
                        },
                        {
                            "concept_id": "part:tile",
                            "wording": "blue 1x1 tile",
                            "colour": "blue",
                            "shape": "1x1",
                            "count": 1,
                            "evidence": {"text_span": "Place a blue 1x1 tile."},
                        },
                    ],
                }
            ],
            "build-visual-1": [
                {"doc_id": "build-visual-1", "page": 4, "step": 2},
            ],
        }

        report = score_build_step_qa(gold, detected)

        self.assertEqual(
            report["metrics"]["new_parts"],
            {
                "tp": 1,
                "fp": 1,
                "fn": 0,
                "precision": 0.5,
                "recall": 1.0,
            },
        )

    def test_count_mismatch_is_scored_separately_and_anchors_are_excluded(self) -> None:
        gold = {
            "cases": [
                {
                    "case_id": "book-1-step-2",
                    "source_locators": {
                        "text": {
                            "doc_id": "build-text-1",
                            "record_ids": ["build-text-1#p002-step02"],
                        },
                        "visual": {"doc_id": "build-visual-1", "page": 4},
                    },
                    "expected": {
                        "visual_step_markers": {"values": [2]},
                        "facts": {
                            "parts": [
                                {
                                    "occurrence_id": "anchor-01",
                                    "concept_id": "part:brick",
                                    "source_phrase": "red 2x2 brick",
                                    "colour": "red",
                                    "dimensions": "2x2",
                                    "role": "anchor",
                                    "evidence": {"text_span": "previous red brick"},
                                },
                                {
                                    "occurrence_id": "part-01",
                                    "concept_id": "part:brick",
                                    "source_phrase": "green 1x2 brick",
                                    "colour": "green",
                                    "dimensions": "1x2",
                                    "count": {"status": "known", "value": 1},
                                    "role": "new",
                                    "evidence": {"text_span": "Place a green 1x2 brick."},
                                },
                            ],
                            "counts": [
                                {
                                    "part_occurrence_id": "part-01",
                                    "status": "known",
                                    "value": 1,
                                    "evidence": {"text_span": "Place a green 1x2 brick."},
                                }
                            ],
                        },
                    },
                }
            ]
        }
        detected = {
            "build-text-1": [
                {
                    "doc_id": "build-text-1",
                    "record_id": "build-text-1#p002-step02",
                    "parts": [
                        {
                            "concept_id": "part:brick",
                            "wording": "previous red 2x2 brick",
                            "colour": "blue",
                            "shape": "2x2",
                            "count": 1,
                            "evidence": {"text_span": "previous red brick"},
                        },
                        {
                            "concept_id": "part:brick",
                            "wording": "green 1x2 brick",
                            "colour": "green",
                            "shape": "1x2",
                            "count": 3,
                            "evidence": {"text_span": "Place a green 1x2 brick."},
                        },
                    ],
                }
            ],
            "build-visual-1": [
                {"doc_id": "build-visual-1", "page": 4, "step": 2},
            ],
        }

        report = score_build_step_qa(gold, detected)

        self.assertEqual(
            report["metrics"]["counts"],
            {
                "tp": 0,
                "fp": 1,
                "fn": 1,
                "precision": 0.0,
                "recall": 0.0,
            },
        )

    def test_count_occurrences_do_not_cross_match_overlapping_neighbor_spans(self) -> None:
        gold = {
            "cases": [
                {
                    "case_id": "overlapping-substeps",
                    "source_locators": {
                        "text": {
                            "doc_id": "build-text-1",
                            "record_ids": ["step-a", "step-b"],
                        },
                        "visual": {"doc_id": "build-visual-1", "page": 4},
                    },
                    "expected": {
                        "visual_step_markers": {"values": [2]},
                        "facts": {
                            "parts": [
                                {
                                    "occurrence_id": "part-a",
                                    "concept_id": "part:tile",
                                    "source_phrase": "green tile",
                                    "colour": "green",
                                    "dimensions": "1x1",
                                    "role": "new",
                                    "evidence": {
                                        "record_id": "step-a",
                                        "text_span": "Place a green tile. Place a green tile.",
                                    },
                                },
                                {
                                    "occurrence_id": "part-b",
                                    "concept_id": "part:tile",
                                    "source_phrase": "green tile",
                                    "colour": "green",
                                    "dimensions": "1x1",
                                    "role": "new",
                                    "evidence": {
                                        "record_id": "step-b",
                                        "text_span": "Place a green tile.",
                                    },
                                },
                            ],
                            "counts": [
                                {
                                    "part_occurrence_id": "part-a",
                                    "status": "known",
                                    "value": 1,
                                },
                                {
                                    "part_occurrence_id": "part-b",
                                    "status": "known",
                                    "value": 1,
                                },
                            ],
                        },
                    },
                }
            ]
        }
        detected = {
            "build-text-1": [
                {
                    "doc_id": "build-text-1",
                    "record_id": "step-a",
                    "parts": [
                        {
                            "concept_id": "part:tile",
                            "colour": "green",
                            "shape": "1x1",
                            "count": 1,
                            "evidence": {"text_span": "Place a green tile."},
                        }
                    ],
                },
                {
                    "doc_id": "build-text-1",
                    "record_id": "step-b",
                    "parts": [
                        {
                            "concept_id": "part:tile",
                            "colour": "green",
                            "shape": "1x1",
                            "count": 1,
                            "evidence": {"text_span": "Place a green tile."},
                        }
                    ],
                },
            ],
            "build-visual-1": [
                {"doc_id": "build-visual-1", "page": 4, "step": 2},
            ],
        }

        report = score_build_step_qa(gold, detected)

        self.assertEqual(
            report["metrics"]["counts"],
            {
                "tp": 2,
                "fp": 0,
                "fn": 0,
                "precision": 1.0,
                "recall": 1.0,
            },
        )

    def test_action_scores_match_exact_verb_object_and_source_occurrence(self) -> None:
        action_span = "Place a green 1x2 brick with two side studs on the tree."
        gold = {
            "cases": [
                {
                    "case_id": "book-1-step-2",
                    "source_locators": {
                        "text": {
                            "doc_id": "build-text-1",
                            "record_ids": ["build-text-1#p002-step02"],
                        },
                        "visual": {"doc_id": "build-visual-1", "page": 4},
                    },
                    "expected": {
                        "visual_step_markers": {"values": [2]},
                        "facts": {
                            "parts": [
                                {
                                    "occurrence_id": "part-01",
                                    "concept_id": "part:brick",
                                    "source_phrase": "green 1x2 brick with two side studs",
                                    "colour": "green",
                                    "dimensions": "1x2",
                                    "role": "new",
                                    "evidence": {"text_span": action_span},
                                }
                            ],
                            "counts": [],
                            "actions": [
                                {
                                    "verb": "place",
                                    "object_ref": "part-01",
                                    "evidence": {"text_span": action_span},
                                }
                            ],
                            "relations": [],
                        },
                    },
                }
            ]
        }
        detected = {
            "build-text-1": [
                {
                    "doc_id": "build-text-1",
                    "record_id": "build-text-1#p002-step02",
                    "page": 2,
                    "parts": [
                        {
                            "concept_id": "part:brick",
                            "wording": "green 1x2 brick",
                            "colour": "green",
                            "shape": "1x2",
                            "evidence": {"text_span": action_span},
                        }
                    ],
                    "actions": [
                        {
                            "verb": "Place",
                            "object_ref": "green 1x2 brick",
                            "evidence": {"text_span": action_span},
                        },
                        {
                            "verb": "Rotate",
                            "object_ref": "tree",
                            "evidence": {"text_span": "Rotate the tree."},
                        },
                    ],
                }
            ],
            "build-visual-1": [
                {"doc_id": "build-visual-1", "page": 4, "step": 2},
            ],
        }

        report = score_build_step_qa(gold, detected)

        self.assertEqual(
            report["metrics"]["actions"],
            {
                "tp": 1,
                "fp": 1,
                "fn": 0,
                "precision": 0.5,
                "recall": 1.0,
            },
        )

    def test_relation_scores_match_predicate_endpoints_and_source_occurrence(self) -> None:
        relation_span = "Place a green brick to the left of the red brick."
        gold = {
            "cases": [
                {
                    "case_id": "book-1-step-2",
                    "source_locators": {
                        "text": {
                            "doc_id": "build-text-1",
                            "record_ids": ["build-text-1#p002-step02"],
                        },
                        "visual": {"doc_id": "build-visual-1", "page": 4},
                    },
                    "expected": {
                        "visual_step_markers": {"values": [2]},
                        "facts": {
                            "parts": [
                                {
                                    "occurrence_id": "anchor-01",
                                    "concept_id": "part:brick",
                                    "source_phrase": "red brick",
                                    "colour": "red",
                                    "dimensions": "2x2",
                                    "role": "anchor",
                                    "evidence": {"text_span": "red brick"},
                                },
                                {
                                    "occurrence_id": "part-01",
                                    "concept_id": "part:brick",
                                    "source_phrase": "green brick",
                                    "colour": "green",
                                    "dimensions": "1x2",
                                    "role": "new",
                                    "evidence": {"text_span": "green brick"},
                                },
                            ],
                            "counts": [],
                            "actions": [],
                            "relations": [
                                {
                                    "predicate": "to the left of",
                                    "subject_ref": "part-01",
                                    "object_ref": "anchor-01",
                                    "evidence": {"text_span": relation_span},
                                }
                            ],
                        },
                    },
                }
            ]
        }
        detected = {
            "build-text-1": [
                {
                    "doc_id": "build-text-1",
                    "record_id": "build-text-1#p002-step02",
                    "relations": [
                        {
                            "predicate": "to the left of",
                            "subject": "green brick",
                            "object": "red brick",
                            "evidence": {"text_span": relation_span},
                        },
                        {
                            "predicate": "on top of",
                            "subject": "green brick",
                            "object": "red brick",
                            "evidence": {
                                "text_span": "Place a green brick on top of the red brick."
                            },
                        },
                    ],
                }
            ],
            "build-visual-1": [
                {"doc_id": "build-visual-1", "page": 4, "step": 2},
            ],
        }

        report = score_build_step_qa(gold, detected)

        self.assertEqual(
            report["metrics"]["relations"],
            {
                "tp": 1,
                "fp": 1,
                "fn": 0,
                "precision": 0.5,
                "recall": 1.0,
            },
        )

    def test_relation_endpoint_can_omit_colour_when_dimensions_are_unique(self) -> None:
        span = "Place the brown brick on the left 1x2 inverted half arch."
        gold = {
            "cases": [
                {
                    "case_id": "unambiguous-anchor",
                    "source_locators": {
                        "text": {
                            "doc_id": "build-text-1",
                            "record_ids": ["build-text-1#p004-step18"],
                        },
                        "visual": {"doc_id": "build-visual-1", "page": 20},
                    },
                    "expected": {
                        "visual_step_markers": {"values": [18]},
                        "facts": {
                            "parts": [
                                {
                                    "occurrence_id": "anchor-01",
                                    "concept_id": "part:inverted-half-arch",
                                    "source_phrase": "tan 1x2 inverted half arch",
                                    "colour": "tan",
                                    "dimensions": "1x2",
                                    "role": "anchor",
                                    "evidence": {"text_span": "left 1x2 inverted half arch"},
                                },
                                {
                                    "occurrence_id": "part-01",
                                    "concept_id": "part:brick",
                                    "source_phrase": "brown brick",
                                    "colour": "brown",
                                    "dimensions": "2x2",
                                    "role": "new",
                                    "evidence": {"text_span": "Place the brown brick"},
                                },
                            ],
                            "counts": [],
                            "actions": [],
                            "relations": [
                                {
                                    "predicate": "on",
                                    "subject_ref": "part-01",
                                    "object_ref": "anchor-01",
                                    "evidence": {"text_span": span},
                                }
                            ],
                        },
                    },
                }
            ]
        }
        detected = {
            "build-text-1": [
                {
                    "doc_id": "build-text-1",
                    "record_id": "build-text-1#p004-step18",
                    "relations": [
                        {
                            "predicate": "on",
                            "subject": "brown brick",
                            "object": "1x2 inverted half arch",
                            "evidence": {"text_span": span},
                        }
                    ],
                }
            ],
            "build-visual-1": [
                {"doc_id": "build-visual-1", "page": 20, "step": 18},
            ],
        }

        report = score_build_step_qa(gold, detected)

        self.assertEqual(
            report["metrics"]["relations"],
            {
                "tp": 1,
                "fp": 0,
                "fn": 0,
                "precision": 1.0,
                "recall": 1.0,
            },
        )

    def test_centered_axes_are_exact_and_uses_part_links_are_diagnostic_only(self) -> None:
        span = "Place a green brick centered vertically on the red brick."
        gold = {
            "cases": [
                {
                    "case_id": "centered-step",
                    "source_locators": {
                        "text": {
                            "doc_id": "build-text-1",
                            "record_ids": ["text-record"],
                        },
                        "visual": {"doc_id": "build-visual-1", "page": 1},
                    },
                    "expected": {
                        "visual_step_markers": {"values": [1]},
                        "facts": {
                            "parts": [
                                {
                                    "occurrence_id": "part-01",
                                    "concept_id": "part:brick",
                                    "source_phrase": "green brick",
                                    "colour": "green",
                                    "dimensions": "1x2",
                                    "role": "new",
                                    "evidence": {"text_span": span},
                                }
                            ],
                            "counts": [],
                            "actions": [],
                            "relations": [
                                {
                                    "predicate": "centered",
                                    "subject_ref": "part-01",
                                    "object_ref": None,
                                    "qualifiers": {"axes": "vertically"},
                                    "evidence": {"text_span": span},
                                }
                            ],
                        },
                    },
                }
            ]
        }
        detected = {
            "build-text-1": [
                {
                    "doc_id": "build-text-1",
                    "record_id": "text-record",
                    "parts": [],
                    "relations": [
                        {
                            "predicate": "centered",
                            "subject": "green brick",
                            "object": None,
                            "qualifiers": {"axes": "vertically"},
                            "evidence": {"text_span": span},
                        },
                        {
                            "predicate": "centered",
                            "subject": "green brick",
                            "object": None,
                            "qualifiers": {"axes": "horizontally"},
                            "evidence": {"text_span": span},
                        },
                        {
                            "predicate": "uses_part",
                            "subject": "text-record",
                            "object": "part:brick",
                            "evidence": {"text_span": span},
                        },
                    ],
                }
            ],
            "build-visual-1": [
                {"doc_id": "build-visual-1", "page": 1, "step": 1},
            ],
        }

        report = score_build_step_qa(gold, detected)

        self.assertEqual(
            report["metrics"]["relations"],
            {
                "tp": 1,
                "fp": 1,
                "fn": 0,
                "precision": 0.5,
                "recall": 1.0,
            },
        )
        self.assertEqual(
            report["metrics"]["structural_uses_part_links"],
            {"detected": 1, "excluded_from_relation_scores": 1},
        )

    def test_book_bag_accuracy_is_scored_for_each_focal_text_record(self) -> None:
        gold = {
            "cases": [
                {
                    "case_id": "book-2-step-5",
                    "source_locators": {
                        "text": {
                            "doc_id": "build-text-2",
                            "record_ids": ["step-5.1", "step-5.2"],
                        },
                        "visual": {"doc_id": "build-visual-2", "page": 5},
                    },
                    "expected": {
                        "visual_step_markers": {"values": [5, 6, 7, 8]},
                        "text_record_metadata": {
                            "book": 2,
                            "bag": 4,
                            "review_state": "reviewed",
                        },
                    },
                }
            ]
        }
        detected = {
            "build-text-2": [
                {
                    "doc_id": "build-text-2",
                    "record_id": "step-5.1",
                    "book": 2,
                    "bag": 4,
                },
                {
                    "doc_id": "build-text-2",
                    "record_id": "step-5.2",
                    "book": 2,
                    "bag": 5,
                },
            ],
            "build-visual-2": [
                {"doc_id": "build-visual-2", "page": 5, "step": 5},
                {"doc_id": "build-visual-2", "page": 5, "step": 6},
                {"doc_id": "build-visual-2", "page": 5, "step": 7},
                {"doc_id": "build-visual-2", "page": 5, "step": 8},
            ],
        }

        report = score_build_step_qa(gold, detected)

        self.assertEqual(
            report["metrics"]["book_bag_assignment"],
            {"correct": 1, "total": 2, "accuracy": 0.5},
        )

    def test_unsupported_populated_facts_count_only_adjudicated_unsupported_decisions(self) -> None:
        gold = {
            "cases": [
                {
                    "case_id": "book-1-page-4",
                    "source_locators": {
                        "visual": {"doc_id": "build-visual-1", "page": 4}
                    },
                    "expected": {
                        "visual_step_markers": {"values": []},
                        "facts": {
                            "parts": [],
                            "counts": [],
                            "actions": [],
                            "relations": [],
                        },
                    },
                    "adjudication_log": [
                        {"decision": "prediction_error"},
                        {"decision": "unsupported_populated_fact"},
                        {"decision": "unresolved_not_scored"},
                    ],
                }
            ]
        }

        report = score_build_step_qa(gold, {})

        self.assertEqual(report["metrics"]["unsupported_populated_facts"], 1)


class BuildStepQAEvaluationTests(unittest.TestCase):
    def test_stale_ocr_schema_keeps_the_release_gate_pending(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            data_dir = root / "data"
            fixture_path = root / "tests" / "eval" / "fixture.json"
            fixture_path.parent.mkdir(parents=True)

            sources = {
                "build-text-1": {
                    "path": "Session Material/build-text-1.pdf",
                    "sha256": "text-sha",
                },
                "build-visual-1": {
                    "path": "Session Material/build-visual-1.pdf",
                    "sha256": "visual-sha",
                },
            }
            manifest = {
                "files": [
                    {
                        "path": source["path"],
                        "sha256": source["sha256"],
                        "kind": "pdf",
                    }
                    for source in sources.values()
                ]
            }
            data_dir.mkdir(parents=True)
            (data_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

            gold = {
                "sample_id": "test-sample",
                "status": "self_adjudicated",
                "sources": sources,
                "cases": [
                    {
                        "case_id": "case-1",
                        "source_locators": {
                            "text": {
                                "doc_id": "build-text-1",
                                "page": 1,
                                "record_ids": ["build-text-1#p001-step01"],
                            },
                            "visual": {
                                "doc_id": "build-visual-1",
                                "page": 1,
                                "page_image": "data/raw/build-visual-1/page-1.png",
                                "ocr_page": "data/raw/build-visual-1/page-1.json",
                                "focal_bbox": [0.0, 0.0, 100.0, 100.0],
                            },
                        },
                        "expected": {
                            "visual_step_markers": {"values": [1]},
                            "visual_ocr_transcription": {"text": "1x"},
                            "text_record_metadata": {"book": 1, "bag": 1},
                            "facts": {
                                "parts": [
                                    {
                                        "occurrence_id": "part-01",
                                        "concept_id": "part:brick",
                                        "source_phrase": "green brick",
                                        "colour": "green",
                                        "dimensions": "1x2",
                                        "count": {"status": "known", "value": 1},
                                        "role": "new",
                                        "evidence": {
                                            "doc_id": "build-text-1",
                                            "page": 1,
                                            "text_span": "green brick",
                                        },
                                    }
                                ],
                                "counts": [
                                    {
                                        "part_occurrence_id": "part-01",
                                        "status": "known",
                                        "value": 1,
                                        "evidence": {
                                            "doc_id": "build-text-1",
                                            "page": 1,
                                            "text_span": "green brick",
                                        },
                                    }
                                ],
                                "actions": [],
                                "relations": [],
                            },
                        },
                    }
                ],
            }
            fixture_path.write_text(json.dumps(gold), encoding="utf-8")

            text_dir = data_dir / "raw" / "build-text-1"
            text_dir.mkdir(parents=True)
            (text_dir / "steps.json").write_text(
                json.dumps(
                    [
                        {
                            "doc_id": "build-text-1",
                            "record_id": "build-text-1#p001-step01",
                            "schema_version": BUILD_RECORD_SCHEMA_VERSION,
                            "source_path": sources["build-text-1"]["path"],
                            "source_hash": "text-sha",
                            "page": 1,
                            "step": 1,
                            "book": 1,
                            "bag": 1,
                            "parts": [],
                            "actions": [],
                            "relations": [],
                        }
                    ]
                ),
                encoding="utf-8",
            )
            visual_dir = data_dir / "raw" / "build-visual-1"
            visual_dir.mkdir(parents=True)
            (visual_dir / "steps.json").write_text(
                json.dumps(
                    [
                        {
                            "doc_id": "build-visual-1",
                            "record_id": "build-visual-1#p001-step01",
                            "schema_version": BUILD_RECORD_SCHEMA_VERSION,
                            "source_path": sources["build-visual-1"]["path"],
                            "source_hash": "visual-sha",
                            "page": 1,
                            "step": 1,
                            "crop_path": "data/media/build/build-visual-1/page-1.png",
                        }
                    ]
                ),
                encoding="utf-8",
            )
            page_path = visual_dir / "page-1.json"
            page_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "doc_id": "build-visual-1",
                        "page": 1,
                        "source_path": sources["build-visual-1"]["path"],
                        "blocks": [
                            {
                                "text": "1x",
                                "bbox": [10.0, 10.0, 20.0, 20.0],
                                "spans": [
                                    {
                                        "text": "1x",
                                        "bbox": [10.0, 10.0, 20.0, 20.0],
                                    }
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (visual_dir / "page-1.png").write_bytes(b"page")

            report = evaluate_build_step_qa(fixture_path, data_dir)

            self.assertEqual(report["gate"]["status"], "pending")
            self.assertTrue(
                any("OCR page schema" in reason for reason in report["gate"]["reasons"])
            )

    def test_zero_denominator_keeps_a_self_adjudicated_gate_pending(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            data_dir = root / "data"
            fixture_path = root / "tests" / "eval" / "fixture.json"
            fixture_path.parent.mkdir(parents=True)
            source_entries = [
                {
                    "path": "Session Material/build-text-1.pdf",
                    "sha256": "text-sha",
                    "kind": "pdf",
                },
                {
                    "path": "Session Material/build-visual-1.pdf",
                    "sha256": "visual-sha",
                    "kind": "pdf_scanned",
                },
            ]
            data_dir.mkdir(parents=True)
            (data_dir / "manifest.json").write_text(
                json.dumps({"files": source_entries}), encoding="utf-8"
            )
            (root / "data" / "raw" / "build-text-1").mkdir(parents=True)
            (root / "data" / "raw" / "build-visual-1").mkdir(parents=True)
            (root / "data" / "raw" / "build-visual-1" / "page-1.png").write_bytes(
                b"page"
            )
            (root / "data" / "media" / "build" / "build-visual-1").mkdir(
                parents=True
            )
            (root / "data" / "media" / "build" / "build-visual-1" / "crop.png").write_bytes(
                b"crop"
            )
            fixture = {
                "sample_id": "empty-fields",
                "status": "self_adjudicated",
                "sources": {
                    "build-text-1": {
                        "path": source_entries[0]["path"],
                        "sha256": "text-sha",
                    },
                    "build-visual-1": {
                        "path": source_entries[1]["path"],
                        "sha256": "visual-sha",
                    },
                },
                "cases": [
                    {
                        "case_id": "empty-case",
                        "source_locators": {
                            "text": {
                                "doc_id": "build-text-1",
                                "record_ids": ["text-record"],
                            },
                            "visual": {
                                "doc_id": "build-visual-1",
                                "page": 1,
                                "page_image": "data/raw/build-visual-1/page-1.png",
                                "focal_bbox": [0.0, 0.0, 100.0, 100.0],
                            },
                        },
                        "expected": {
                            "visual_step_markers": {"values": [1]},
                            "visual_ocr_transcription": {"text": ""},
                            "text_record_metadata": {
                                "book": 1,
                                "bag": 1,
                                "review_state": "reviewed",
                            },
                            "facts": {
                                "parts": [],
                                "counts": [],
                                "actions": [],
                                "relations": [],
                            },
                        },
                    }
                ],
            }
            fixture_path.write_text(json.dumps(fixture), encoding="utf-8")
            text_records = [
                {
                    "doc_id": "build-text-1",
                    "record_id": "text-record",
                    "schema_version": BUILD_RECORD_SCHEMA_VERSION,
                    "source_path": source_entries[0]["path"],
                    "source_hash": "text-sha",
                    "page": 1,
                    "step": 1,
                    "book": 1,
                    "bag": 1,
                    "parts": [],
                    "actions": [],
                    "relations": [],
                }
            ]
            visual_records = [
                {
                    "doc_id": "build-visual-1",
                    "record_id": "visual-record",
                    "schema_version": BUILD_RECORD_SCHEMA_VERSION,
                    "source_path": source_entries[1]["path"],
                    "source_hash": "visual-sha",
                    "page": 1,
                    "step": 1,
                    "bbox": [1.0, 1.0, 50.0, 50.0],
                    "crop_path": "data/media/build/build-visual-1/crop.png",
                }
            ]
            (root / "data" / "raw" / "build-text-1" / "steps.json").write_text(
                json.dumps(text_records), encoding="utf-8"
            )
            visual_dir = root / "data" / "raw" / "build-visual-1"
            (visual_dir / "steps.json").write_text(
                json.dumps(visual_records), encoding="utf-8"
            )
            (visual_dir / "page-1.json").write_text(
                json.dumps(
                    {
                        "schema_version": 2,
                        "doc_id": "build-visual-1",
                        "page": 1,
                        "source_path": source_entries[1]["path"],
                        "blocks": [],
                    }
                ),
                encoding="utf-8",
            )

            report = evaluate_build_step_qa(fixture_path, data_dir)

            self.assertEqual(report["gate"]["status"], "pending")
            self.assertTrue(
                any("unscorable" in reason for reason in report["gate"]["reasons"])
            )
            self.assertEqual(report["metrics"]["page_image_linked"]["accuracy"], 1.0)
            self.assertEqual(
                report["metrics"]["source_locator_completeness"]["accuracy"], 1.0
            )
            self.assertIsNone(report["metrics"]["fact_provenance"]["accuracy"])
            case_result = report["case_results"][0]
            self.assertEqual(case_result["case_id"], "empty-case")
            self.assertEqual(
                case_result["detected"]["text_records"][0]["record_id"],
                "text-record",
            )
            self.assertEqual(case_result["expected"]["facts"]["parts"], [])

    def test_defined_metric_below_threshold_fails_self_adjudicated_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            fixture_path, data_dir = write_complete_gate_fixture(
                Path(temp_dir), detected_step=9
            )

            report = evaluate_build_step_qa(fixture_path, data_dir)

            self.assertEqual(report["gate"]["status"], "failed")
            self.assertTrue(
                any(
                    reason.startswith("step_detection.precision below")
                    for reason in report["gate"]["reasons"]
                )
            )
            self.assertEqual(
                report["metrics"]["fact_provenance"]["accuracy"], 1.0
            )

    def test_self_adjudicated_sample_passes_when_all_metrics_meet_targets(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            fixture_path, data_dir = write_complete_gate_fixture(
                Path(temp_dir), detected_step=1
            )

            report = evaluate_build_step_qa(fixture_path, data_dir)

            self.assertEqual(report["gate"]["status"], "passed")
            self.assertEqual(report["gate"]["reasons"], [])


class BuildStepQACliTests(unittest.TestCase):
    def test_cli_writes_a_diffable_report_and_fails_closed_when_pending(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            fixture_path = root / "fixture.json"
            data_dir = root / "data"
            report_path = root / "reports" / "evaluation.json"
            fixture_path.write_text(
                json.dumps(
                    {
                        "sample_id": "pending-sample",
                        "status": "awaiting_annotation",
                    }
                ),
                encoding="utf-8",
            )

            exit_code = run_cli(
                [
                    "--fixture",
                    str(fixture_path),
                    "--data-dir",
                    str(data_dir),
                    "--report",
                    str(report_path),
                ]
            )

            self.assertEqual(exit_code, 1)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["gate"]["status"], "pending")
            self.assertIn("evaluated_at", report)


if __name__ == "__main__":
    unittest.main()
