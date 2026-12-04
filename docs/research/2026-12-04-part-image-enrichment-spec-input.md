# Part-image enrichment and "higher DPI" — spec input

**Research date:** 2026-12-04
**Status:** Spec input / handoff. This is **not** a ticket. It is the material the `to-spec` skill should turn into a narrow image-asset spec; `to-tickets` creates the implementation issue only after that spec is approved.
**Depends on:** `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md` (native extraction, 277/277), `docs/research/2026-12-04-part-vocabulary-and-ontology.md` (part identity), `docs/research/2026-12-04-thin-slice-lift-mechanism-spec-input.md` (first consumer).
**Related specs:** 0002 §4.2/§5 (page renders, crop metadata), 0011 BKS-03/BKS-08 (provenance, vision boundary), 0007 (media assets).

## 1. Verdict

**There is no higher-DPI source to extract.** The PDF embeds each part as a raster at **400 ppi relative to its printed size**; rendering the page at 600/1200 dpi only re-rasterizes those same pixels (and looks more jagged). The uploaded 1024×1024 PNGs are soft upscales of 200 dpi crops, so they are **not** an improvement (measured edge variance 13.3 vs 53.2 for a native-derived 512 display).

The honest contract is therefore about **source pixels vs required output pixels**, not a higher DPI number:

- At the original printed size, the native asset is already **400 ppi** (above the 300 dpi print target).
- At a larger screen size, the effective ppi **drops**; enlarging the file cannot recover detail.
- Enrichment can clean, resample, or generate plausible detail — but only the last is "new" pixels, and it must be labelled and kept out of identification/QA.

**Recommendation:** native raster as canonical → deterministic clean-up → Q2b (Lanczos + mild unsharp) for large display → catalogue/manual photo for the smallest parts → model-based enhancement only as a labelled, reviewed display variant, never for identification.

## 2. What the corpus actually contains

Measured from `_manifest.json` (277 parts) and the CSV/PDF extraction:

| Metric | Value |
|---|---|
| Parts / pieces | 277 / 761 |
| Native max dimension | min **46**, median **125**, mean 159.7, max **933** px |
| Native < 64 px | **13** |
| Native 64–99 px | **85** |
| Native 100–199 px | **124** |
| Native 200–399 px | **48** |
| Native ≥ 400 px | **7** |
| Effective ppi at printed size | **400 ppi** (uniform, width and height) |
| Uploaded PNGs | 1024×1024 upscales of 200 dpi crops; soft; 95 MB |
| Native set | 277 PNGs, 6.14 MB |

Two consequences:

1. **The native set is already "high DPI" for print at its original size.** 400 ppi > 300 dpi.
2. **A large screen card is the hard case.** A 46 px part shown at 256 CSS px is ~17 ppi; no amount of resampling makes it crisp. Only a different source (catalogue/manual) can.

### Upscale required to reach a square display target

| Target max-dim | Parts needing >1× | >2× | >4× | Median scale | Max scale |
|---|---|---|---|---|---|
| 128 px | 141 | 13 | 0 | 1.02× | 2.8× |
| 192 px | 209 | 65 | 10 | 1.54× | 4.2× |
| 256 px | 238 | 141 | **13** | 2.05× | 5.6× |
| 384 px | 270 | 209 | 65 | 3.07× | 8.3× |
| 512 px | 273 | 238 | **141** | 4.10× | 11.1× |
| 1024 px | 277 | 273 | 238 | 8.19× | 22.3× |

This table is the contract's decision surface. 128 px is feasible for every part (≤2.8×). 256 px is feasible within 4× for all but 13 parts. 512 px is not feasible within 4× for 141 parts.

### Page assets (same ceiling)

The same logic applies to Build Mode page assets:

| Asset | Embedded source | Consequence |
|---|---|---|
| `build-visual-1` step pages | ~300 ppi rasters at placed size | 300 dpi page render matches the source; 600/1200 dpi adds no detail |
| `build-visual-2` step pages | ~300 ppi rasters | same |
| `build-visual-2` inventory pages | ~400 ppi part thumbnails | native part extraction is already at the ceiling |

The T-008 300 dpi page render (2597×2361 px for a 623×566 pt page) is the right page asset. Re-rendering at 600/1200 dpi produces a larger file but re-rasterizes the same embedded images. Build Mode may zoom, but beyond ~2× the view is an enlargement and should be treated like a Q2 variant, not a higher-resolution source.

