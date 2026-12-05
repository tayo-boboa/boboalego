# 0015A — Shared Supplemental Registry References in Curriculum Batches

- **Status:** Owner-approved additive follow-up, 2026-12-05.
- **Version:** 0.1
- **Date:** 2026-12-05
- **Depends on:** 0015; T-048; T-055, T-058, T-059; T-071, T-072, T-076,
  T-077, T-078, T-079.
- **Related:** T-013 (unchanged); T-041 (unchanged); T-075 release seam.

## 1. Goal

Make the shared complementary-source registry discoverable from every
curriculum-slide batch without copying its records into every batch or claiming
that a complementary source is aligned to each slide.

The scope is the 138 slides in the intro and Sessions 1–10, across the
intro–Sessions 1–3, Sessions 4/6/7, Sessions 8–10, and Session 5 companion
artifacts.

## 2. Decisions

- Generate additive content-ontology 1.3 artifacts. Keep the approved 1.1
  intro–Sessions 1–3, Sessions 4/6/7, and Sessions 8–10 artifacts unchanged.
- Retain the Session 5 complementary pilot as its own 1.3 artifact; do not
  rewrite the approved `session-5.json` 1.0 pilot.
- Add one typed top-level `supplemental_registry_refs` entry per batch.
- The reference points to stable IDs and schema versions for the source-family
  register, semantic-unit register, page-annotation register, and coverage
  report. It contains no local path or URL.
- Keep all 63 semantic units, 141 page layers, 103 visual regions, and 6
  source-family/9 snapshot records canonical in their existing registries and
  artifacts. Do not copy the 307 supplemental records into each curriculum
  batch.
- A registry reference means “supplemental resources are available”; it is not
  a slide-level or outcome-level alignment.
- No per-slide association is created without a reviewed, evidence-bearing
  crosswalk. No keyword, text-proximity, or shared-skill inference.
- `load_content_ontology` validates and exposes the typed reference but does not
  resolve/load the external artifacts and makes no network call. The T-075
  release seam receives the canonical registry and semantic units separately
  when a consumer explicitly requests complementary resources.
- The new registry reference and `supplemental: needs_review` coverage do not
  change existing eligible/excluded release results.

## 3. Typed reference

`supplemental_registry_refs` is an array of objects containing:

- `registry_id`, `schema_version`;
- `semantic_units_annotation_id`, `semantic_units_schema_version`;
- `page_annotations_id`, `page_annotations_schema_version`;
- `coverage_id`, `coverage_schema_version`;
- sorted `source_family_ids` and `snapshot_ids`.

The reference is metadata only. IDs are stable ontology identifiers, not file
paths. It can be inspected through the public `ContentOntology` result.

## 4. Artifacts

- `data/ontology/intro-sessions-1-3-v1.3.json`
- `data/ontology/sessions-4-6-7-v1.3.json`
- `data/ontology/sessions-8-10-v1.3.json`
- `data/ontology/session-5-complementary.json`

Each new artifact contains one `supplemental` coverage entry with
`status=needs_review`. The three batch siblings have an empty `unit_ids` list
because they reference, rather than duplicate, the shared source units. The
Session 5 companion retains its existing 307 supplemental page/region/semantic
records.

## 5. Determinism, compatibility, and boundaries

- Rebuilds are deterministic and write only the additive 1.3 artifacts.
- Retrieval timestamps, volatile headers, local paths, and URLs are excluded
  from the reference.
- Existing 1.0–1.2 ontologies remain loadable. Registry references are accepted
  only in ontology 1.3.
- Existing batch builders and artifacts remain usable and byte-unchanged.
- Source files, manifest, T-013 ranking/filtering, and T-041 mechanics are
  unchanged.
- The updated artifacts do not contain new crosswalks, learning outcomes,
  session links, or curriculum visual-region annotations.
