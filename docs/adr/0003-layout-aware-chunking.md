# ADR-0003: Layout-aware, selective chunking

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

The source set mixes prose, slide decks, spreadsheets, transcripts, web snapshots, and 128 scanned pages of LEGO building instructions. Fixed-token chunking would separate a build step from its diagram, split tables from headers, and strip citations of their page context.

## Decision

Chunk by the unit that carries meaning in each source:

- Text PDFs: heading sections, up to 512 tokens with 100-token overlap; never split tables or lists.
- Scanned build books: one record per numbered step or page region, with bounding box and image reference, capturing book, bag, page, step, parts, and action.
- PPTX: one chunk per slide, including speaker notes.
- XLSX: one row per chunk with the header repeated.
- Transcripts: 30–60 second windows aligned to sentence boundaries with timestamps.
- Web snapshots: heading sections, up to 500 tokens.
- Books without supplied files: one metadata record each.

Every chunk carries source, page/slide/step, bounding box where available, session, age band, visibility, rights status, retrieval date, and hash.

## Consequences

- Retrieval can answer "what does step 4 on page 23 of Book 1 show?" with a precise citation.
- Chunk counts vary widely by source type, so evaluation must be stratified by source.
- Scanned build records depend on OCR and vision captioning quality; low-confidence pages are flagged for review.
- The chunk schema is the contract between ingestion, retrieval, and evaluation, and changes require a re-index.