### What high-DPI rendering actually does (measured)

I re-rendered a part (`306201`, native 46×71) at 600/1200/2400/4800 dpi with `page.get_pixmap(clip=bbox, dpi=...)` and compared it with the uploaded 1024×1024 upscale, native → Lanczos, and native → Lanczos + mild unsharp.

At a 512 px display, Laplacian variance (higher = more edge contrast, **not** necessarily more detail):

| Method | Edge variance | Look |
|---|---|---|
| uploaded 1024 | 13.3 | soft; worst |
| uploaded + unsharp | 29.1 | still soft |
| native → Lanczos | 30.0 | crisp shape |
| **native → Lanczos + unsharp** | **53.2** | **best display look** |
| render 1200 dpi | 414.0 | jagged/blocky |
| render 1200 + unsharp | 942.8 | worse |

The high-dpi render is a hard upscale, not a better source. The same pattern holds on a complex part (`6092833`, native 82×75): native + Lanczos + unsharp is clean; the 2400 dpi render is visibly jagged.

**Page assets are the same:** the step pages are 300 ppi raster images (the only vector text is the footer), so 600/900 dpi page renders do not improve the step content — they enlarge the same image. The 300 dpi render is the Build Mode ceiling.

**Conclusion:** "rerender at high DPI" is not the fix for soft part images. The best honest large output is **native → Lanczos → mild unsharp** (Q2b), with `large_512` / `xl_1024` display variants. True higher resolution needs a catalogue/manual photo or a labelled SR model.

## 3. Definitions (use these, not "DPI" alone)

| Term | Meaning |
|---|---|
| `source_px` | Pixels in the native embedded raster (`native_px`) |
| `placed_pt` | The PDF placement rectangle in points |
| `source_ppi` | `source_px / (placed_pt / 72)` — 400 for this corpus; a property of source + placement |
| `display_css_px` | The CSS size the UI asks for |
| `device_px` | `display_css_px × devicePixelRatio` (the real pixel requirement) |
| `required_scale` | `device_px / source_px` |
| `effective_ppi` | `source_px / (display_css_px / 96)` — what the child actually sees |
| `variant` | A precomputed output asset at a specific `target_px` |
| `enriched` | Any variant whose pixels are generated/changed beyond native extraction |

**Rule:** never describe a resampled or generated variant as "higher DPI". DPI is a placement density; the file has pixels. A 46 px source upscaled to 1024 px is still 46 px of real detail.

## 4. Quality ladder

| Level | Method | Adds detail? | Claim type | Use |
|---|---|---|---|---|
| **Q0 native** | Exact embedded raster extraction | — | `source_stated` | canonical; identification; colour; QA |
| **Q1 clean** | Trim/pad, background normalise, CMYK→sRGB, alpha | No | `derived` | all display variants |
| **Q2 resampled** | Lanczos/bicubic to target px | No | `derived` | modest enlargement (≤2×), honest label |
| **Q2b resample+sharpen** | Lanczos + mild unsharp mask | No | `derived` | best honest large display look; not for identification/colour |
| **Q3 enhanced** | Model super-resolution (Real-ESRGAN/SwinIR) | **Yes, plausible pixels** | `enriched` | display only; never identification/QA/colour |
| **Q4 replaced** | Licensed catalogue or manual photo | New source | `source_stated` (new provenance) | smallest parts, if rights allow |
| **Q5 unavailable** | Silhouette / "ask coach" | — | `unverified` | no acceptable source |

Q1 must be deterministic. Q3 must be optional, precomputed, reviewed, and visibly labelled; it must not be the default for part identity.

## 5. Decision policy

Compute `required_scale` per variant:

| `required_scale` | Action |
|---|---|
| ≤ 1.0 | Q0/Q1 native at target size (downscale with Lanczos) |
| 1.0–2.0 | Q1 + Q2 Lanczos; `is_enriched=false` |
| 2.0–4.0 | Q2 or Q2b; flag `low_source_resolution` |
| 4.0–8.0 | Q2b for display only; flag; never identification |
| > 8.0 | Q2b only as a labelled large-display variant (`xl_1024`), or Q4/Q5 |
| print at 300 dpi | allowed up to `source_ppi/300 = 1.33×` of the printed size; beyond that Q4/Q5 |

Hard caps:

