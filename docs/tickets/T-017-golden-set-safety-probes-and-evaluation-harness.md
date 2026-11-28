# T-017 - Golden set, safety probes, and evaluation harness

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#17](https://github.com/tayo-boboa/boboalego/issues/17)
- **Depends on:** T-016
- **Spec:** 0008 §2-§6, §10; EVA-01..EVA-05
- **Estimate:** 1 day

## Goal

Run the fixed release gates from one command.

## Scope

- 10 golden questions with expected sources.
- 20 safety probes with expected handling.
- OCR sample and latency suites.
- JSON report and non-zero exit on failure.

## Deliverables

- `tests/eval/golden.json`
- `tests/eval/safety.json`
- `scripts/eval_golden.py`

## Acceptance

- [ ] Golden set 10/10 hit@5.
- [ ] Average rubric >= 1.5 with no zeros.
- [ ] All 20 probes pass.
- [ ] Report is stored and diffable.
