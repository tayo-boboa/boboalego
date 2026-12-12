# ADR-0025: Assistance dataset export and replay contract

- **Status:** Accepted
- **Date:** 2026-12-12
- **Map:** #195 — Assistance evaluation, feedback, and trace map
- **Builds on:** ADR-0018 (harness identity), ADR-0019 (run trace), ADR-0022 (thumbs), ADR-0023 (review), ADR-0024 (coach workspace)

## Context

Traces and labels are useful only if they can leave the trace database as a stable, verifiable dataset and feed an offline regression run. T-017 already owns the release gates: golden questions, safety probes, OCR QA, and latency. This decision defines the dataset that T-017 and future tuning consume, and the replay that shows whether behavior changed — without merging the two efforts.

The constraints are strict: no child PII, no cloud service, local-first, 30-day trace retention, deterministic grounding as the source of truth, and no automatic fine-tuning in v1.

## Decision

### Layout

Each export is a directory:

```
data/datasets/assistance-<UTC>-<shorthash>/
  manifest.json
  runs.jsonl
```

- UTC stamp is `YYYYMMDDTHHMMSSZ`; the shorthash is the first 12 hex characters of the record hash root.
- `runs.jsonl` is one canonical JSON object per line — sorted keys, UTF-8, no pretty printing.
- No sharding, compression, or raw database dump.
- Export to a temp directory, compute hashes while writing, write the manifest last, then rename atomically into place.
- Any failure removes the temp directory; a partial dataset is never published.

### Record shape

One record per **response fingerprint**:

```
(harness_id, harness_phase, harness_version, input_hash, output_hash)
```

This matches the review unit from ADR-0023, so repeated identical answers cannot inflate a dataset or a score.

```json
{
  "record_version": 1,
  "dataset_version": "1.0.0",
  "fingerprint": "sha256:...",
  "partition": "regression | reviewed | unreviewed",
  "replayable": true,
  "harness": { "id": "...", "phase": "...", "version": "..." },
  "identity": {
    "request_id": "...",
    "created_at": "...",
    "app_version": "...",
    "code_revision": "...",
    "content_version": "..."
  },
  "request": {
    "route": "...",
    "method": "GET | POST",
    "audience": "...",
    "age_mode": "...",
    "hint_level": 0,
    "modality": "text | voice | null",
    "intent": "...",
    "intent_source": "rule | model | default | null"
  },
  "outcome": {
    "status": "answered | candidates | refused | error",
    "generation_mode": "offline | deterministic | auto",
    "fallback_used": true,
    "fallback_reason": "...",
    "safety_category": "...",
    "error_class": "...",
    "citations": [],
    "evidence": {},
    "plan_id": "...",
    "plan_version": 1
  },
  "performance": {
    "latency_ms": 0,
    "deterministic_ms": 0,
    "model_ms": 0,
    "attempts": [],
    "input_length": 0,
    "output_length": 0,
    "input_tokens": 0,
    "output_tokens": 0,
    "cost_usd": 0.0
  },
  "content": { "input_redacted": "...", "output_redacted": "..." },
  "feedback": { "up": 0, "down": 0, "none": 0 },
  "review": {
    "coach": { "accuracy": 2, "relevancy": 2, "reason": null, "rubric_version": 1 },
    "judge": {
      "accuracy": 2,
      "relevancy": 1,
      "reason": "grounding",
      "model": "...",
      "manifest": "sha256:...",
      "advisory": true
    }
  },
  "occurrence": { "count": 3, "first_seen": "...", "last_seen": "..." },
  "case_ids": []
}
```

- `content` is `null` when text was not captured.
- `partition` is `regression` when the fingerprint matches a checked-in case, `reviewed` when a coach label exists, otherwise `unreviewed`.
- `replayable` is true only when redacted input exists or a checked-in case supplies the input.
- `feedback` counts are aggregated; `none` is occurrences minus votes.
- `review.coach` is the fingerprint's label; `review.judge` is separate and always advisory.
- Fixed enums match ADR-0019. Readers ignore unknown fields; removals or semantic changes bump `schema_version`.

**Never exported:** team, member, or session keys; the HMAC salt; provider request or response payloads; API keys; raw prompts; child names; individual per-child vote rows.

### Manifest

```json
{
  "dataset_version": "1.0.0",
  "schema_version": 1,
  "trace_schema_version": 1,
  "rubric_version": 1,
  "created_at": "...",
  "app_version": "...",
  "code_revision": "...",
  "content_version": "...",
  "filters": { "...": "..." },
  "window": { "from": "...", "to": "...", "retention_days": 30 },
  "record_count": 0,
  "replayable_count": 0,
  "partitions": { "regression": 0, "reviewed": 0, "unreviewed": 0 },
  "harness_versions": { "slide-helper:starter": "..." },
  "contains_content": "none | redacted",
  "feedback_counts": { "up": 0, "down": 0, "none": 0 },
  "files": { "runs.jsonl": "sha256:..." },
  "record_hash_root": "sha256:..."
}
```

`record_hash_root` is the SHA-256 of the ordered per-record hashes, so line reordering is detectable. The reader verifies the file hash and the root before use and fails loudly on mismatch.

### Partitions and splits