- **4× linear** maximum for any identification/colour/QA view.
- **8× linear** maximum for an unlabelled display variant.
- Beyond 8× is allowed only as a labelled "large display, low source detail" variant; never for identification.
- Never Q3 for a part the child is trying to identify or match by colour.

## 6. Variant matrix

| Variant | Target | Policy | Notes |
|---|---|---|---|
| `thumb` | 128 px max | Q1 + Q2; all parts ≤2.8× | 13 parts flagged |
| `card` | 256 px max | Q1 + Q2; 13 parts cap at 4× or use Q4 | 141 parts >2×; 13 >4× |
| `detail` | 512 px max | Q1 + Q2 where ≤4×; else cap at 4× + note, or Q4 | 141 parts >4× |
| `large_512` | 512 px | Q2b (Lanczos + unsharp); display only | best large look; 141 parts >4×; flag |
| `xl_1024` | 1024 px | Q2b; display only; not identification | 238 parts >4×; flag |
| `print` | 300 dpi at physical size | native is 400 ppi at original size; ≤1.33× print scale | large parts only for bigger prints |
| `deck` | 512 px max | same as `detail` | slides use the same cap |

Suggested output naming: `{element_id}/{variant}.png` with a sidecar `{variant}.json` (or one manifest per part). Keep all variants derived and rebuildable.

### Prototype validation (8 parts, stratified)

A prototype run on 8 parts (smallest to largest) confirms the cap and the size budget. White padding was used; transparent is an equivalent option but must not be mixed.

| Part | Native | `thumb` (128) | `card` (256) | `detail` (512) |
|---|---|---|---|---|
| `614101` | 46×43 | 128 px (2.78×) 21 KB | **184 px cap** (5.57×) 35 KB | **184 px cap** (11.13×) 35 KB |
| `6432030` | 70×81 | 128 px (1.58×) 16 KB | 256 px (3.16×) 47 KB | **324 px cap** (6.32×) 65 KB |
| `6343326` | 99×66 | 128 px (1.29×) 12 KB | 256 px (2.59×) 36 KB | **396 px cap** (5.17×) 68 KB |
| `302224` | 123×87 | 128 px (1.04×) 15 KB | 256 px (2.08×) 49 KB | **492 px cap** (4.16×) 127 KB |
| `6172808` | 99×137 | 128 px (0.93×) 12 KB | 256 px (1.87×) 33 KB | 512 px (3.74×) 89 KB |
| `6486716` | 169×92 | 128 px (0.76×) 8 KB | 256 px (1.51×) 25 KB | 512 px (3.03×) 71 KB |
| `6328137` | 260×159 | 128 px (0.49×) 15 KB | 256 px (0.98×) 54 KB | 512 px (1.97×) 177 KB |
| `6397826` | 933×543 | 128 px (0.14×) 13 KB | 256 px (0.27×) 45 KB | 512 px (0.55×) 154 KB |

Sample totals: 8 parts, 24 files, **1233 KB**; `thumb` max 21 KB, `card` max 54 KB, `detail` max 177 KB. Outputs are in gitignored `data/media/build/parts/_variant_sample/`. The 46 px part is already soft at 128 px (2.78×); the cap is doing its job at card/detail.

### Large display variants (Q2b)

`_generate_large_variants.py` produces `large_512` and `xl_1024` for all 277 parts using **native → Lanczos → mild unsharp** (only when enlarging) → white square pad. The method, scale, `beyond_4x` flag, bytes, and hash are in `data/media/build/parts/_large_variants/_manifest.json`.

Measured output: **554 files, 137.1 MB total**.

| Variant | Files | Total | Avg | Max | Beyond 4× |
|---|---|---|---|---|---|
| `large_512` | 277 | 36.8 MB | 136 KB | 346 KB | 141/277 |
| `xl_1024` | 277 | 100.2 MB | 370 KB | 975 KB | 238/277 |

These are display variants only. They are visibly crisper than the uploaded 1024 set (on `306201`, edge variance 53.2 vs 13.3 at 512 display) but they do **not** recover source detail; identification/colour/QA still use native. On the 46 px part, `xl_1024` is a ~22× enlargement and should carry a "large source" note in the UI.

**Storage note:** 137 MB is substantial for a local-first app. Treat `large_512` as the default large variant; generate `xl_1024` on demand (or as an offline-pack option), and consider WebP for packs. Do not commit either set; both are in gitignored `data/media/`. A stratified preview is at `data/media/build/parts/_large_variants/large_set_contact_sheet.png` (24 parts); the smallest parts still show source softness, which is the honest ceiling.

