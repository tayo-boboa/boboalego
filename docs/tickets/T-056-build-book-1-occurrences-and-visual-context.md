# T-056 — Release Book 1 build occurrences and visual context

- **Milestone:** M3
- **Status:** Done — Book 1 step ontology, part occurrences, and typed visual context released
- **GitHub issue:** [#65](https://github.com/tayo-boboa/boboalego/issues/65)
- **Parent:** Spec 0015 / #60
- **Blocked by:** #53 — content ontology 1.1 and batch eligibility seam
- **Spec:** 0015; CORP-07..CORP-14, CORP-19..CORP-24

## What to build

Let a coach or learner retrieve source-grounded part use and installation facts
from Book 1 build steps. Link text steps to scanned visual chunks only when both
source locators support the match.

## Acceptance criteria

- [x] Every Book 1 source step has a coverage state and stable source locator.
- [x] Part occurrences represent actual uses, not mentions, anchors, or spatial
  references alone.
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

- `data/ontology/book1-build-ontology.json` contains all 109 typed Book 1 step records and 69 scanned visual pages with stable page/step/chunk locators.
- `data/ontology/book1-build-occurrences.json` is a 0.3 vocabulary seed with 71 reusable concepts and 159 part occurrences built from counted `uses_part` relations. Relations without a source count are treated as mentions and do not become occurrences.
- Five occurrences keep `concept_id=null` because their source labels are generic (`plate`, `arch`, `tile`, `slope`); their occurrence evidence and quantities remain intact.
- 122 source-stated `place` function claims stay attached to their occurrence and source step. No selection rationales were emitted because the Book 1 text does not state a part-selection purpose.
- 114 typed visual-context links connect text steps to scanned pages with both locators. 95 are reviewed; 19 remain `needs_review` for duplicate step-number pages or OCR-flagged pages 33, 38, 40, and 63.
- Visual page units are accepted as typed visual-context endpoints, extending the existing link contract without adding visual observations or messages.
- `tests/test_book1_build_ontology.py` verifies step coverage, visual locators, link ambiguity, occurrence boundaries, unresolved concepts, counts, function claims, rationale evidence, and batch release.
- `scripts/build_book1_build_ontology.py` deterministically regenerates both artifacts from the typed step records and visual chunks.
