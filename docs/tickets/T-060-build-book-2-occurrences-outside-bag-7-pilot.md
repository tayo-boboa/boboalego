# T-060 — Release Book 2 build occurrences outside the Bag 7 pilot

- **Milestone:** M3
- **Status:** Done — Book 2 non-pilot steps, occurrences, and sub-build-aware visual context released
- **GitHub issue:** [#66](https://github.com/tayo-boboa/boboalego/issues/66)
- **Parent:** Spec 0015 / #60
- **Blocked by:** #53 — content ontology 1.1 and batch eligibility seam
- **Reuse:** #59 — Bag 7 rationale pilot
- **Spec:** 0015; CORP-07..CORP-14, CORP-19..CORP-24

## What to build

Let a coach or learner retrieve source-grounded part use and installation facts
from the Book 2 build steps that the Bag 7 pilot does not already cover. Reuse
the pilot records; do not duplicate or overwrite them.

## Acceptance criteria

- [x] Every Book 2 build step is accounted for; steps in the existing Bag 7
  pilot are referenced, not duplicated.
- [x] Part occurrences represent actual uses and retain source locators.
- [x] The existing part registry is reused; unresolved concept identity does
  not erase occurrence evidence.
- [x] Function-in-build, actions, relations, and installation facts remain
  attached to their source steps.
- [x] Selection rationales are emitted only for explicit source purposes or
  coach-reviewed explanations with exact evidence.
- [x] Repeated parts are grouped only when the source supports the shared count
  and action.
- [x] Text-to-visual links retain both locators and distinguish
  instruction-derived context from visual review.
- [x] Uncertain matches and source conflicts remain `needs_review`.
- [x] Eligible records pass through the public batch boundary without changing
  T-013 ranking or T-041 constraints.

## Progress

- `data/ontology/book2-build-ontology.json` covers 213 non-Bag-7 Book 2 step records. The 12 Bag 7 pilot step records are referenced in coverage and were not duplicated.
- 136 unique scanned visual page units remain after deduplicating repeated visual chunk IDs. Their locators include page, step, and inferred sub-build.
- 249 text-to-visual links are sub-build-aware and retain both locators: 151 reviewed, 98 `needs_review` for multiple candidate pages or OCR-flagged pages 4, 14, 46, 47, 48, 49, 55, 57, and 58.
- `data/ontology/book2-build-occurrences.json` is a 0.3 seed with 88 concepts and 188 part occurrences built only from counted `uses_part` relations.
- Three occurrences retain `concept_id=null` for generic source labels; occurrence evidence and quantities remain intact. Five repeated uses keep source-supported quantities greater than one.
- 167 source-stated `place` function claims stay attached to their occurrence and step. No selection rationales were emitted because the text does not state a part-selection purpose.
- Duplicate step records and visual chunk IDs in the source extraction were deduplicated deterministically before building the batch.
- `tests/test_book2_build_ontology.py` verifies Bag 7 exclusion, step accounting, visual/sub-build locators, link ambiguity, occurrence boundaries, unresolved concepts, counts, claims, rationale absence, and batch release.
- `scripts/build_book2_build_ontology.py` deterministically regenerates both artifacts.
