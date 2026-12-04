# 0002 — Ingestion and Knowledge Base Specification

- **Status:** Complete — ready for tickets
- **Version:** 1.2
- **Date:** 2026-12-04
- **Depends on:** design §5–§7, ADR-0002, ADR-0003, ADR-0008, ADR-0010; spec 0011
- **Umbrella requirements:** FR-16, FR-17, FR-20, NFR-03, NFR-10

## 1. Scope

Turn the 32 files in `docs/source/First-Inspires/First-Inspires/` plus the permitted index links into a reproducible Chroma collection with page/step-level citations.

Out of scope: answer generation, UI, media hosting.

## 2. Inputs

`data/manifest.json` is the ingestion contract. Every file has a SHA-256. A changed hash is a new source version; unchanged files are skipped.

### 2.1 Document IDs

Slugify the filename: lowercase, spaces to `-`, non-alphanumerics to `-`, collapse repeats. Examples: `bioglow-Team-Session-Guide.pdf` → `session-guide`; `fll-explore-bioglow-session-slides-4.pptx` → `slides-4`.

IDs in the table below are **curated and canonical**; a mechanical slug may be shortened for readability. Ingestion must use the table, not a fresh slug, or citations will drift between runs.

| doc_id | File | Type | Units |
|---|---|---|---|
| `session-guide` | `Session Material/bioglow-Team-Session-Guide.pdf` | pdf | 32 pages |
| `student-engineering-book` | `Session Material/bioglow-student-engineering-book.pdf` | pdf | 32 pages |
| `build-text-1` | `Session Material/biglow-buidling-instrction-Text-1.pdf` | pdf | 9 pages |
| `build-visual-1` | `Session Material/biglow-buidling-instrction-visual-1.pdf` | pdf_scanned | 64 pages |
| `build-visual-2` | `Session Material/biglow-buidling-instrction-visual-2.pdf` | pdf_scanned | 64 pages |
| `index-page` | `Team Resources/Supporting-Material-Index-Page.pdf` | pdf | 10 pages |
| `multimedia-connections` | `Session Material/fll-explore-bioglow-multimedia-connections.pdf` | duplicate | skipped |
| `scope-sequence` | `Session Material/scope-sequence-fle-30-hour-option.pdf` | pdf | 1 page |
| `reviewing-flowchart` | `Team Resources/fll-explore-bioglow-reviewing-flowchart.pdf` | pdf | 1 page |
| `workbook` | `First-Inspire Workbook.xlsx` | xlsx | 2 sheets |
| `slides-1`…`slides-10`, `slides-intro` | `Team-Curricullum/Session-Slides/*.pptx` | pptx | 152 slides |
| `video-1`…`video-10`, `video-intro` | `Team-Curricullum/Session-Slides/Videos/*.mp4` | video | 11 files |
| `link-###` | external URLs from the index | link | ~90 unique |
| `book-##` | book entries from the index | book | 8 |

**Canonical duplicate override:** use `Team Resources/Supporting-Material-Index-Page.pdf` as the canonical `index-page`; record `multimedia-connections` as a skipped alias. The manifest's alphabetical choice is overridden for human clarity.

### 2.2 Rights status

| Status | Meaning | Kid-visible |
|---|---|---|
| `provided` | Local FIRST/LEGO materials | Yes |
| `first_lego` | FIRST/LEGO web page; owner confirms permission | After approval |
| `article_snapshot` | Third-party article, private educational use | After approval |
| `metadata_only` | Book title/author/description | Yes |
| `skipped` | YouTube or unusable | No |

`first_lego` and `article_snapshot` chunks are indexed with `approved=false` and excluded from kid retrieval until coach approval.

## 3. Pipeline

```
manifest → plan → extract → normalize → chunk → embed → index → QA → publish
```

- **Artifacts:** `data/raw/{doc_id}/`, `data/chunks/{doc_id}.jsonl`, `data/reports/ingest-{timestamp}.json`.
- **Idempotency key:** `sha256(source) + chunker_version + embedding_model`.
- **Resumability:** per-document status file; failed documents do not block the rest.
- **Determinism:** sorted inputs, stable IDs, no timestamps inside chunk text.