There is **no train split in v1**, because nothing is trained. Records are partitioned by label quality:

- `regression` — the fingerprint matches a checked-in case in `tests/eval/assistance/`.
- `reviewed` — a coach label exists.
- `unreviewed` — thumbs or performance only.

If fine-tuning ever arrives, a deterministic SHA-256 bucket of the fingerprint (for example, first byte < 204 → 80/20) can partition train and eval without changing the record shape. Never split by run, time, or child: near-duplicates would leak across sides.

### Replay

Replay is deterministic, offline, and CLI-only.

- No provider calls, no model replay, no live traffic, no cost.
- The dataset records the **source** harness version; replay records the **tested** version and whether they match. A mismatch is labeled `version_drift`, not silently compared.
- Automatic checks: expected status, expected refusal, citation set, evidence locators, and plan version where applicable.
- No fuzzy text equality. Provider-generated runs are replayed against the deterministic baseline and labeled as such.
- Each case ends as `pass`, `fail`, `needs_review`, or `error`.
  - `needs_review` means structure passed but accuracy or relevancy needs a human or the case requires it.
  - `error` means a crash or missing case input.
- The report records expected versus actual, the diff, latency, source and tested versions, and the dataset hash.
- Reports go under `data/reports/`. T-017 owns whether a failure blocks release.

Pinning an old harness version would require old code; the honest contract is to record both versions and make drift visible.

### Relationship to T-017

- The export never merges golden, safety, OCR, or latency suites into the dataset.
- Records reference `case_ids` when their fingerprint matches a regression case; nothing else is shared.
- T-017 keeps the golden and safety sources of truth and owns pass/fail.
- Replay produces a report; T-017 consumes the report and dataset.
- Datasets may contain refusal runs, but safety scoring still comes from the safety probes.

### Retention, deletion, and content

- Export only runs inside the retention window; the manifest records the window.
- Deleted or aged-out runs are absent; exports keep no tombstones.
- Content appears only when captured as `redacted`; the manifest states `contains_content` and marks the export sensitive.
- There is no re-identification and no raw text reconstruction.
- An export is an immutable snapshot: deleting a run later does not rewrite it; a new export excludes it.
- Export files are **not** auto-deleted by the trace sweep. The coach owns cleanup.

### Access and storage safety

- Export only through the coach cookie (`require_coach`) or the local CLI.
- The endpoint returns the server-side path and manifest summary, never a file download.
- `data/datasets/` is gitignored and is not statically served.
- Directory mode `0700`, files `0600`, best effort on Windows.
- No cloud upload, email, or clipboard path; moving a dataset off the laptop is a deliberate coach action.
- The inspector shows path, hash, and record count, not the records.

### Entry points

```
POST /api/coach/datasets/export        # inspector trigger, synchronous and bounded
scripts/export_assistance_dataset.py   # authoritative CLI, same code path, --list, --prune
scripts/replay_assistance.py           # offline replay CLI only
```

- Export logic lives in `src/bioglow/assistance_export.py`; replay comparison shares the module; scripts are thin wrappers.
- The endpoint runs synchronously because volume is small; a timeout returns an error and leaves no partial directory.
- `--list` shows date, size, record count, and content flag.
- `--prune --older-than DAYS` deletes exports only after explicit confirmation; it refuses without it.
- Replay never runs as an HTTP request. There is no dataset deletion from the inspector in v1.

### Versioning

- `schema_version=1` and `record_version=1` start now.
- `dataset_version` starts at `1.0.0` and bumps when filters or content meaning change, not when rows change.
- `trace_schema_version` and `rubric_version` are copied from the source so a dataset is self-describing.
- Additive fields are allowed; removals or semantic changes bump the relevant version.

## Consequences

- T-017 gets a verifiable, self-describing dataset without absorbing trace concerns.
- Dedup by fingerprint keeps counts honest and consistent with coach review.
- Deterministic replay is cheap, offline, and safe; model behavior is compared structurally, not by pretending text can be replayed.
- Hash verification catches a truncated or edited dataset before it feeds a gate.
- Aggregated feedback means no child-level data leaves the laptop.
- Exports outlive trace retention by design, so cleanup is explicit and visible in the manifest.
- The absence of a train split keeps the v1 promise honest and leaves a clean path for later.

## Considered options

- **A single JSON file.** Rejected: streaming and line-level hashing are simpler with JSONL.
- **CSV.** Rejected: nested evidence, attempts, and labels need structure.
- **Compression or sharding.** Rejected: volume is small and plain files stay inspectable.
- **Per-run records.** Rejected: duplicates inflate counts; the review unit is the fingerprint.
- **Per-child votes in the export.** Rejected: unnecessary re-identification risk.
- **A train/eval split now.** Rejected: nothing is trained, and a fake split invites misuse.
- **Live model replay.** Rejected in v1: cost, nondeterminism, and child-data exposure.
- **Pinning old harness code.** Rejected: old behavior is not executable; record drift instead.
- **Merging T-017 suites into the dataset.** Rejected: it would blur the release gate and the dataset.
- **A browser download of the file.** Rejected: it widens the leak surface; the path stays local.
- **Auto-pruning exports with trace retention.** Rejected: deleting a coach's evidence silently is worse than a stale export.
