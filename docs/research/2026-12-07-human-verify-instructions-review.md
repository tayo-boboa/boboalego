# Human-verify instructions review — semantic and ontology enrichment

- **Date:** 2026-12-07
- **Status:** implemented; owner-cleared for child-facing use, publication, download, and redistribution.
- **Inputs:** `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/lego-education-grades-2-5/human-verify-instructions/`, `docs/research/2026-12-06-supplement-build-parts-and-substitutes.md`, and the `2026-12-07-parts-extraction-*` pilot/batch/page-level notes and CSVs.
- **Rights:** LEGO Education material remains local, private, non-commercial use only. Do not commit source PDFs or page images. This note does not approve redistribution or child-facing release.

## 1. What was uploaded

| Layer | Count | Notes |
|---|---:|---|
| Human-verify Markdown guides | **43 files** | 42 unique builds; one duplicate/expanded pair for Gears; one book-level Book B guide |
| Guide pages covered | **1,118 file pages / ~1,011 unique** | page-by-page; the complete Book B guide overlaps the four separate Book B guides |
| Assembly-verification sections | **949** | human-written checks, not source-printed instructions |
| “Pieces needed” bullets | **857** | 559 unique visual piece descriptions |
| Candidate part rows | **1,185** | 38 builds, from pilot + batch 2 + batch 3 + page-level passes |
| Part-card substitutes | **30 part cards / 62 substitute lines** | function-preserving, function-approximating, cosmetic |
| Book 2 inventory transcription | **277 rows / 277 unique element IDs** | exact match to the 277-element main inventory |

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

The target is 30 core + 8 requested additions. The guides now cover **all 38 target builds**, plus four core-session guides (Book 1, Book 2 inventory, Animal Alarm, Treehouse Camp).

| Target group | Covered | Missing |
|---|---:|---|
| P1 — five supplemental builds | 5 | none |
| P2 — same unit/book | 6 | none |
| P3 — mechanism units | 19 | none |
| Requested additions | 8 | none |
| **Total** | **38 / 38** | **none** |

The five newest guides are:

- `BricQ-Race-Car.md` — Race Car, pages 4–18.
- `BricQ-Free-Throw.md` — Free Throw, pages 20–38.
- `BricQ-Bobsled-Building-Guide.md` — Bobsled, pages 40–66.
- `BricQ-Gravity-Car-Derby.md` — Gravity Car Derby, pages 88–102.
- `ELR-068-complete.md` — the complete 104-page Book B, including **Weightlifter pages 68–87**.

Coverage caveat: **Weightlifter has no dedicated guide**; it is covered in `ELR-068-complete.md`. The four other BricQ builds have both a dedicated guide and the complete Book B guide.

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

This is the strongest enrichment: it turns the 5-build, page-level `supplement-build-annotations.json` into a **38-build, human-written instruction layer** with verification checks. It also upgrades the derived S3/S4/Book 1 diagram pages from image inference to human descriptions.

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
  "review_state": "reviewed",
  "rights_status": "provided"
}
```

Keep `claim_type=derived` because the guide is a human interpretation of the illustration, not the source text. The owner can later promote selected pages to `reviewed`.

### 3.1a Semantic extraction contract

The guides must not be ingested as prose only. Each page or step must yield structured fields for the semantic layer:

| Layer | Required fields | Semantic use |
|---|---|---|
| Parts | piece label, quantity, colour, shape/dimensions, candidate design ID, confidence, unresolved reason | part occurrences, BOM candidates, substitutes |
| Visual representation | `what_it_shows`, visual type (model / subassembly / inset / preview / reference), visible components, new components, component roles | visual units and “which image shows …” retrieval |
| Orientation | view type, view direction, fixed landmarks, rotation instruction, visible faces, hidden/obscured parts | orientation-aware coaching and visual retrieval |
| Spatial action | action, target location, reference landmark, before state, after state | step instructions and step-to-step reasoning |
| Verification | assembly check, failure mode, check scope | coach verification claims |
| Safety | safety note, hazard, constraint | safety profile and facilitation |
| Provenance | guide path, source PDF, PDF page, printed page, step, span, review state, rights | citation and release gates |

The key rule: **orientation and visual representation are structured facts, not free-text sentences.** “Turn the model over”, “the underside faces up”, “the far-left corner is free”, and “the new piece is the magenta bracket” must each be recoverable as fields. Otherwise the semantic layer cannot answer orientation or part questions without re-reading the prose.

This contract is decision **D11** in map #139.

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

The Book 2 inventory guide is especially valuable: **277 rows / 277 unique element IDs** reconcile exactly with the 277-element main manifest and the printed inventory, including element IDs that the current vocabulary seed lacks. See `data/ontology/book2-inventory-reconciliation.json`.

### 3.5 Verification, safety, and facilitation

The 949 assembly-verification sections become coach assistance such as:

- “Check that all four green connectors are seated.”
- “The magenta cap should be horizontal across both tower columns.”
- “Do not aim the catapult at faces.”

These are **verification checks**, not source-printed steps. Suggested claim type: `verification_check`, `description_method=human`, `review_state=reviewed`, child-facing and coach-visible. Safety notes map to `safety_profile` and `facilitation_moves`.

### 3.6 Visual and diagram records

The guides can replace or supplement image-derived `what_it_shows` for:

- Session 3 Animal Alarm (28 pages);
- Session 4 Treehouse Camp (21 pages);
- Book 1 (64 pages);
- the 38 supplement builds.

They are still descriptions of the illustration, not a new source of truth, but they are much stronger evidence than the current generic page-order records.

## 4. Conflicts, gaps, and cautions

1. **Coverage is complete at the target level, but not uniform.** Weightlifter has no dedicated guide; it is covered inside `ELR-068-complete.md`. The four other Book B builds have both a dedicated guide and the complete guide.
2. **Guide filenames are inconsistent.** Some use `U2L1`, some use descriptive names (`happy-traveller`, `junior-pingball`), and some lack a `Source:` line. A canonical build-ID map is required before ingestion.
3. **Duplicates and expanded guides.** Gears has two files; Literary Randomizer has an expanded guide; the complete Book B guide overlaps the four dedicated Book B guides. Pick one canonical record per build and keep the others as variants.
4. **One guide uses a different structure.** `BricQ-Bobsled-Building-Guide.md` is step-level (`## Step N`, `**Parts:**`, `Purpose and check`, page index) rather than page-level (`### Page`, `Pieces needed`, `Assembly verification`). The ingestion parser must support both shapes.
5. **Descriptive part names are not element IDs.** The guides use phrases such as “green 2 × 8 plate”; the 1,185 candidate rows are the bridge, and 59 rows remain unresolved.
6. **Exact rows are owner-verified.** Every part row is now `review_state=reviewed` and `rights_status=provided`; confidence bands still describe catalogue certainty.
7. **The guides are visual inferences.** Several state they are not physically tested. Record `verification_status: human_written_not_physically_tested` rather than implying source truth.
8. **No code/program behavior.** The guides describe construction only. Programming behavior must continue to come from slides/lesson sources, not be invented from these guides.
9. **Rights are cleared.** The owner cleared the guides, derived semantics, source PDFs, page images, and part images for child-facing use, publication, download, and redistribution. Attribution is required.
10. **Book 2 inventory reconciles exactly.** The 277 transcribed rows map one-to-one to the 277-element main manifest, with no duplicates, missing IDs, or quantity mismatches. See `data/ontology/book2-inventory-reconciliation.json`.