## 4. Extractors

### 4.1 Text PDF

- PyMuPDF, page by page, `get_text("dict")`.
- Preserve page number and block bounding boxes.
- Heading detection: largest font on page, bold, short line, numbered patterns.
- Tables: PyMuPDF table finder; if unavailable, keep raw block text and flag.
- Remove headers/footers that repeat on more than 60% of pages.

### 4.2 Scanned build books

1. Render each page at 300 dpi to `data/raw/{doc_id}/page-{n}.png`.
2. Run PaddleOCR PP-StructureV3: layout blocks, text, reading order, confidence, and word-level spans with boxes.
3. Detect step numbers from circled markers, numeric `figure_title` blocks, or large standalone numeric word spans inside diagram image blocks. Treat layout `number` blocks near the page edge as page-number candidates, not step markers; exclude small part-count labels and footer numerals.
4. Detect book/bag markers (`Book 1`, `Bag 2`).
5. For each step, crop its panel with adjacent diagram blocks. When a layout image block contains multiple steps, split it by the ordered word-span marker positions.
6. Normalize source-supported instructions into a typed build-step record: step order, part concepts and occurrences, actions, and relations. Keep exact source wording and link each populated fact to its text span or diagram bbox/crop.
7. Preserve ambiguous references and missing values as `unknown`/`unresolved`; do not infer official part IDs, counts, colours, or geometry without evidence.
8. Vision may be used during ingestion only for unresolved image-grounded fields or sampled QA. A prose caption is not required for every step. Store visual observations separately from OCR/source text and identify their extraction method and review state.
9. If no step number is detected, emit one page-level record with `step=null`.
10. Flag pages with OCR confidence < 0.80, missing source locators, or unresolved fields that need review. Missing vision captions are not a failure.

Build Mode assets: page PNG + step crop path stored in metadata.

### 4.3 PPTX

- `python-pptx`; extract title, body bullets, speaker notes, and slide number.
- One chunk per slide by default; split only if a slide exceeds 512 tokens.
- Slide images are optional in v1; do not require LibreOffice.

### 4.4 XLSX

- `openpyxl`, read-only mode.
- One chunk per non-empty row, header repeated as a prefix.
- Include sheet name and row number.

### 4.5 Video

- Whisper transcription with timestamps.
- Files are under the 25 MB API limit; if a file exceeds it, extract mono 16 kHz audio with ffmpeg first.
- Align each video to its session by filename (`silde-Intro` → intro, `silde-N` → session N).
- Do not store the audio after transcription.

### 4.6 Links

1. Extract URLs from the index PDF annotations.
2. Decode `safelinks.protection.outlook.com/?url=...`.
3. Strip tracking parameters (`utm_*`, `_gl`, `gclid`, `fbclid`, `si`, `ref`, `source`).
4. Lowercase host, remove fragments and trailing slashes, dedupe.
5. Classify domain: `firstinspires.org`, `firstlegoleague.org`, `lego.com`/`education.lego.com`, `youtube.com`/`youtu.be`, other.
6. Skip YouTube and book-retail links.
7. Check `robots.txt`; fetch with a 15 s timeout and 1 request/second; user agent `BIOGLOWCompanion/0.1 (local club use)`.
8. Snapshot raw HTML and extracted readable text; record HTTP status and retrieval date.
9. Assign the nearest index section heading; if ambiguous, `uncategorized`.
10. Insert with `approved=false`.

### 4.7 Books

- From the index text: title, author, description, associated session, Core Values link.
- One metadata record each. No full text unless the owner supplies files.

## 5. Chunkers

| Source | Unit | Rules |
|---|---|---|
| Text PDF | Heading section | Merge paragraphs to ≤512 tokens; 100-token overlap; never split a table or list; min 50 tokens |
| Build book | One numbered step | Source text + typed facts/relations + provenance + bbox/crop path; optional targeted vision observations; never split a step |
| PPTX | One slide | Title + bullets + notes; split by bullet only if >512 tokens |
| XLSX | One row | Header prefix + row values |
| Transcript | 30–60 s window | Sentence boundary; ≤400 tokens; timestamp range |
| Link | Heading section | ≤500 tokens; boilerplate removed |
| Book | One record | Metadata only |

