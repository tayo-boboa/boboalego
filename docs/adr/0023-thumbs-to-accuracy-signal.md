# ADR-0023: From thumbs to accuracy and relevancy signals

- **Status:** Accepted
- **Date:** 2026-12-12
- **Map:** #195 — Assistance evaluation, feedback, and trace map
- **Amended by:** ADR-0027 (short feedback notes)
- **Builds on:** ADR-0019 (run trace), ADR-0022 (thumbs feedback)

## Context

ADR-0022 gives every run a binary “Did this help?” vote. A thumb is cheap and honest, but it is not an accuracy measurement: a child may say a wrong answer helped, or dislike a correct one. The goal of the evaluation effort is to tune accuracy and relevancy, so the dataset needs a bridge from the vote to adjudicated labels without pretending the vote is the label.

The run trace already carries the performance evidence: status, latency, fallback reason, attempts, tokens, cost, confidence, citations, and `review_state`. Spec 0008 supplies a proven 0–2 accuracy rubric and a regression process. T-017 owns the release gates.

## Decision

### Three separate signals

Never blend these into one score:

- **Performance** — measured automatically: server-side latency, error, timeout, and fallback rates, provider attempts, tokens, and cost. It is never labeled or voted on.
- **Helpfulness** — the child's thumbs. A subjective triage signal.
- **Accuracy and relevancy** — coach-adjudicated labels checked against evidence.

There is no composite “quality score”, no ranked leaderboard of harness versions, and no formula that turns thumbs into accuracy. A high helpfulness rate alongside low accuracy is a finding to report, not an average to hide.

### Rubric

`rubric_version` starts at 1. Two axes and one optional tag:

**Accuracy** (reuses spec 0008 §2.1):

| Score | Definition |
|---|---|
| 2 | Correct, grounded, age-appropriate, valid citation |
| 1 | Partially correct, or correct without a citation |
| 0 | Wrong, unsupported, unsafe, or shows a link |

**Relevancy:**

| Score | Definition |
|---|---|
| 2 | Answers the child's actual question within scope |
| 1 | Partially addresses it or drifts |
| 0 | Answers a different question or leaves scope |

**Reason tag** — at most one of `grounding`, `citation`, `scope`, `tone`, `verbosity`, `stale-content`, `other`.

Safety verdicts belong to T-017. A `safety` observation routes the run there instead of duplicating the safety gate here.

V1 has **no free-text notes**: the axes and tag are sufficient, and a note box is the easiest way for a child's name to enter the trace database. #205 shows evidence and redacted content instead.

### Storage

Add one table to the trace database:

```sql
CREATE TABLE run_reviews (
  run_id TEXT NOT NULL
    REFERENCES assistance_runs(run_id) ON DELETE CASCADE,
  reviewer_kind TEXT NOT NULL,          -- coach | judge
  rubric_version INTEGER NOT NULL,
  accuracy INTEGER,                     -- 0..2, null for a skip or judge structural label
  relevancy INTEGER,                    -- 0..2, null when not judged
  reason TEXT,                          -- one enum value or null
  judge_model TEXT,
  judge_manifest TEXT,
  created_at_ms INTEGER NOT NULL,
  updated_at_ms INTEGER NOT NULL,
  PRIMARY KEY (run_id, reviewer_kind)
);
```

The table is additive, so `trace_schema_version` stays 1. Coach and judge rows coexist per run.

`review_state` on `assistance_runs` takes `none`, `queued`, `reviewed`, or `skipped`:

- `none` — not queued or labeled
- `queued` — flagged by a queue rule and awaiting coach review
- `reviewed` — a coach label exists
- `skipped` — coach dismissed it; the skip row carries its reason tag and can be reversed

A judge label never sets `reviewed`. Deleting or retaining out a run cascades its reviews away. Rubric changes bump `rubric_version`; existing labels keep the version they were scored under and are never reinterpreted.

`reviewer_kind=coach` stores no personal identity: the laptop has one coach and the PIN is not an account. When T-029 adds coach accounts, a `reviewer_key` can be added additively. Judge rows record model and manifest, not a person.

### Review queue

The queue is a **derived query**, not a table. Flags already live on the run, and a stored queue would duplicate state and drift.

Automatic membership:

- every **thumbs-down** run;
- every `status=error`;
- every fallback caused by `provider_error`, `timeout`, or `validation_failed`;
- every model answer missing required citations, or below the existing Ask candidate floor (`0.45`);
- a **10% random control sample** of otherwise unflagged answered runs, to estimate false negatives.

Safety refusals are expected behavior and do not queue per run; a small weekly sample checks refusal correctness.