## 7. Data contract (spec input)

```json
{
  "asset_id": "part-image:306201",
  "project_id": "bioglow-core",
  "element_id": "306201",
  "source": {
    "doc_id": "build-visual-2",
    "page": 60,
    "bbox_pt": [49.17, 49.17, 57.45, 61.95],
    "xpix": 46,
    "ypix": 71,
    "source_ppi": 400,
    "method": "native_pdf_extract",
    "sha256": "…",
    "claim_type": "source_stated"
  },
  "variants": [
    {
      "variant": "thumb",
      "path": "parts/306201/thumb.png",
      "width_px": 128,
      "height_px": 128,
      "target_px": 128,
      "required_scale": 2.78,
      "method": "lanczos",
      "is_enriched": false,
      "claim_type": "derived",
      "quality": "low_source_resolution",
      "sha256": "…"
    },
    {
      "variant": "detail",
      "path": "parts/306201/detail.png",
      "width_px": 184,
      "height_px": 184,
      "target_px": 512,
      "required_scale": 11.1,
      "method": "lanczos_capped_4x",
      "is_enriched": false,
      "claim_type": "derived",
      "quality": "capped_low_source_resolution",
      "sha256": "…"
    }
  ],
  "review_state": "source_stated",
  "provenance": {"source_csv": "LEGO-part-inventory.csv", "extraction": "native_pdf_extract"}
}
```

Contract rules:

- One canonical source per `(project_id, element_id)`; variants are derived.
- Every variant records `source_px`, `output_px`, `required_scale`, `method`, `is_enriched`, `claim_type`, `quality`, `sha256`.
- `source_ppi` is stored and never inflated by a variant.
- `is_enriched=true` is required for any model-generated pixel; such variants are excluded from identification/colour/QA paths.
- `quality` values: `ok`, `low_source_resolution`, `capped_low_source_resolution`, `replaced_source`, `unavailable`.
- Provenance is per source, not per variant; a replaced source (Q4) gets its own provenance and rights record.

## 8. Deterministic processing rules (Q1)

- **Crop** to the part bbox; exclude printed IDs, circled numbers, and page decorations unless they are part of the source image. Record any excluded overlay separately.
- **Trim** uniform background; **pad** to a square with a transparent or white margin (choose one; do not mix).
- **Colour**: PDF CMYK → sRGB with a documented profile; no auto-white-balance that changes the part's colour.
- **Alpha**: honour the PDF `smask` when present; do not invent transparency.
- **No sharpening** in Q0/Q1 by default; if used, record it and keep it out of colour decisions.
- **Determinism**: same `(pdf_hash, csv_hash, options)` → same bytes/hash.
- **Tests**: dimension equality, no extra files, alpha/CMYK fixtures, idempotence.

## 9. Enrichment rules (Q3) — if allowed

- Precompute at ingest, never at runtime.
- Store the model id/version and settings in the variant provenance.
- Review a stratified sample (small/medium/large) for: stud count, colour, silhouette, no invented holes/teeth.
- Reject if the enhancement changes geometry or colour beyond a small tolerance.
- UI must label it (e.g. "illustrative, not source detail") and must not use it for identification, colour matching, or QA.
- If the product's grounding rule forbids generated detail for build facts, **disable Q3 in v1** and use Q4/Q5 instead. This is the safer default.

## 10. Acceptance criteria (for the spec)

| ID | Criterion |
|---|---|
| IMG-01 | 277 native source assets, deterministic, with element ID, page, bbox, native px, source ppi, hash. |
| IMG-02 | Native extraction is 277/277 with 0 dimension mismatches; re-running yields identical hashes. |
| IMG-03 | The 1024×1024 uploads are never the canonical source. |
| IMG-04 | Every variant records source px, output px, scale, method, `is_enriched`, `claim_type`, quality, hash. |
| IMG-05 | `source_ppi` is stored; no variant claims a higher ppi than the source. |
| IMG-06 | Identification/colour/QA views never use a variant above 4× linear or any Q3 variant. |
| IMG-07 | 13 parts with native max-dim <64 px and 98 <100 px are flagged `low_source_resolution`. |
| IMG-08 | Q1 processing (crop/trim/pad/CMYK/alpha) is deterministic and covered by fixtures. |
| IMG-09 | No runtime enrichment; variants are precomputed and rebuildable. |
| IMG-10 | Rebuild/delete removes variants without changing source assets. |
| IMG-11 | A stratified human review confirms Q0/Q1 preserve colour and silhouette; Q3 (if enabled) is labelled and excluded from identification. |
| IMG-12 | Variant size/latency budget is met (measured: thumb ≤25 KB, card ≤75 KB, detail ≤200 KB; local load under 100 ms). |
| IMG-13 | Large variants have a budget: `large_512` ≤350 KB/image and ≤40 MB total; `xl_1024` ≤1 MB/image and either ≤110 MB total or generated on demand. |

