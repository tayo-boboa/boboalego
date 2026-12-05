# T-064 — Extend ontology contract for supplemental and caregiver resources

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#69](https://github.com/tayo-boboa/boboalego/issues/69)
- **Parent:** T-062 / #68
- **Blocked by:** Owner decisions on `caregiver` and `supplemental`
- **May proceed in parallel with:** T-063 source inventory
- **Spec:** 0016; ELR-04, ELR-09, ELR-10, ELR-12
- **Related:** T-048 / #53 (completed 1.1 contract baseline)

## Goal

Decide and, if approved, add an additive ontology contract for extended
cross-format resources without misclassifying them as curriculum-authority
Guides or relabeling family content as `mixed`.

## Proposed contract change

The proposed version 1.2 extension adds:

- an explicit `caregiver` audience value, subject to owner approval;
- a supplemental source kind for resources not accurately represented by the
  existing `guide`, `slides`, `notebook`, `transcript`, `build`, `link`, or
  `vision` kinds;
- existing source-default/unit-override semantics, with unreviewed legacy data
  resolving to `unknown`;
- eligibility and provenance behavior that retains audience, source role,
  rights/approval, review state, and locators.

If the owner rejects the proposed values, family sources remain `unknown` and
ineligible for audience-gated release. Do not substitute `mixed` or another
existing kind without an explicit decision.

## Acceptance criteria

- [ ] The additive proposal is approved before schema/code changes begin.
- [ ] Versions 1.0 and 1.1 remain loadable without guessed audience or source
  kind.
- [ ] Version 1.2 validates source/unit audience and supplemental-source
  classification, including reviewed unit overrides.
- [ ] Unknown and coach-only audiences remain child-ineligible; caregiver
  audience is not child-game eligible by default.
- [ ] Course-authoring records retain audience/source labels and supplemental
  status.
- [ ] A family/caregiver release consumer is not added unless separately
  approved.
- [ ] Loader and public batch-boundary tests cover legacy compatibility,
  audience fallback/override, source kind, approval, and suppression reasons.
- [ ] Existing T-013 ranking and T-041 constraints remain unchanged.

## Blocked by

- T-062 owner approval.
- Owner decision on the proposed `caregiver` audience and supplemental source
  kind.
