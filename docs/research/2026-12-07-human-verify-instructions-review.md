# Human-verify instructions review — semantic and ontology enrichment

- **Date:** 2026-12-07
- **Status:** review note, not an implementation; `needs_review`; no rights decision.
- **Inputs:** `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/lego-education-grades-2-5/human-verify-instructions/`, `docs/research/2026-12-06-supplement-build-parts-and-substitutes.md`, and the `2026-12-07-parts-extraction-*` pilot/batch/page-level notes and CSVs.
- **Rights:** LEGO Education material remains local, private, non-commercial use only. Do not commit source PDFs or page images. This note does not approve redistribution or child-facing release.

## 1. What was uploaded

| Layer | Count | Notes |
|---|---:|---|
| Human-verify Markdown guides | **38 files** | 37 unique builds; one duplicate/expanded pair for Gears |
| Guide pages covered | **938 file pages / ~907 unique** | page-by-page, including covers/reference pages |
| Assembly-verification sections | **~716 unique** | human-written checks, not source-printed instructions |
| “Pieces needed” bullets | **616** | 395 unique visual piece descriptions |
| Candidate part rows | **1,185** | 38 builds, from pilot + batch 2 + batch 3 + page-level passes |
| Part-card substitutes | **30 part cards / 62 substitute lines** | function-preserving, function-approximating, cosmetic |
| Book 2 inventory transcription | **277 rows / 278 element IDs** | matches the 277-element main inventory |

Confidence of the 1,185 candidate rows:

| Confidence | Rows |
|---|---:|
| exact | 457 |
| probable | 629 |
| uncertain | 38 |
| unresolved | 59 |
| n/a | 2 |

“Exact” means catalogue-resolved and visually plausible, not owner-approved.

## 2. Coverage against the 38-build target

The target is 30 core + 8 requested additions. The guides cover **33 of 38 target builds** plus four core-session guides (Book 1, Book 2 inventory, Animal Alarm, Treehouse Camp).

| Target group | Covered | Missing |
|---|---:|---|
| P1 — five supplemental builds | 4 | **Weightlifter** |
| P2 — same unit/book | 2 | **Race Car**, **Free Throw**, **Bobsled**, **Gravity Car Derby** |
| P3 — mechanism units | 19 | none |
| Requested additions | 8 | none |
| **Total** | **33 / 38** | **5 missing** |

The five missing builds already have candidate part rows in the 2026-12-07 extraction files, but not the page-by-page human-verify guides.

Newest three guides:

- `U5L1-building-guide.md` — Good Morning Machine, 12 pages.
- `U5L2-building-guide.md` — Big Little Helper, 31 pages.
- `winning-goal-building-guide.md` — Winning Goal, 24 pages.

All three have one “Pieces needed” section and one assembly-verification section per page.

Extra guides outside the 38 target:

- `bioglow-book-1-building-guide.md` — 64 pages.
- `bioglow-book-2-inventory-guide.md` — 5 pages, 277 inventory rows.
- `animal-alarm-building-guide.md` — 28 pages.
- `tree-camphouse-building-guide.md` — 21 pages.

Duplicate/expanded pair:

- `gears-principle-building-guide.md` and `gears-principle-building-guide-expanded.md` both cover the 31-page Gears booklet; choose one canonical guide and record the other as a variant.

## 3. What this can enrich

### 3.1 Build-step knowledge

Each guide page already has the shape of a canonical build-step record:

- page and step number;
- pieces needed with quantities;
- image orientation and surrounding context;
- numbered building instructions;
- assembly verification;
- occasional safety notes.

This is the strongest enrichment: it turns the 5-build, page-level `supplement-build-annotations.json` into a **33-build, human-written instruction layer** with verification checks. It also upgrades the derived S3/S4/Book 1 diagram pages from image inference to human descriptions.

Proposed artifact: `data/ontology/supplement-build-knowledge.json` with one record per build page:

```json
{
  "build_id": "supplement-fast-lane",
  "family_id": "CORPUS-010",
  "source_id": "U2L1",
  "page": 1,
  "step": "1",
  "title": "Prepare the programmable hub",
  "pieces_needed": [
    {"label": "yellow-and-white two-port hub", "quantity": 1, "candidate_design_id": "67351", "confidence": "probable"}
  ],
  "orientation": "…",
  "instructions": ["…"],
  "assembly_verification": ["…"],
  "safety_notes": [],
  "guide_path": "…/U2L1-building-guide.md",
  "claim_type": "derived",
  "description_method": "human",
  "review_state": "needs_review",
  "rights_status": "pending"
}
```

Keep `claim_type=derived` because the guide is a human interpretation of the illustration, not the source text. The owner can later promote selected pages to `reviewed`.

### 3.2 Part occurrences and candidate BOMs

The 1,185 rows give page-level or build-level part candidates. They can populate a normalized part-occurrence layer:

- `build_id`, `page`, `quantity`, `visual_piece`, `candidate_design_id`, `candidate_name`, `candidate_colour`, `confidence`, `note`;
- one row per candidate, never one silently chosen part;
- confidence maps to the existing bands: exact/probable → high candidate, uncertain → candidate, unresolved → queue;
- link each row to the build page and the main inventory element when possible.

Proposed artifact: `data/ontology/supplement-build-parts.json`.

This directly enriches:

- `part-image-candidates.json` — new supplement occurrences and candidates;
- `_vocabulary.seed.json` — new design IDs, colours, categories, aliases;
- the matching review queue — unresolved rows become explicit work;
- the answer builder — “which parts does this build use?” can return candidates with confidence and citations.

### 3.3 Substitution graph

The dossier’s 30 part cards and 62 substitute lines define a safe substitution layer:

- relation type: `function_preserving`, `function_approximating`, `cosmetic`, `not_allowed`;
- constraints (width/height, clutch, underside, colour, print, mechanism);
- evidence and confidence;
- `requires_coach_confirmation: true`.

Proposed artifact: `data/ontology/part-substitutions.json`.

This fills the current `substitutes: unavailable_until_reviewed` gap. It must never auto-swap a part; it only offers reviewed candidates after the hard inventory gate.

### 3.4 Corpus and build-map reconciliation

For each covered build, the guides supply:

- canonical build title and descriptive subtitle;
- source PDF, page count, page order;
- build/unit/product;
- guide path and verification status.

This can fill the `build_source_id`/page-range gaps in `grades-2-5-corpus-register.json` and the `shortlist`/`build` fields in `building-instruction-registry.json`.

The Book 2 inventory guide is especially valuable: **277 rows / 278 element IDs** can reconcile the 277-element main manifest and the printed inventory, including element IDs that the current vocabulary seed lacks.

### 3.5 Verification, safety, and facilitation

The ~716 unique assembly-verification sections become coach assistance such as:

- “Check that all four green connectors are seated.”
- “The magenta cap should be horizontal across both tower columns.”
- “Do not aim the catapult at faces.”

These are **verification checks**, not source-printed steps. Suggested claim type: `verification_check`, `description_method=human`, `review_state=needs_review`, coach-only until reviewed. Safety notes map to `safety_profile` and `facilitation_moves`.

### 3.6 Visual and diagram records

The guides can replace or supplement image-derived `what_it_shows` for:

- Session 3 Animal Alarm (28 pages);
- Session 4 Treehouse Camp (21 pages);
- Book 1 (64 pages);
- the 30 supplement builds.

They are still descriptions of the illustration, not a new source of truth, but they are much stronger evidence than the current generic page-order records.

## 4. Conflicts, gaps, and cautions

1. **Five target builds lack human guides.** Parts data exists; page-level instruction data does not.
2. **Guide filenames are inconsistent.** Some use `U2L1`, some use descriptive names (`happy-traveller`, `junior-pingball`), and some lack a `Source:` line. A canonical build-ID map is required before ingestion.
3. **Duplicates and expanded guides.** Gears has two files; Literary Randomizer has an expanded guide. Pick one canonical record per build.
4. **Descriptive part names are not element IDs.** The guides use phrases such as “green 2 × 8 plate”; the 1,185 candidate rows are the bridge, and 59 rows remain unresolved.
5. **Exact is not approved.** Even `exact` rows are catalogue-resolved, not owner-reviewed. All remain `needs_review`.
6. **The guides are visual inferences.** Several state they are not physically tested. Record `verification_status: human_written_not_physically_tested` rather than implying source truth.
7. **No code/program behavior.** The guides describe construction only. Programming behavior must continue to come from slides/lesson sources, not be invented from these guides.
8. **Rights stay pending.** The guides are derivative of LEGO Education material. Keep them coach-only and local until a separate rights decision.
9. **Book 2 inventory has 278 unique IDs for 277 rows.** One ID may be duplicated or a row may contain two IDs. Reconcile before treating it as a one-to-one manifest.

## 5. Proposed ontology shape

Recommended: keep schema 1.4 stable and add **sidecar artifacts** first, then promote fields into schema 1.5 only after review.

| Artifact | Purpose | Review state |
|---|---|---|
| `supplement-build-knowledge.json` | per-build page instructions, pieces, orientation, verification, safety | `needs_review` |
| `supplement-build-parts.json` | normalized 1,185 candidate rows | `needs_review` |
| `part-substitutions.json` | safe substitute edges and constraints | `needs_review` |
| `book2-inventory-reconciliation.json` | 277-row inventory vs main manifest | `needs_review` |
| `grades-2-5-corpus-register.json` (update) | guide paths, page counts, build IDs, coverage | candidate |

If schema 1.5 is preferred, the additive fields would be:

- `build_id`, `guide_path`, `guide_page_count`;
- `pieces_needed` (quantity, label, candidate design ID, confidence);
- `assembly_verification` (claim-level checks);
- `safety_notes`;
- `verification_status`;
- `substitute_edges` on part concepts.

## 6. Wayfinder decisions to take next

1. **Canonical build identity** — assign one `build_id` per 38 target build and map all 38 guides, including the 5 missing builds.
2. **Guide review state** — decide whether the uploader’s human verification is `reviewed` or `needs_review` until owner sign-off.
3. **Part-row confidence** — decide how exact/probable/uncertain/unresolved map to the existing 0.45/0.8 candidate bands.
4. **Substitute policy** — confirm that no substitution is automatic and every substitute requires coach confirmation.
5. **Schema vs sidecar** — choose sidecar-first or schema 1.5.
6. **Visual reconciliation** — decide whether human guide descriptions replace or supplement the #136/#138 derived `what_it_shows`.
7. **Rights** — keep pending; no redistribution or child-facing release.
8. **Acceptance** — add golden questions for exact build/page, parts candidates, substitutes, and verification checks.

## 7. Bottom line

This upload materially enriches the semantic and ontology layer in four ways:

1. It supplies **human-written page instructions and verification checks** for 33 of the 38 supplement builds.
2. It supplies **1,185 candidate part rows** across all 38 builds, with confidence and unresolved rows.
3. It supplies a **substitution graph** with 30 part cards and 62 substitute lines.
4. It supplies a **277-row Book 2 inventory transcription** that can reconcile the main manifest.

It does **not** complete the 38-build guide set: **5 builds still lack human-verify guides**. It also does not approve part identities, substitutes, rights, or release. The next productive step is to define canonical build IDs and normalize the 1,185 rows into a review-gated build-parts artifact.