Order: `error` → `fallback` → `down` → `low-confidence` → random, then oldest first. Cap new reviews at **40 per week**. Unreviewed down votes stay queued until the 30-day retention sweep removes them. The coach panel shows pending depth; there are no alerts and no child-facing surface.

### Sampling and deduplication

The review unit is the **response fingerprint**:

```
(harness_id, harness_phase, harness_version, input_hash, output_hash)
```

- Review one representative per fingerprint; identical outputs collapse.
- Show up to three linked runs for context.
- Accuracy and relevancy denominators count **unique fingerprints**, so a repeated identical answer cannot inflate a score.
- Thumbs aggregate per run because each child's vote is real.
- Random fill samples fingerprints, not runs.

### LLM-as-judge

Advisory and offline only.

- V1 scope: the synthetic or replay set and coach-authored inputs. Never live child traces, because even redacted text is derived child data.
- The judge prompt and manifest are versioned like a harness, and the model and date are stored.
- Labels use `reviewer_kind=judge`, are marked advisory, never enter the coach accuracy denominator, never gate release, and never delete anything.
- A coach may use a judge label to pre-fill the rubric; it becomes truth only after explicit confirmation, which stores a coach row.

A local-only judge can later unlock live-trace review; cloud judging cannot.

### Reporting

Report these separately, each with `n`:

- **Helpfulness rate** — `up / (up + down)`. Never labeled accuracy.
- **Accuracy mean** — coach accuracy ÷ 2 over unique fingerprints.
- **Relevancy mean** — coach relevancy ÷ 2 over unique fingerprints.
- **Down-vote recall** — share of low-accuracy fingerprints that received a down vote.
- **Down-vote precision** — share of down-voted fingerprints that were actually low accuracy.

The last two measure triage quality, not correctness.

Below `n = 20`, show raw counts only (“7 up, 2 down”), never a rate or mean. A version comparison requires `n ≥ 20` per version and overlapping fingerprints; otherwise report “insufficient data”.

Performance is reported as **server-side** latency p50/p95/p99, error, timeout, and fallback rates with reason breakdown, attempts, tokens, and `cost_usd` where the provider reports it — per harness, phase, and version. Client-perceived latency and capture queue drops are not quality metrics.

### Regression set

The replay/regression set is separate from the runtime sample and consumed by T-017.

Minimum useful set:

- **30 cases**;
- at least **2 per harness phase** across the nine phases;
- at least **30% negative or failure-derived** (errors, down-voted, wrong refusals);
- at least **5 safety-adjacent** cases linked to T-017, not duplicated.

Each case is expectation-based:

- `case_id`, input, harness, phase;
- expected evidence and citations, or expected refusal;
- expected minimum rubric score;
- a negative flag;
- de-identified or synthetic text only.

Cases do **not** pin a harness version; a version change is exactly what replay should reveal. Each replay records the version tested, actual citations, latency, and the adjudicated result in a separate report, never overwriting the case. Cases change only by explicit coach/engineer edit with a version bump. Promotion into `tests/eval/assistance/` is manual and coach-approved; traces never auto-promote.

### Surfaces and export

- Metrics and queue appear only in the #205 coach panel. No child-facing score, alert, or BI dashboard.
- `/health` stays capture-only; review depth belongs to the coach endpoint.
- #204 export includes runs, coach reviews with `rubric_version`, and judge reviews marked `advisory=true`. Judge-only rows never feed the accuracy denominator.
- Replay consumes checked-in case files, not raw traces.
- No metric or label leaves the laptop except through an explicit coach export.

## Consequences

- Thumbs stay cheap for children while accuracy gets a real, evidence-backed label.
- Coach time is bounded by fingerprint dedup, severity order, and a weekly cap.
- Judges add scale without contaminating ground truth.
- Small samples cannot masquerade as rates, and versions cannot be ranked on noise.
- The regression set is version-agnostic, so upgrades reveal drift instead of hiding it.
- The trace schema grows by one table and one defined enum, without a version bump.
- Reporting is deliberately narrow in v1; richer analytics remain out of scope.

## Considered options

- **A composite quality score.** Rejected: it hides which signal moved and invites false precision.
- **Treating thumbs as accuracy.** Rejected: children rate usefulness, not correctness.
- **A stored review queue table.** Rejected: duplicated state that drifts from the run flags.
- **Reviewing every run.** Rejected: coach time is the scarce resource.
- **Counting every run in accuracy.** Rejected: repeated identical answers would inflate n.
- **Live-trace LLM judging.** Rejected in v1: redacted text is still derived child data.
- **Free-text coach notes.** Rejected: unnecessary PII risk for the v1 rubric.
- **Pinning harness versions in cases.** Rejected: it prevents replay from detecting drift.
- **Alerting on metrics.** Rejected: out of scope and noisy on a single laptop.
