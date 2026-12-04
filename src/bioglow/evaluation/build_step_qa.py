"""Scoring for the manually reviewed build-step and OCR QA sample."""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypeGuard

from bioglow.ingest.ocr_worker import OCR_PAGE_SCHEMA_VERSION
from bioglow.ingest.step_records import BUILD_RECORD_SCHEMA_VERSION


def score_build_step_qa(
    gold: Mapping[str, Any],
    detected: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    ocr_pages: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Score exact visual step-marker matches over the annotated sample pages.

    Page-level fallback records with ``step=None`` are not marker predictions.
    Records from pages outside the gold sample are ignored.
    """
    expected: Counter[tuple[str, int, int]] = Counter()
    sampled_pages: set[tuple[str, int]] = set()

    cases = gold.get("cases", [])
    if not isinstance(cases, list):
        raise ValueError("gold cases must be a list")

    for case in cases:
        if not isinstance(case, Mapping):
            raise ValueError("each gold case must be an object")
        locators = case.get("source_locators")
        expected_case = case.get("expected")
        if not isinstance(locators, Mapping) or not isinstance(expected_case, Mapping):
            raise ValueError("each case must contain source_locators and expected")
        visual = locators.get("visual")
        visual_expected = expected_case.get("visual_step_markers")
        if not isinstance(visual, Mapping) or not isinstance(visual_expected, Mapping):
            raise ValueError("each case must contain visual source and marker labels")

        doc_id = visual.get("doc_id")
        page = visual.get("page")
        markers = visual_expected.get("values")
        if not isinstance(doc_id, str) or not _is_int(page):
            raise ValueError("visual source requires a document ID and integer page")
        if not isinstance(markers, list):
            raise ValueError("visual step marker values must be a list")
        sampled_pages.add((doc_id, page))
        for marker in markers:
            if not _is_int(marker):
                raise ValueError("visual step markers must be integers")
            expected[(doc_id, page, marker)] += 1

    predicted: Counter[tuple[str, int, int]] = Counter()
    for fallback_doc_id, records in detected.items():
        for record in records:
            doc_id = record.get("doc_id", fallback_doc_id)
            page = record.get("page")
            step = record.get("step")
            if not isinstance(doc_id, str) or not _is_int(page) or not _is_int(step):
                continue
            if (doc_id, page) not in sampled_pages:
                continue
            predicted[(doc_id, page, step)] += 1

    true_positives = sum((expected & predicted).values())
    false_positives = sum((predicted - expected).values())
    false_negatives = sum((expected - predicted).values())
    precision_denominator = true_positives + false_positives
    recall_denominator = true_positives + false_negatives

    return {
        "metrics": {
            "step_detection": {
                "tp": true_positives,
                "fp": false_positives,
                "fn": false_negatives,
                "precision": (
                    true_positives / precision_denominator
                    if precision_denominator
                    else None
                ),
                "recall": (
                    true_positives / recall_denominator if recall_denominator else None
                ),
            },
            "step_text_accuracy": _score_visual_ocr_text(gold, ocr_pages),
            "new_parts": _score_new_parts(gold, detected),
            "counts": _score_counts(gold, detected),
            "actions": _score_actions(gold, detected),
            "relations": _score_relations(gold, detected),
            "structural_uses_part_links": _count_structural_uses_part_links(
                gold, detected
            ),
            "book_bag_assignment": _score_book_bag_assignment(gold, detected),
            "unsupported_populated_facts": _count_unsupported_populated_facts(gold),
        }
    }


def _is_int(value: object) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def _score_visual_ocr_text(
    gold: Mapping[str, Any],
    ocr_pages: Mapping[str, Sequence[Mapping[str, Any]]] | None,
) -> dict[str, Any]:
    page_by_key: dict[tuple[str, int], Mapping[str, Any]] = {}
    if ocr_pages is not None:
        for page_doc_id, pages in ocr_pages.items():
            for page_record in pages:
                page_number = page_record.get("page")
                if _is_int(page_number):
                    page_by_key[(page_doc_id, page_number)] = page_record

    reference_words = 0
    errors = 0
    for case in gold.get("cases", []):
        if not isinstance(case, Mapping):
            continue
        locators = case.get("source_locators")
        expected = case.get("expected")
        if not isinstance(locators, Mapping) or not isinstance(expected, Mapping):
            continue
        visual = locators.get("visual")
        if not isinstance(visual, Mapping):
            continue
        case_doc_id = visual.get("doc_id")
        case_page_number = visual.get("page")
        focal_bbox = _as_bbox(visual.get("focal_bbox"))
        transcription = expected.get("visual_ocr_transcription")
        if (
            not isinstance(case_doc_id, str)
            or not _is_int(case_page_number)
            or focal_bbox is None
        ):
            continue
        reference = (
            transcription.get("text")
            if isinstance(transcription, Mapping)
            else transcription
        )
        if not isinstance(reference, str):
            continue

        page_data = page_by_key.get((case_doc_id, case_page_number))
        visual_markers = expected.get("visual_step_markers")
        marker_values = (
            visual_markers.get("values", [])
            if isinstance(visual_markers, Mapping)
            else []
        )
        markers = {value for value in marker_values if _is_int(value)}
        hypothesis = (
            _ocr_words_in_bbox(page_data, focal_bbox, markers)
            if page_data is not None
            else []
        )
        reference_tokens = _normalized_words(reference)
        reference_words += len(reference_tokens)
        errors += _word_edit_distance(reference_tokens, hypothesis)

    wer = errors / reference_words if reference_words else None
    return {
        "reference_words": reference_words,
        "errors": errors,
        "wer": wer,
        "word_accuracy": 1.0 - wer if wer is not None else None,
    }


def _as_bbox(value: Any) -> tuple[float, float, float, float] | None:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)) or len(value) != 4:
        return None
    try:
        return (
            float(value[0]),
            float(value[1]),
            float(value[2]),
            float(value[3]),
        )
    except (TypeError, ValueError):
        return None


def _ocr_words_in_bbox(
    page: Mapping[str, Any],
    focal_bbox: tuple[float, float, float, float],
    step_markers: set[int],
) -> list[str]:
    words: list[str] = []
    blocks = page.get("blocks", [])
    if not isinstance(blocks, list):
        return words
    for block in blocks:
        if not isinstance(block, Mapping):
            continue
        spans = block.get("spans")
        if isinstance(spans, list) and spans:
            for span in spans:
                if not isinstance(span, Mapping):
                    continue
                text = span.get("text")
                if isinstance(text, str) and _bbox_center_is_inside(
                    span.get("bbox"), focal_bbox
                ):
                    words.extend(_normalized_words(text))
            continue
        text = block.get("text")
        if isinstance(text, str) and _bbox_center_is_inside(
            block.get("bbox"), focal_bbox
        ):
            words.extend(_normalized_words(text))
    return [
        word
        for word in words
        if not (word.isdecimal() and int(word) in step_markers)
    ]


def _bbox_center_is_inside(
    value: Any,
    focal_bbox: tuple[float, float, float, float],
) -> bool:
    bbox = _as_bbox(value)
    if bbox is None:
        return False
    x0, y0, x1, y1 = bbox
    focal_x0, focal_y0, focal_x1, focal_y1 = focal_bbox
    center_x = (x0 + x1) / 2
    center_y = (y0 + y1) / 2
    return focal_x0 <= center_x <= focal_x1 and focal_y0 <= center_y <= focal_y1


def _normalized_words(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).replace("×", "x").casefold()
    normalized = re.sub(r"[^\w\s]|_", " ", normalized)
    return normalized.split()


def _word_edit_distance(reference: Sequence[str], hypothesis: Sequence[str]) -> int:
    previous = list(range(len(hypothesis) + 1))
    for reference_index, reference_word in enumerate(reference, start=1):
        current = [reference_index]
        for hypothesis_index, hypothesis_word in enumerate(hypothesis, start=1):
            current.append(
                min(
                    current[-1] + 1,
                    previous[hypothesis_index] + 1,
                    previous[hypothesis_index - 1]
                    + (reference_word != hypothesis_word),
                )
            )
        previous = current
    return previous[-1]


def _score_new_parts(
    gold: Mapping[str, Any],
    detected: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    true_positives = 0
    false_positives = 0
    false_negatives = 0

    for case in gold.get("cases", []):
        if not isinstance(case, Mapping):
            continue
        text_locator = case.get("source_locators", {}).get("text")
        expected = case.get("expected", {}).get("facts")
        if not isinstance(text_locator, Mapping) or not isinstance(expected, Mapping):
            continue
        doc_id = text_locator.get("doc_id")
        record_ids = text_locator.get("record_ids")
        if not isinstance(doc_id, str) or not isinstance(record_ids, list):
            continue

        parts = expected.get("parts")
        if not isinstance(parts, list):
            continue
        new_parts = [part for part in parts if _is_role(part, "new")]
        contextual_parts = [
            part for part in parts if _is_role(part, "anchor") or _is_role(part, "repeat")
        ]
        predictions = [
            (record.get("record_id"), part)
            for record in detected.get(doc_id, [])
            if record.get("record_id") in record_ids
            for part in record.get("parts", [])
            if isinstance(part, Mapping)
        ]

        unmatched_gold = list(new_parts)
        for record_id, prediction in predictions:
            detected_record_id = record_id if isinstance(record_id, str) else None
            key = _part_identity_key(prediction)
            if any(
                _matches_context_part(
                    contextual, prediction, detected_record_id=detected_record_id
                )
                for contextual in contextual_parts
            ):
                continue

            match_index = next(
                (
                    index
                    for index, expected_part in enumerate(unmatched_gold)
                    if _part_identity_key(expected_part) == key
                    and _same_source_occurrence(
                        expected_part.get("evidence"),
                        prediction.get("evidence"),
                        detected_record_id=detected_record_id,
                    )
                ),
                None,
            )
            if match_index is None:
                false_positives += 1
            else:
                true_positives += 1
                unmatched_gold.pop(match_index)
        false_negatives += len(unmatched_gold)

    precision_denominator = true_positives + false_positives
    recall_denominator = true_positives + false_negatives
    return {
        "tp": true_positives,
        "fp": false_positives,
        "fn": false_negatives,
        "precision": (
            true_positives / precision_denominator if precision_denominator else None
        ),
        "recall": true_positives / recall_denominator if recall_denominator else None,
    }


def _score_counts(
    gold: Mapping[str, Any],
    detected: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    true_positives = 0
    false_positives = 0
    false_negatives = 0

    for case in gold.get("cases", []):
        if not isinstance(case, Mapping):
            continue
        source_locators = case.get("source_locators")
        expected = case.get("expected")
        if not isinstance(source_locators, Mapping) or not isinstance(expected, Mapping):
            continue
        text_locator = source_locators.get("text")
        facts = expected.get("facts")
        if not isinstance(text_locator, Mapping) or not isinstance(facts, Mapping):
            continue
        doc_id = text_locator.get("doc_id")
        record_ids = text_locator.get("record_ids")
        parts = facts.get("parts")
        counts = facts.get("counts")
        if (
            not isinstance(doc_id, str)
            or not isinstance(record_ids, list)
            or not isinstance(parts, list)
            or not isinstance(counts, list)
        ):
            continue

        known_counts: dict[str, int] = {}
        for count in counts:
            if (
                isinstance(count, Mapping)
                and isinstance(count.get("part_occurrence_id"), str)
                and count.get("status") == "known"
                and _is_int(count.get("value"))
            ):
                known_counts[count["part_occurrence_id"]] = count["value"]

        new_parts = [part for part in parts if _is_role(part, "new")]
        contextual_parts = [
            part for part in parts if _is_role(part, "anchor") or _is_role(part, "repeat")
        ]
        unmatched_count_ids = set(known_counts)
        predictions = [
            (record.get("record_id"), part)
            for record in detected.get(doc_id, [])
            if record.get("record_id") in record_ids
            for part in record.get("parts", [])
            if isinstance(part, Mapping)
        ]

        for record_id, prediction in predictions:
            detected_record_id = record_id if isinstance(record_id, str) else None
            evidence = prediction.get("evidence")
            if any(
                _matches_context_part(
                    contextual, prediction, detected_record_id=detected_record_id
                )
                for contextual in contextual_parts
            ):
                continue

            matched_part_id = next(
                (
                    part.get("occurrence_id")
                    for part in new_parts
                    if isinstance(part.get("occurrence_id"), str)
                    and _same_source_occurrence(
                        part.get("evidence"),
                        evidence,
                        detected_record_id=detected_record_id,
                    )
                ),
                None,
            )
            predicted_count = prediction.get("count")
            if matched_part_id in unmatched_count_ids:
                expected_count = known_counts[matched_part_id]
                if _is_int(predicted_count) and predicted_count == expected_count:
                    true_positives += 1
                elif _is_int(predicted_count):
                    false_positives += 1
                    false_negatives += 1
                else:
                    false_negatives += 1
                unmatched_count_ids.remove(matched_part_id)
            elif _is_int(predicted_count):
                false_positives += 1

        false_negatives += len(unmatched_count_ids)

    precision_denominator = true_positives + false_positives
    recall_denominator = true_positives + false_negatives
    return {
        "tp": true_positives,
        "fp": false_positives,
        "fn": false_negatives,
        "precision": (
            true_positives / precision_denominator if precision_denominator else None
        ),
        "recall": true_positives / recall_denominator if recall_denominator else None,
    }


def _score_actions(
    gold: Mapping[str, Any],
    detected: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    true_positives = 0
    false_positives = 0
    false_negatives = 0

    for case in gold.get("cases", []):
        if not isinstance(case, Mapping):
            continue
        source_locators = case.get("source_locators")
        expected = case.get("expected")
        if not isinstance(source_locators, Mapping) or not isinstance(expected, Mapping):
            continue
        text_locator = source_locators.get("text")
        facts = expected.get("facts")
        if not isinstance(text_locator, Mapping) or not isinstance(facts, Mapping):
            continue
        doc_id = text_locator.get("doc_id")
        record_ids = text_locator.get("record_ids")
        if not isinstance(doc_id, str) or not isinstance(record_ids, list):
            continue

        parts = _index_by_string(facts.get("parts"), "occurrence_id")
        context_entities = _index_by_string(
            facts.get("context_entities"), "context_id"
        )
        expected_actions = [
            action
            for action in facts.get("actions", [])
            if isinstance(action, Mapping)
        ]
        predictions = [
            (record.get("record_id"), action)
            for record in detected.get(doc_id, [])
            if record.get("record_id") in record_ids
            for action in record.get("actions", [])
            if isinstance(action, Mapping)
        ]
        unmatched_expected = list(expected_actions)

        for record_id, prediction in predictions:
            detected_record_id = record_id if isinstance(record_id, str) else None
            match_index = next(
                (
                    index
                    for index, expected_action in enumerate(unmatched_expected)
                    if _normalized_scalar(expected_action.get("verb"))
                    == _normalized_scalar(prediction.get("verb"))
                    and _reference_matches(
                        expected_action.get("object_ref"),
                        prediction.get("object_ref"),
                        parts,
                        context_entities,
                        source_evidence=expected_action.get("evidence"),
                    )
                    and _same_source_occurrence(
                        expected_action.get("evidence"),
                        prediction.get("evidence"),
                        detected_record_id=detected_record_id,
                    )
                ),
                None,
            )
            if match_index is None:
                false_positives += 1
            else:
                true_positives += 1
                unmatched_expected.pop(match_index)
        false_negatives += len(unmatched_expected)

    precision_denominator = true_positives + false_positives
    recall_denominator = true_positives + false_negatives
    return {
        "tp": true_positives,
        "fp": false_positives,
        "fn": false_negatives,
        "precision": (
            true_positives / precision_denominator if precision_denominator else None
        ),
        "recall": true_positives / recall_denominator if recall_denominator else None,
    }


def _expected_reference_text(
    reference: Any,
    parts: Mapping[str, Mapping[str, Any]],
    context_entities: Mapping[str, Mapping[str, Any]],
) -> str | None:
    if not isinstance(reference, str):
        return None
    part = parts.get(reference)
    if part is not None:
        source_phrase = part.get("source_phrase")
        if isinstance(source_phrase, str):
            return source_phrase
    entity = context_entities.get(reference)
    if entity is not None:
        label = entity.get("label")
        if isinstance(label, str):
            return label
    return reference


def _reference_matches(
    expected_ref: Any,
    detected_ref: Any,
    parts: Mapping[str, Mapping[str, Any]],
    context_entities: Mapping[str, Mapping[str, Any]],
    *,
    source_evidence: Any = None,
) -> bool:
    if expected_ref is None:
        return detected_ref is None
    detected_text = _normalized_scalar(detected_ref)
    if detected_text is None:
        return False
    if detected_text not in _expected_reference_aliases(
        expected_ref, parts, context_entities
    ):
        return False
    other_references = (*parts.keys(), *context_entities.keys())
    return not any(
        other_ref != expected_ref
        and detected_text
        in _expected_reference_aliases(other_ref, parts, context_entities)
        and _reference_occurrence_matches(other_ref, source_evidence, parts, context_entities)
        for other_ref in other_references
    )


def _reference_occurrence_matches(
    reference: str,
    source_evidence: Any,
    parts: Mapping[str, Mapping[str, Any]],
    context_entities: Mapping[str, Mapping[str, Any]],
) -> bool:
    if source_evidence is None:
        return True
    entity = parts.get(reference) or context_entities.get(reference)
    if entity is None:
        return False
    return _same_source_occurrence(entity.get("evidence"), source_evidence)


def _expected_reference_aliases(
    reference: Any,
    parts: Mapping[str, Mapping[str, Any]],
    context_entities: Mapping[str, Mapping[str, Any]],
) -> set[str]:
    if not isinstance(reference, str):
        return set()
    aliases: set[str] = set()
    part = parts.get(reference)
    if part is not None:
        source_phrase = part.get("source_phrase")
        if isinstance(source_phrase, str):
            aliases.add(_normalized_scalar(source_phrase) or "")
        concept_id = part.get("concept_id")
        category = (
            concept_id.split(":", maxsplit=1)[-1].replace("-", " ")
            if isinstance(concept_id, str)
            else ""
        )
        if category == "colour sensor":
            aliases.add("color sensor")
        raw_colours = part.get("colours")
        if isinstance(raw_colours, list):
            colours = sorted(value for value in raw_colours if isinstance(value, str))
        else:
            colour = part.get("colour")
            colours = [colour] if isinstance(colour, str) else []
        dimensions = part.get("dimensions")
        components = [*colours]
        if isinstance(dimensions, str):
            components.append(dimensions)
        if category:
            components.append(category)
        if components:
            aliases.add(_normalized_scalar(" ".join(components)) or "")
        if isinstance(dimensions, str) and category:
            aliases.add(_normalized_scalar(f"{dimensions} {category}") or "")
    entity = context_entities.get(reference)
    if entity is not None:
        label = entity.get("label")
        if isinstance(label, str):
            aliases.add(_normalized_scalar(label) or "")
        evidence = entity.get("evidence")
        if isinstance(evidence, Mapping) and isinstance(evidence.get("text_span"), str):
            aliases.add(_normalized_scalar(evidence["text_span"]) or "")
    if not part and not entity:
        aliases.add(_normalized_scalar(reference) or "")
    aliases.discard("")
    return aliases


def _normalized_scalar(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    return " ".join(_normalized_words(value))


def _score_relations(
    gold: Mapping[str, Any],
    detected: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    true_positives = 0
    false_positives = 0
    false_negatives = 0

    for case in gold.get("cases", []):
        if not isinstance(case, Mapping):
            continue
        source_locators = case.get("source_locators")
        expected = case.get("expected")
        if not isinstance(source_locators, Mapping) or not isinstance(expected, Mapping):
            continue
        text_locator = source_locators.get("text")
        facts = expected.get("facts")
        if not isinstance(text_locator, Mapping) or not isinstance(facts, Mapping):
            continue
        doc_id = text_locator.get("doc_id")
        record_ids = text_locator.get("record_ids")
        if not isinstance(doc_id, str) or not isinstance(record_ids, list):
            continue

        parts = _index_by_string(facts.get("parts"), "occurrence_id")
        context_entities = _index_by_string(
            facts.get("context_entities"), "context_id"
        )
        expected_relations = [
            relation
            for relation in facts.get("relations", [])
            if isinstance(relation, Mapping)
        ]
        predictions = [
            (record.get("record_id"), relation)
            for record in detected.get(doc_id, [])
            if record.get("record_id") in record_ids
            for relation in record.get("relations", [])
            if isinstance(relation, Mapping)
            and relation.get("predicate") != "uses_part"
            and relation.get("review", "source_stated")
            not in {"needs_review", "unknown"}
        ]
        unmatched_expected = list(expected_relations)

        for record_id, prediction in predictions:
            detected_record_id = record_id if isinstance(record_id, str) else None
            match_index = next(
                (
                    index
                    for index, expected_relation in enumerate(unmatched_expected)
                    if _normalized_scalar(expected_relation.get("predicate"))
                    == _normalized_scalar(prediction.get("predicate"))
                    and _reference_matches(
                        expected_relation.get("subject_ref"),
                        prediction.get("subject"),
                        parts,
                        context_entities,
                        source_evidence=expected_relation.get("evidence"),
                    )
                    and _reference_matches(
                        expected_relation.get("object_ref"),
                        prediction.get("object"),
                        parts,
                        context_entities,
                        source_evidence=expected_relation.get("evidence"),
                    )
                    and _qualifiers_match(
                        expected_relation.get("qualifiers"),
                        prediction.get("qualifiers"),
                    )
                    and _same_source_occurrence(
                        expected_relation.get("evidence"),
                        prediction.get("evidence"),
                        detected_record_id=detected_record_id,
                    )
                ),
                None,
            )
            if match_index is None:
                false_positives += 1
            else:
                true_positives += 1
                unmatched_expected.pop(match_index)
        false_negatives += len(unmatched_expected)

    precision_denominator = true_positives + false_positives
    recall_denominator = true_positives + false_negatives
    return {
        "tp": true_positives,
        "fp": false_positives,
        "fn": false_negatives,
        "precision": (
            true_positives / precision_denominator if precision_denominator else None
        ),
        "recall": true_positives / recall_denominator if recall_denominator else None,
    }


def _qualifiers_match(expected: Any, detected: Any) -> bool:
    expected_qualifiers = expected if isinstance(expected, Mapping) else {}
    detected_qualifiers = detected if isinstance(detected, Mapping) else {}
    return {
        str(key): _normalized_scalar(value)
        for key, value in expected_qualifiers.items()
    } == {
        str(key): _normalized_scalar(value)
        for key, value in detected_qualifiers.items()
    }


def _count_structural_uses_part_links(
    gold: Mapping[str, Any],
    detected: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, int]:
    count = 0
    for case in gold.get("cases", []):
        if not isinstance(case, Mapping):
            continue
        text_locator = case.get("source_locators", {}).get("text")
        if not isinstance(text_locator, Mapping):
            continue
        doc_id = text_locator.get("doc_id")
        record_ids = text_locator.get("record_ids")
        if not isinstance(doc_id, str) or not isinstance(record_ids, list):
            continue
        count += sum(
            1
            for record in detected.get(doc_id, [])
            if record.get("record_id") in record_ids
            for relation in record.get("relations", [])
            if isinstance(relation, Mapping)
            and relation.get("predicate") == "uses_part"
        )
    return {"detected": count, "excluded_from_relation_scores": count}


def _score_book_bag_assignment(
    gold: Mapping[str, Any],
    detected: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    correct = 0
    total = 0

    for case in gold.get("cases", []):
        if not isinstance(case, Mapping):
            continue
        source_locators = case.get("source_locators")
        expected = case.get("expected")
        if not isinstance(source_locators, Mapping) or not isinstance(expected, Mapping):
            continue
        text_locator = source_locators.get("text")
        metadata = expected.get("text_record_metadata")
        if not isinstance(text_locator, Mapping) or not isinstance(metadata, Mapping):
            continue
        doc_id = text_locator.get("doc_id")
        record_ids = text_locator.get("record_ids")
        if not isinstance(doc_id, str) or not isinstance(record_ids, list):
            continue

        known_values = {
            field: metadata[field]
            for field in ("book", "bag")
            if _is_int(metadata.get(field))
        }
        if not known_values:
            continue
        predictions_by_id = {
            record.get("record_id"): record
            for record in detected.get(doc_id, [])
            if isinstance(record.get("record_id"), str)
        }
        for record_id in record_ids:
            if not isinstance(record_id, str):
                continue
            total += 1
            prediction = predictions_by_id.get(record_id)
            if prediction is not None and all(
                prediction.get(field) == value
                for field, value in known_values.items()
            ):
                correct += 1

    return {
        "correct": correct,
        "total": total,
        "accuracy": correct / total if total else None,
    }


def _count_unsupported_populated_facts(gold: Mapping[str, Any]) -> int:
    unsupported = 0
    for case in gold.get("cases", []):
        if not isinstance(case, Mapping):
            continue
        log = case.get("adjudication_log", [])
        if not isinstance(log, list):
            continue
        unsupported += sum(
            1
            for entry in log
            if isinstance(entry, Mapping)
            and entry.get("decision") == "unsupported_populated_fact"
        )
    return unsupported


def evaluate_build_step_qa(fixture_path: Path, data_dir: Path) -> dict[str, Any]:
    """Load current build outputs and score the reviewed QA fixture.

    The release gate remains pending when source manifests or generated artifacts
    do not match the versions recorded by the fixture.
    """
    gold = json.loads(fixture_path.read_text(encoding="utf-8"))
    sample_id = gold.get("sample_id")
    pending_reasons: list[str] = []

    manifest_path = data_dir / "manifest.json"
    if not manifest_path.is_file():
        return _pending_report(sample_id, ["source manifest is missing"])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_files = {
        entry.get("path"): entry
        for entry in manifest.get("files", [])
        if isinstance(entry, Mapping) and isinstance(entry.get("path"), str)
    }

    sources = gold.get("sources", {})
    if not isinstance(sources, Mapping):
        return _pending_report(sample_id, ["fixture sources must be an object"])
    source_hashes: dict[str, str] = {}
    for doc_id, source in sources.items():
        if not isinstance(doc_id, str) or not isinstance(source, Mapping):
            pending_reasons.append("fixture contains an invalid source entry")
            continue
        source_path = source.get("path")
        source_hash = source.get("sha256")
        manifest_entry = manifest_files.get(source_path)
        if not isinstance(source_path, str) or not isinstance(source_hash, str):
            pending_reasons.append(f"{doc_id}: source path/hash is missing")
            continue
        if not isinstance(manifest_entry, Mapping):
            pending_reasons.append(f"{doc_id}: source is missing from manifest")
            continue
        if manifest_entry.get("sha256") != source_hash:
            pending_reasons.append(f"{doc_id}: source hash differs from fixture")
            continue
        source_hashes[doc_id] = source_hash

    detected: dict[str, list[Mapping[str, Any]]] = {}
    for doc_id, expected_hash in source_hashes.items():
        steps_path = data_dir / "raw" / doc_id / "steps.json"
        if not steps_path.is_file():
            pending_reasons.append(f"{doc_id}: steps.json is missing")
            continue
        records = json.loads(steps_path.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            pending_reasons.append(f"{doc_id}: steps.json must contain a list")
            continue
        detected[doc_id] = records
        for record in records:
            if not isinstance(record, Mapping):
                pending_reasons.append(f"{doc_id}: steps.json contains an invalid record")
                continue
            if record.get("schema_version") != BUILD_RECORD_SCHEMA_VERSION:
                pending_reasons.append(f"{doc_id}: build record schema is stale")
                break
            if record.get("source_hash") != expected_hash:
                pending_reasons.append(f"{doc_id}: build record source hash is stale")
                break

    visual_doc_ids = {
        case["source_locators"]["visual"]["doc_id"]
        for case in gold.get("cases", [])
        if isinstance(case, Mapping)
        and isinstance(case.get("source_locators"), Mapping)
        and isinstance(case["source_locators"].get("visual"), Mapping)
        and isinstance(case["source_locators"]["visual"].get("doc_id"), str)
    }
    ocr_pages: dict[str, list[Mapping[str, Any]]] = {}
    repo_root = data_dir.parent
    for doc_id in visual_doc_ids:
        page_numbers = {
            case["source_locators"]["visual"]["page"]
            for case in gold.get("cases", [])
            if isinstance(case, Mapping)
            and isinstance(case.get("source_locators"), Mapping)
            and isinstance(case["source_locators"].get("visual"), Mapping)
            and case["source_locators"]["visual"].get("doc_id") == doc_id
            and _is_int(case["source_locators"]["visual"].get("page"))
        }
        for page_number in page_numbers:
            page_path = data_dir / "raw" / doc_id / f"page-{page_number}.json"
            if not page_path.is_file():
                pending_reasons.append(f"{doc_id} page {page_number}: OCR page is missing")
                continue
            page = json.loads(page_path.read_text(encoding="utf-8"))
            if page.get("schema_version") != OCR_PAGE_SCHEMA_VERSION:
                pending_reasons.append(
                    f"{doc_id} page {page_number}: OCR page schema is stale"
                )
                continue
            if page.get("doc_id") != doc_id or page.get("page") != page_number:
                pending_reasons.append(
                    f"{doc_id} page {page_number}: OCR page locator is inconsistent"
                )
                continue
            ocr_pages.setdefault(doc_id, []).append(page)

        for case in gold.get("cases", []):
            if not isinstance(case, Mapping):
                continue
            visual = case.get("source_locators", {}).get("visual")
            if not isinstance(visual, Mapping) or visual.get("doc_id") != doc_id:
                continue
            image_path = visual.get("page_image")
            if not isinstance(image_path, str) or not (repo_root / image_path).is_file():
                pending_reasons.append(f"{doc_id} page image is missing")
                break

    if pending_reasons:
        return _pending_report(sample_id, sorted(set(pending_reasons)))

    scored = score_build_step_qa(gold, detected, ocr_pages=ocr_pages)
    scored["metrics"].update(
        _score_output_integrity(gold, detected, data_dir, source_hashes)
    )
    gate = _release_gate(gold, scored["metrics"])
    return {
        "sample_id": sample_id,
        "metrics": scored["metrics"],
        "case_results": _score_cases(gold, detected, ocr_pages),
        "gate": gate,
        "source_hashes": source_hashes,
    }


def _pending_report(sample_id: Any, reasons: list[str]) -> dict[str, Any]:
    return {
        "sample_id": sample_id,
        "metrics": {},
        "gate": {"status": "pending", "reasons": reasons},
    }


def _score_cases(
    gold: Mapping[str, Any],
    detected: Mapping[str, Sequence[Mapping[str, Any]]],
    ocr_pages: Mapping[str, Sequence[Mapping[str, Any]]],
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for case in gold.get("cases", []):
        if not isinstance(case, Mapping):
            continue
        source_locators = case.get("source_locators")
        if not isinstance(source_locators, Mapping):
            continue
        text_locator = source_locators.get("text")
        visual_locator = source_locators.get("visual")
        if not isinstance(text_locator, Mapping) or not isinstance(visual_locator, Mapping):
            continue
        text_doc_id = text_locator.get("doc_id")
        text_record_ids = text_locator.get("record_ids")
        visual_doc_id = visual_locator.get("doc_id")
        visual_page = visual_locator.get("page")
        if (
            not isinstance(text_doc_id, str)
            or not isinstance(text_record_ids, list)
            or not isinstance(visual_doc_id, str)
            or not _is_int(visual_page)
        ):
            continue

        text_records = [
            record
            for record in detected.get(text_doc_id, [])
            if record.get("record_id") in text_record_ids
        ]
        visual_records = [
            record
            for record in detected.get(visual_doc_id, [])
            if record.get("page") == visual_page
        ]
        detected_case = {
            text_doc_id: text_records,
            visual_doc_id: visual_records,
        }
        ocr_page = next(
            (
                page
                for page in ocr_pages.get(visual_doc_id, [])
                if page.get("page") == visual_page
            ),
            None,
        )
        case_ocr = (
            {visual_doc_id: [ocr_page]} if ocr_page is not None else {}
        )
        results.append(
            {
                "case_id": case.get("case_id"),
                "annotation_status": case.get("annotation_status"),
                "expected": case.get("expected"),
                "detected": {
                    "text_records": text_records,
                    "visual_records": visual_records,
                    "ocr_page": ocr_page,
                },
                "adjudication_log": case.get("adjudication_log", []),
                "metrics": score_build_step_qa(
                    {"cases": [case]}, detected_case, ocr_pages=case_ocr
                )["metrics"],
            }
        )
    return results


def _score_output_integrity(
    gold: Mapping[str, Any],
    detected: Mapping[str, Sequence[Mapping[str, Any]]],
    data_dir: Path,
    source_hashes: Mapping[str, str],
) -> dict[str, Any]:
    expected_text_ids: dict[str, set[str]] = {}
    sampled_visual_pages: dict[str, set[int]] = {}
    for case in gold.get("cases", []):
        if not isinstance(case, Mapping):
            continue
        locators = case.get("source_locators")
        if not isinstance(locators, Mapping):
            continue
        text_locator = locators.get("text")
        if isinstance(text_locator, Mapping):
            text_doc_id = text_locator.get("doc_id")
            text_record_ids = text_locator.get("record_ids")
            if isinstance(text_doc_id, str) and isinstance(text_record_ids, list):
                expected_text_ids.setdefault(text_doc_id, set()).update(
                    record_id for record_id in text_record_ids if isinstance(record_id, str)
                )
        visual_locator = locators.get("visual")
        if isinstance(visual_locator, Mapping):
            visual_doc_id = visual_locator.get("doc_id")
            visual_page = visual_locator.get("page")
            if isinstance(visual_doc_id, str) and _is_int(visual_page):
                sampled_visual_pages.setdefault(visual_doc_id, set()).add(visual_page)

    text_records = {
        doc_id: [
            record
            for record in detected.get(doc_id, [])
            if record.get("record_id") in record_ids
        ]
        for doc_id, record_ids in expected_text_ids.items()
    }
    visual_records = {
        doc_id: [
            record
            for record in detected.get(doc_id, [])
            if _is_int(record.get("page")) and record.get("page") in pages
        ]
        for doc_id, pages in sampled_visual_pages.items()
    }
    repo_root = data_dir.parent

    linked = 0
    visual_total = 0
    for records in visual_records.values():
        for record in records:
            visual_total += 1
            crop_path = record.get("crop_path")
            if isinstance(crop_path, str):
                path = Path(crop_path)
                if not path.is_absolute():
                    path = repo_root / path
                if path.is_file():
                    linked += 1

    locator_complete = 0
    locator_total = 0
    for doc_id, record_ids in expected_text_ids.items():
        records_by_id = {
            record.get("record_id"): record
            for record in text_records.get(doc_id, [])
            if isinstance(record.get("record_id"), str)
        }
        for record_id in record_ids:
            locator_total += 1
            candidate_record = records_by_id.get(record_id)
            if candidate_record is not None and _has_source_locator(
                candidate_record, doc_id, source_hashes.get(doc_id)
            ):
                locator_complete += 1
    for doc_id, records in visual_records.items():
        for record in records:
            locator_total += 1
            if _has_source_locator(record, doc_id, source_hashes.get(doc_id)):
                locator_complete += 1

    provenance_total = 0
    provenance_complete = 0
    for records in [*text_records.values(), *visual_records.values()]:
        for record in records:
            for field in ("parts", "actions", "relations"):
                facts = record.get(field, [])
                if not isinstance(facts, list):
                    continue
                for fact in facts:
                    if not isinstance(fact, Mapping):
                        continue
                    provenance_total += 1
                    if _has_fact_provenance(fact.get("evidence")):
                        provenance_complete += 1

    return {
        "page_image_linked": {
            "linked": linked,
            "total": visual_total,
            "accuracy": linked / visual_total if visual_total else None,
        },
        "source_locator_completeness": {
            "complete": locator_complete,
            "total": locator_total,
            "accuracy": (
                locator_complete / locator_total if locator_total else None
            ),
        },
        "fact_provenance": {
            "complete": provenance_complete,
            "total": provenance_total,
            "accuracy": (
                provenance_complete / provenance_total if provenance_total else None
            ),
        },
    }


def _has_source_locator(
    record: Mapping[str, Any],
    doc_id: str,
    source_hash: str | None,
) -> bool:
    return (
        record.get("doc_id") == doc_id
        and isinstance(record.get("record_id"), str)
        and _is_int(record.get("page"))
        and isinstance(record.get("source_path"), str)
        and isinstance(source_hash, str)
        and record.get("source_hash") == source_hash
    )


def _has_fact_provenance(evidence: Any) -> bool:
    if not isinstance(evidence, Mapping):
        return False
    return (
        isinstance(evidence.get("source_path"), str)
        and isinstance(evidence.get("source_hash"), str)
        and _is_int(evidence.get("page"))
        and (
            bool(evidence.get("text_span"))
            or bool(evidence.get("bbox"))
            or bool(evidence.get("crop_path"))
        )
    )


def _release_gate(gold: Mapping[str, Any], metrics: Mapping[str, Any]) -> dict[str, Any]:
    thresholds: dict[str, dict[str, float]] = {
        "step_detection": {"precision": 0.90, "recall": 0.90},
        "new_parts": {"precision": 0.90, "recall": 0.85},
        "counts": {"precision": 0.85, "recall": 0.80},
        "actions": {"precision": 0.85, "recall": 0.80},
        "relations": {"precision": 0.80, "recall": 0.75},
        "step_text_accuracy": {"word_accuracy": 0.85},
        "book_bag_assignment": {"accuracy": 0.90},
        "page_image_linked": {"accuracy": 1.0},
        "source_locator_completeness": {"accuracy": 1.0},
        "fact_provenance": {"accuracy": 1.0},
    }
    unscorable: list[str] = []
    failures: list[str] = []
    for metric_name, fields in thresholds.items():
        metric = metrics.get(metric_name)
        if not isinstance(metric, Mapping):
            unscorable.append(metric_name)
            continue
        for field, threshold in fields.items():
            value = metric.get(field)
            if not isinstance(value, (int, float)):
                unscorable.append(f"{metric_name}.{field}")
            elif value < threshold:
                failures.append(f"{metric_name}.{field} below {threshold:.2f}")

    unsupported = metrics.get("unsupported_populated_facts")
    if not isinstance(unsupported, int):
        unscorable.append("unsupported_populated_facts")
    elif unsupported > 0:
        failures.append("unsupported_populated_facts must be zero")

    adjudication_pending = gold.get("status") != "self_adjudicated" or any(
        case.get("annotation_status") != "self_adjudicated"
        for case in gold.get("cases", [])
        if isinstance(case, Mapping)
    )
    reasons: list[str] = []
    if adjudication_pending:
        reasons.append("second-pass adjudication is pending")
    if unscorable:
        reasons.append(f"unscorable metrics: {', '.join(sorted(set(unscorable)))}")
    if failures:
        reasons.extend(failures)
    if adjudication_pending or unscorable:
        status = "pending"
    elif failures:
        status = "failed"
    else:
        status = "passed"
    return {"status": status, "reasons": reasons}


def _index_by_string(items: Any, identifier_field: str) -> dict[str, Mapping[str, Any]]:
    indexed: dict[str, Mapping[str, Any]] = {}
    if not isinstance(items, list):
        return indexed
    for item in items:
        if not isinstance(item, Mapping):
            continue
        identifier = item.get(identifier_field)
        if isinstance(identifier, str):
            indexed[identifier] = item
    return indexed


def run_cli(argv: Sequence[str] | None = None) -> int:
    """Run EVA-04 scoring and write a diffable JSON report."""
    repo_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description="Evaluate T-040 build-step QA.")
    parser.add_argument(
        "--fixture",
        type=Path,
        default=repo_root / "tests/eval/build_step_qa_10.json",
    )
    parser.add_argument("--data-dir", type=Path, default=repo_root / "data")
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        report = evaluate_build_step_qa(args.fixture, args.data_dir)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"EVA-04 error: {exc}", file=sys.stderr)
        return 2

    now = datetime.now(UTC)
    report["evaluated_at"] = now.isoformat(timespec="seconds")
    report_path = args.report or (
        args.data_dir
        / "reports"
        / f"eval-{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    )
    try:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        print(f"EVA-04 error: cannot write report: {exc}", file=sys.stderr)
        return 2

    status = report["gate"]["status"]
    print(f"EVA-04 {status}: {report_path}")
    return 0 if status == "passed" else 1


def _is_role(part: Any, role: str) -> bool:
    return isinstance(part, Mapping) and part.get("role") == role


def _matches_context_part(
    expected: Mapping[str, Any],
    detected: Mapping[str, Any],
    *,
    detected_record_id: str | None = None,
) -> bool:
    if not _same_source_occurrence(
        expected.get("evidence"),
        detected.get("evidence"),
        detected_record_id=detected_record_id,
    ):
        return False
    expected_concept = expected.get("concept_id")
    detected_concept = detected.get("concept_id")
    if (
        isinstance(expected_concept, str)
        and isinstance(detected_concept, str)
        and expected_concept != detected_concept
    ):
        return False
    expected_dimensions = expected.get("dimensions")
    detected_dimensions = detected.get("dimensions", detected.get("shape"))
    return not (
        isinstance(expected_dimensions, str)
        and isinstance(detected_dimensions, str)
        and expected_dimensions != detected_dimensions
    )


def _part_identity_key(part: Mapping[str, Any]) -> tuple[str | None, tuple[str, ...], str | None]:
    concept_id = part.get("concept_id")
    raw_colours = part.get("colours")
    if isinstance(raw_colours, list):
        colours = raw_colours
    else:
        colour = part.get("colour")
        colours = [colour] if isinstance(colour, str) else []
    normalized_colours = tuple(
        sorted(
            unicodedata.normalize("NFKC", colour).casefold()
            for colour in colours
            if isinstance(colour, str)
        )
    )
    dimensions = part.get("dimensions", part.get("shape"))
    return (
        concept_id if isinstance(concept_id, str) else None,
        normalized_colours,
        dimensions if isinstance(dimensions, str) else None,
    )


def _same_source_occurrence(
    expected: Any,
    detected: Any,
    *,
    detected_record_id: str | None = None,
) -> bool:
    if not isinstance(expected, Mapping) or not isinstance(detected, Mapping):
        return False
    expected_doc = expected.get("doc_id")
    detected_doc = detected.get("doc_id")
    expected_page = expected.get("page")
    detected_page = detected.get("page")
    if (
        expected_doc is not None
        and detected_doc is not None
        and expected_doc != detected_doc
    ):
        return False
    if (
        expected_page is not None
        and detected_page is not None
        and expected_page != detected_page
    ):
        return False
    expected_record_id = expected.get("record_id")
    detected_record = detected.get("record_id")
    if (
        isinstance(expected_record_id, str)
        and isinstance(detected_record, str)
        and expected_record_id != detected_record
    ):
        return False
    if (
        isinstance(expected_record_id, str)
        and detected_record_id is not None
        and expected_record_id != detected_record_id
    ):
        return False

    expected_span = expected.get("text_span")
    detected_span = detected.get("text_span")
    if not isinstance(expected_span, str) or not isinstance(detected_span, str):
        return False
    expected_text = " ".join(_normalized_words(expected_span))
    detected_text = " ".join(_normalized_words(detected_span))
    return bool(expected_text and detected_text) and (
        expected_text in detected_text or detected_text in expected_text
    )