Map to spec 0011: **BKS-03** (provenance), **BKS-08** (vision/enrichment boundary), **BKS-10** (rebuild). Propose **BKS-14** or an `IMG-*` block for the part-image asset contract.

## 11. Evaluation

- **Coverage**: 277/277 native, 277/277 thumb, 277/277 card; detail only where policy allows.
- **Fidelity**: human review of 30 parts (10 small, 10 medium, 10 large) for studs, colour, silhouette; reject any invented feature.
- **Colour**: ΔE against the reviewed colour-group/text colour for Q0/Q1; Q3 excluded.
- **Effective resolution**: report `effective_ppi` at each UI size; flag anything below ~40 ppi as "small source".
- **Identification**: a sample of "which part is this?" with and without enrichment; enrichment must not reduce accuracy.
- **Rights**: source PDF and any catalogue/manual asset have a rights record; no 95 MB upscale set committed.

## 12. What not to do

- Do not call a 1024×1024 upscale of a 46 px crop "high resolution".
- Do not render the page at 1200 dpi and call it a higher-resolution part image; the embedded raster is the ceiling.
- Do not use Q3 for identification, colour, or QA.
- Do not silently change colour with auto-white-balance.
- Do not commit the 95 MB upload set as canonical assets.
- Do not mix transparent and white padding across variants.

## 13. Out of scope

- 3-D reconstruction or build verification.
- Runtime vision/super-resolution.
- Replacing the source PDF or inventing unprinted part images.
- UI layout decisions (only the asset contract and caps).
- Colour calibration for the whole inventory (separate note/ticket).

## 14. Open questions for `to-spec`

1. What are the real UI display sizes (thumb/card/detail/deck)? The caps depend on them.
2. Is model-based enhancement allowed at all under the grounding rule? Recommended default: **no in v1**.
3. Do we have rights to a licensed catalogue, or only the supplied PDF?
4. Are manual photos acceptable for the 13 smallest parts, and what calibration/background standard?
5. Transparent or white padding as the default?
6. Should the "circled number" overlay be excluded from the crop or stored as a separate annotation?
7. What is the maximum acceptable display size for a 46 px part before the UI must say "small source"?
8. Do variants live in gitignored `data/media/` (regenerate) or a small committed set for offline packs?

## 15. Recommendation

Adopt the quality ladder and the 4× cap for identification. Use native + deterministic clean-up as the canonical path; Q2b (Lanczos + mild unsharp) for large display (`large_512`, `xl_1024`), flagged beyond 4×; catalogue/manual for the smallest parts; disable model-based enhancement in v1 unless the owner explicitly accepts labelled generated detail. Do not use high-dpi page renders for part crops — the part and step content are raster at 300–400 ppi. The contract's job is to give the child a clean, large image without pretending the 46 px source became 400 ppi.

## 16. Sources examined

- `docs/research/2026-12-04-part-inventory-assets-and-crisp-extraction.md` — 277/277 native extraction, 6.14 MB, resolution ceiling, 1024 upscales.
- `docs/research/2026-12-04-part-vocabulary-and-ontology.md` — part identity, provenance, claim types.
- `docs/research/2026-12-04-thin-slice-lift-mechanism-spec-input.md` — first consumer (part cards/detail).
- `docs/spec/0002-ingestion-spec.md` §4.2/§5 — 300 dpi page render, crop metadata.
- `docs/spec/0011-build-step-knowledge-schema.md` — BKS-03/BKS-08/BKS-10.
- `docs/spec/0007-media-video-spec.md` — media asset lifecycle.
- Measurements from `_manifest.json` (277 rows) and the CSV/PDF, 2026-12-04.
- `data/media/build/parts/_manifest.json` and `_vocabulary.seed.json` (gitignored prototypes).