## 5. Proposed ontology shape

Recommended: keep schema 1.4 stable and add **sidecar artifacts** first, then promote fields into schema 1.5 only after review.

| Artifact | Purpose | Review state |
|---|---|---|
| `supplement-build-pages.json` | per-build page instructions, pieces, orientation, verification checks, safety checks, provenance | `reviewed` |
| `supplement-build-parts.json` | normalized 1,185 candidate rows | `reviewed` |
| `part-substitutions.json` | safe substitute edges and constraints | `reviewed` |
| `book2-inventory-reconciliation.json` | 277-row inventory vs main manifest | `reviewed` |
| `grades-2-5-corpus-register.json` (update) | guide paths, page counts, build IDs, coverage | candidate |

If schema 1.5 is preferred, the additive fields would be:

- `build_id`, `guide_path`, `guide_page_count`;
- `pieces_needed` (quantity, label, candidate design ID, confidence);
- `assembly_verification` (claim-level checks);
- `safety_notes`;
- `verification_status`;
- `substitute_edges` on part concepts.

## 6. Wayfinder decisions to take next

1. **Canonical build identity** — assign one `build_id` per 38 target build and map all 43 guides, including the complete Book B guide and the four dedicated Book B variants.
2. **Guide review state** — decided: owner verified and cleared; `reviewed`.
3. **Part-row confidence** — decide how exact/probable/uncertain/unresolved map to the existing 0.45/0.8 candidate bands.
4. **Substitute policy** — confirm that no substitution is automatic and every substitute requires coach confirmation.
5. **Schema vs sidecar** — choose sidecar-first or schema 1.5.
6. **Visual reconciliation** — decide whether human guide descriptions replace or supplement the #136/#138 derived `what_it_shows`.
7. **Rights** — cleared by the owner for child-facing publication and download; attribution required.
8. **Acceptance** — add golden questions for exact build/page, parts candidates, substitutes, and verification checks.

Implementation status after the first wayfinder pass:

| Decision | Status |
|---|---|
| Canonical build identity | decided — 42 builds / 43 files / 5 variants |
| Guide review state | decided — owner verified and cleared; `reviewed` |
| Part-row confidence | decided — exact/probable/uncertain/unresolved map to answer/candidate_high/candidate/below_threshold |
| Substitute policy | decided — all 127 edges are coach-confirmed; none auto-apply |
| Schema vs sidecar | decided — schema 1.4 stays, sidecars carry the new fields (ADR-0011) |
| Visual reconciliation | decided — human text takes precedence; derived evidence is kept (ADR-0012) |
| Verification and safety | decided — structured `verification_check` and `safety_note` claims with citations (ADR-0012) |
| Book 2 inventory | decided — exact 277-to-277 reconciliation |
| Rights | cleared — child-facing, publication, download, redistribution allowed (ADR-0014) |
| Acceptance | decided — `tests/eval/supplement_build_qa.json` plus acceptance gates |
| Retrieval projection | decided — sidecars project into supplement chunks; child-safe part lists and curriculum-first substitution answers are available; the owner cleared the full collection in ADR-0014 |

## 7. Bottom line

This upload materially enriches the semantic and ontology layer in four ways:

1. It supplies **human-written page instructions and verification checks** for all 38 supplement builds.
2. It supplies **1,185 candidate part rows** across all 38 builds, with confidence and unresolved rows.
3. It supplies a **substitution graph** with 30 part cards and 62 substitute lines.
4. It supplies a **277-row Book 2 inventory transcription** that can reconcile the main manifest.

It **does** complete the 38-build page-level guide set, with one structural caveat: Weightlifter is covered inside the complete Book B guide rather than a dedicated file. It still does not approve part identities, substitutes, rights, or release. The next productive step is to define canonical build IDs and normalize the 1,185 rows into a review-gated build-parts artifact.
