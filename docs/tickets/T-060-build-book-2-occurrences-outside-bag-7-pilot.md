# T-060 — Release Book 2 build occurrences outside the Bag 7 pilot

- **Milestone:** M3
- **Status:** Todo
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

- [ ] Every Book 2 build step is accounted for; steps in the existing Bag 7
  pilot are referenced, not duplicated.
- [ ] Part occurrences represent actual uses and retain source locators.
- [ ] The existing part registry is reused; unresolved concept identity does
  not erase occurrence evidence.
- [ ] Function-in-build, actions, relations, and installation facts remain
  attached to their source steps.
- [ ] Selection rationales are emitted only for explicit source purposes or
  coach-reviewed explanations with exact evidence.
- [ ] Repeated parts are grouped only when the source supports the shared count
  and action.
- [ ] Text-to-visual links retain both locators and distinguish
  instruction-derived context from visual review.
- [ ] Uncertain matches and source conflicts remain `needs_review`.
- [ ] Eligible records pass through the public batch boundary without changing
  T-013 ranking or T-041 constraints.
