# SVG, EMF, and WDP deck images — renderer research

- **Date:** 2026-12-05
- **Ticket:** [#109 Choose the SVG/EMF/WDP renderer](https://github.com/tayo-boboa/boboalego/issues/109)
- **Map:** [#103 Ten-session course outline foundation map](https://github.com/tayo-boboa/boboalego/issues/103)
- **Spec:** 0018 §9 and OUT-12
- **Status:** Research complete; recommendation below.

## 1. Question

Which local, Windows-compatible renderer should decode SVG, EMF, and WDP images embedded in the BIOGLOW PPTX decks, with no network dependency and no redistribution?

## 2. Verdict

Use the Windows components already installed. Do not add LibreOffice, Inkscape, ImageMagick, or Playwright.

| Format | Primary renderer | Why |
|---|---|---|
| SVG | Microsoft Edge headless screenshot, through a small HTML wrapper | Edge is installed, renders the real vector artwork, and needs no package download. The wrapper supplies a viewport and a non-white background. |
| EMF | Windows GDI+ through PowerShell `System.Drawing` | EMFs are layout-level branding; GDI+ renders them natively. |
| WDP | Use the raster counterpart on the same slide; decode with Windows WIC (`PresentationCore`) only if the HD variant is needed | Every WDP slide also carries a PNG or JPEG; WIC decodes JPEG XR natively. |

Fallback: if a format cannot be rendered, record it as `not_extracted` with the tool error. Never drop the slide silently.

## 3. What actually occurs

Scanned all 11 decks (intro plus Sessions 1–10) under `docs/source/First-Inspires/First-Inspires/Team-Curricullum/Session-Slides/`.

**370 embedded media files:**

| Extension | Count | Role |
|---|---:|---|
| `.png` | 155 | Content and icons |
| `.svg` | 71 | Content artwork (icons, diagrams) |
| `.jpeg` | 60 | Photos |
| `.jpg` | 42 | Photos |
| `.emf` | 21 | Layout branding only |
| `.gif` | 11 | Animations and icons |
| `.wdp` | 10 | JPEG XR HD photo variants |

Key findings:

- **SVG is content.** The 71 SVGs are referenced directly by content slides across all 11 decks. They are the artwork the deck library cannot decode.
- **EMF is layout chrome.** The 21 EMFs reduce to **two unique images** (`image1.emf`, and `image3.emf`/`image4.emf` sharing one hash). They are referenced only by `slideLayouts`, never by `slides`. They are FIRST LEGO League Discover branding.
- **WDP is an HD variant, not unique content.** All 10 WDP files are `hdphoto*.wdp`, and every slide that references one also references at least one PNG or JPEG. The raster fallback is always present.

## 4. Tool availability in this environment

| Tool | Status |
|---|---|
| Microsoft Edge | Installed at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe` |
| PowerShell / .NET Framework | Installed (`System.Drawing`, `PresentationCore`) |
| LibreOffice | Not installed |
| Inkscape | Not installed |
| ImageMagick (`magick`) | Not installed (`convert` is the Windows filesystem tool, not ImageMagick) |
| Playwright | Not installed (`npx` would download `playwright@1.65.2`) |
| Node / npx | Installed |

The Session 7 note's "Edge/Playwright" precedent is best read as **Edge**. Playwright is not currently installed, and Edge headless alone is sufficient.

## 5. Render tests

### SVG

- A direct `msedge --headless=new --screenshot ... file:///.../sample.svg` produced a 1,829-byte image that looked blank. The SVG has `viewBox="0 0 96 96"`, no intrinsic width or height, and white paths, so it rendered white-on-white.
- Wrapping the SVG in an HTML page with a 512×512 viewport, `object-fit: contain`, and a gray background rendered the artwork correctly (27,898 bytes). **The wrapper is required.**

### EMF

- `System.Drawing.Image.FromFile(sample.emf)` reported 744×415.
- `Graphics.DrawImage` to a bitmap plus `Bitmap.Save(..., Png)` produced a valid PNG showing the FIRST LEGO League Discover logo.

### WDP

- `PresentationCore.BitmapDecoder::Create(...)` decoded the sample as 1886×627 `Bgra32`.
- `PngBitmapEncoder` wrote a valid PNG showing the speech-bubble artwork.

## 6. Recommended pipeline

1. Unzip the `.pptx` and read `ppt/media/`.
2. Raster formats (`.png`, `.jpeg`, `.jpg`, `.gif`): copy the bytes as-is.
3. SVG: write a per-image HTML wrapper (explicit viewport, neutral background, `object-fit: contain`), screenshot with Edge headless using a unique `--user-data-dir`, then crop or trim if needed.
4. EMF: render with PowerShell and `System.Drawing`; tag as `layout_branding` and keep it out of activity-critical visual sets.
5. WDP: prefer the raster counterpart on the same slide; if the HD variant is required, decode with `PresentationCore` (WIC) to PNG and tag as `hd_variant`.
6. Record every output with source deck, slide, media name, hash, renderer, and renderer version.
7. Any failure becomes `not_extracted` with the tool error; no silent drops.

## 7. Licensing, local-only, and rights

- Edge, PowerShell, .NET, and WIC are already installed Windows components. No new license, no network call, no third-party package.
- Renders are local derivatives. Source bytes and images stay private; no redistribution.
- Output inherits the source's `rights_status`. Deck content remains internal-only; no release.

## 8. Residual risks

- Edge headless can fail on a locked profile; use a per-run `--user-data-dir` and retry once.
- SVGs with white fills need a non-white background or they render blank.
- GDI+ may render EMF text and fonts slightly differently from PowerPoint; EMF is branding only, so this is cosmetic.
- WDP decoding is optional; the raster fallback is the lower-risk path.
- Edge version changes can alter anti-aliasing; record the version and output hashes.

## 9. Evidence and reproduction

- Deck inventory: `docs/source/First-Inspires/First-Inspires/Team-Curricullum/Session-Slides/*.pptx`
- Session 7 precedent: `data/media/spot-checks/session-7/README.md`
- Sample renders and scripts were produced in the session temp folder; the commands above reproduce them.