Chunk ID formats:

```
session-guide#p012#c03
build-visual-1#p023-step04
slides-4#s07#c01
workbook#r014
video-4#t000000-000630
link-031#h02
book-03#meta
```

## 6. Chunk metadata

| Field | Type | Allowed / notes |
|---|---|---|
| `chunk_id` | string | Deterministic, unique |
| `doc_id` | string | From §2.1 |
| `source_path` | string | Repo-relative |
| `source_url` | string \| null | Links only |
| `doc_type` | enum | `pdf`, `pdf_scanned`, `pptx`, `xlsx`, `video`, `link`, `book`, `project` |
| `title` | string | Section or slide title |
| `session` | int \| null | 1–10, or null |
| `page` | int \| null | PDF page |
| `slide` | int \| null | PPTX slide |
| `step` | int \| null | Build step |
| `bbox` | array \| null | `[x0, y0, x1, y1]` |
| `crop_path` | string \| null | Build Mode asset |
| `text` | string | Chunk content |
| `age_band` | enum | `all`, `5-7`, `8-12` |
| `visibility` | enum | `kid`, `coach` |
| `rights_status` | enum | §2.2 |
| `approved` | bool | External sources default false |
| `retrieved_at` | ISO-8601 \| null | Links |
| `sha256` | string | Source file hash |
| `embedding_model` | string | `bge-small-en-v1.5` |
| `chunker_version` | string | `1` |

## 7. QA gates

| Check | Pass condition |
|---|---|
| Manifest reconciliation | 32 files, 1 duplicate group, 0 unclassified |
| Chunk coverage | Every non-duplicate document produces ≥1 chunk |
| Citation completeness | 100% of chunks have a page, slide, step, row, timestamp, URL, or metadata locator |
| Empty chunks | 0 |
| Duplicate chunk text | < 1% after normalization |
| OCR confidence | ≥ 0.80 mean per page; flagged pages listed |
| Step detection | ≥ 90% on a 10-page manual sample |
| Link fetch | Every URL has a recorded status; failures listed |
| Approval state | No unapproved external chunk visible to kid retrieval |
| Determinism | Re-running unchanged input produces identical chunk IDs and text |
| Build fact provenance | Every populated part/action/relation has a source text span or diagram locator and extraction/review state |
| Build uncertainty | Ambiguous or absent facts remain unknown/unresolved and are listed; no unsupported relation is emitted as fact |

Report: `data/reports/ingest-{timestamp}.json` with counts, failures, flagged pages, and durations.

## 8. Commands (to be implemented)

```bash
python scripts/ingest.py --stage all
python scripts/ingest.py --doc slides-4 --stage chunk,embed
python scripts/ingest.py --stage qa --report
python scripts/ingest.py --resume
```

## 9. Acceptance criteria

| ID | Criterion |
|---|---|
| ING-01 | All 32 files classified; duplicate alias skipped |
| ING-02 | 9 PDFs, 11 decks, 1 workbook, 11 videos accounted for |
| ING-03 | Every chunk has a locator and rights status |
| ING-04 | Build steps have page, step, bbox, and crop path |
| ING-05 | Links are canonicalized; YouTube and book-retail skipped |
| ING-06 | Unapproved external chunks are excluded from kid retrieval |
| ING-07 | Re-running unchanged input is a no-op |
| ING-08 | QA report generated and readable by the coach view |
| ING-09 | OCR flags and failed links are listed, not silently dropped |
| ING-10 | Chunk IDs follow the formats in §5 |
| ING-11 | No source file is modified during ingestion |
| ING-12 | Total chunk count is reported and within 1,000–2,000 |
| ING-13 | Every detected build step has a source-located typed record; each populated part/action/relation has evidence and uncertainty/review state |
| ING-14 | Missing vision captions do not fail build ingestion; any targeted vision observation is stored separately from source text |
