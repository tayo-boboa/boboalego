# T-056 — Release Book 1 build occurrences and visual context

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#65](https://github.com/tayo-boboa/boboalego/issues/65)
- **Parent:** Spec 0015 / #60
- **Blocked by:** #53 — content ontology 1.1 and batch eligibility seam
- **Spec:** 0015; CORP-07..CORP-14, CORP-19..CORP-24

## What to build

Let a coach or learner retrieve source-grounded part use and installation facts
from Book 1 build steps. Link text steps to scanned visual chunks only when both
source locators support the match.

## Acceptance criteria

- [ ] Every Book 1 source step has a coverage state and stable source locator.
- [ ] Part occurrences represent actual uses, not mentions, anchors, or spatial
  references alone.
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
