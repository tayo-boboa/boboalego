# T-054 — Populate Bag 7 rationales and project them for retrieval

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#59](https://github.com/tayo-boboa/boboalego/issues/59)
- **Parent:** T-052 / #57
- **Depends on:** T-053
- **Spec:** 0013 v0.2; SPO-18, SPO-20..SPO-27

## What to build

Enable the companion to find and explain source-supported part-selection reasons in the Book 2 Bag 7 Lift Research Device, while retaining source-located installation steps and the Session 5 curriculum connection. The projection feeds the existing hybrid-retrieval path; it does not change ranking.

## Acceptance criteria

- [ ] The Bag 7 pilot uses production source build records and Guide/slide crosswalk evidence; T-045's hand-curated fixture is test reference only.
- [ ] Selection rationales are recorded only where the instructions state or reviewed evidence supports why a part is chosen; other occurrences remain explicitly unresolved or have no rationale claim.
- [ ] Step-to-Session 5 and rationale-to-outcome links cite their own supporting curriculum evidence.
- [ ] Installation answers use source-located actions and relations from the actual step sequence, not generalized free-floating LEGO tips.
- [ ] A deterministic text/metadata projection exposes approved rationale claims through the existing build-step retrieval unit with claim IDs and locators.
- [ ] Retrieval examples can find an explicit rationale (e.g. the motor powering the lift) and return its source step; unsupported rationales remain suppressed.
- [ ] T-041 can consume approved rationale and installation facts under its existing constraints, without new game mechanics.
