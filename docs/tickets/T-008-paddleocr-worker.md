# T-008 - PaddleOCR worker

- **Milestone:** M2
- **Status:** Done
- **GitHub issue:** [#8](https://github.com/tayo-boboa/boboalego/issues/8)
- **Depends on:** T-002
- **Spec:** 0002 §4.2; ADR-0003; 0009 §2
- **Estimate:** 1 day

## Goal

Run PaddleOCR PP-StructureV3 in Docker for the 128 scanned pages.

## Scope

- Docker image with Python 3.11 and PaddleOCR.
- Render pages at 300 dpi.
- Layout blocks, OCR text, reading order, confidence.
- Output JSON per page.

## Deliverables

- `docker/ocr/Dockerfile`
- `src/bioglow/ingest/ocr_worker.py`
- `data/raw/build-visual-*/page-*.json`

## Acceptance

- [x] 128 pages processed.
- [x] Reading order and confidence are stored.
- [x] Low-confidence pages are flagged.
- [x] The worker runs without host Paddle installs.

## Notes

### Status

Complete. The real PaddleOCR pass over all 128 pages ran successfully
(`python scripts/ocr.py --all`): 64 + 64 pages, 4 + 9 low-confidence pages
flagged. The pipeline `ocr_flags` gate remains deferred to T-012.

### Real-run fixes (found when Docker came up)

- PaddlePaddle 3.3 crashes on CPU with oneDNN/PIR on PP-StructureV3; fixed with
  `PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT=0` in the Dockerfile.
- The default PP-StructureV3 loads server OCR + table/formula/chart/seal models
  and OOM-killed a 10 GiB container; fixed by using `PP-OCRv5_mobile_det/rec`
  and disabling table/formula/chart/seal/orientation/unwarping.
- `parse_paddle_blocks` assumed a guessed shape. The real layout blocks are
  `LayoutBlock` objects with `bbox`/`content`/`label` (serialized as
  `block_bbox`/`block_content`/`block_label`); per-block confidence is mapped
  back from `overall_ocr_res` word scores (`rec_texts`/`rec_scores`/`rec_boxes`),
  which arrive as `numpy.ndarray`. Both the field mapping and numpy duck-typing
  are fixed and tested.
- Model weights are persisted in the `bioglow-paddlex-cache` volume so they are
  not re-downloaded per document.

### Seams (owner-approved)

- `render_pages(pdf, doc_id, out_dir, dpi=300)` renders `page-{n}.png` with
  PyMuPDF and reports both point and pixel dimensions.
- `normalize_page(blocks, ...)` keeps the model's reading order, scales block
  boxes from rendered pixels back to PDF points, joins text, computes a
  text-length-weighted mean confidence, and flags pages.
- `parse_paddle_blocks(payload)` converts a PP-StructureV3 result (or a
  flattened `rec_texts`/`rec_scores`/`rec_boxes` result) into raw blocks; the
  container imports this so host and image share one mapping.
- `run_ocr(pdf, doc_id, source_path, raw_dir, runner=...)` renders, calls the
  runner, writes `page-{n}.json`, writes `ocr.json`, and skips current pages on
  rerun. A runner result that omits a page raises instead of writing an empty
  page.
- `DockerOcrRunner` mounts the page directory read-only at `/input`, a temp
  directory at `/output`, and passes `--pages`; its command runner is injected
  in tests so the container contract is covered without Docker.
- `run_cli` backs `scripts/ocr.py` with `--doc`, `--all`, `--dpi`,
  `--threshold`, `--force`, `--render-only`, and `--image`.

### Page artifacts

- `data/raw/{doc_id}/page-{n}.png`: 300 dpi render, 1-based names.
- `data/raw/{doc_id}/page-{n}.json`: `schema_version`, `doc_id`, `source_path`,
  `page`, `width`/`height` (PDF points), `width_px`/`height_px`, `dpi`,
  `blocks` (`order`, `bbox` in points, `text`, `confidence`, `type`, optional
  word-level `spans` with text/bbox/confidence), `text`, `mean_confidence`,
  `low_confidence`, `flags`.
- `data/raw/{doc_id}/ocr.json`: page count, dpi, threshold, mean confidence,
  `flagged_pages`, and a per-page summary.
- Flags: `no_text` when a page has no text, `low_confidence` when the weighted
  mean is below 0.80. Empty diagram boxes do not lower the page mean because
  confidence is weighted by text length.
- Page schema v2 preserves word-level OCR spans inside layout blocks. The host
  scales their boxes from render pixels to PDF points. This lets T-009 locate
  large step numerals inside image regions; older page JSONs are reprocessed
  when the schema version changes.
- `data/raw/` stays gitignored; the 128 renders are local artifacts.

### Docker worker

- `docker/ocr/Dockerfile`: Python 3.11-slim, PaddlePaddle 3.x and
  `paddleocr[doc-parser]` 3.x, plus the OpenCV/Paddle runtime libraries.
- Build from the repository root:
  `docker build -t bioglow-ocr:latest -f docker/ocr/Dockerfile .`
- `.dockerignore` keeps `docs/source`, `data`, tests, and caches out of the
  build context.
- The container imports `bioglow.ingest.ocr_worker` (no PyMuPDF import at
  module load) and writes `{"page", "width_px", "height_px", "blocks"}` per
  page. The first run downloads PP-StructureV3 weights; pre-bake them into the
  image if the club laptop must build offline.
- No Paddle package is installed on the host; only the container installs it.

### Verification

- `tests/test_ocr_worker.py`: 14 tests cover 300 dpi rendering, point scaling,
  reading order, weighted confidence, empty/low flags, per-page and summary
  output, rerun skip and `--force`, missing-page failure, the Docker command
  contract, Paddle payload mapping, and the CLI.
- Full suite: 50 tests pass; `ruff` clean; `mypy --strict` clean for
  `ocr_worker.py`; `docker/ocr/worker.py` compiles.
- Real render: `python scripts/ocr.py --all --render-only` produced 64 + 64
  pages, each 2597 × 2361 px at 300 dpi, matching the 623.1 × 566.4 pt pages.
  No OCR JSON is written in render-only mode.
- Pending: start Docker Desktop, build the image, then run
  `python scripts/ocr.py --all`. Verify 128 `page-*.json` files, the
  `flagged_pages` list in each `ocr.json`, and a 10-page manual spot-check.
  The pipeline `ocr_flags` gate remains pending until T-012.

### Verification (updated)

- Real pass: `python scripts/ocr.py --all` → 128 `page-*.json` files,
  `ocr.json` for each book. build-visual-1 mean confidence 0.8942 (flagged
  [33, 38, 40, 63]); build-visual-2 mean 0.8541 (flagged [4, 14, 46, 47, 48,
  49, 55, 57, 58]).
- Block types confirm layout detection works: `image`, `number` (step/page
  numbers), `text`, `header`, `footer`, `paragraph_title`, `vision_footnote`.

## Notes

Requires Docker Desktop running.
