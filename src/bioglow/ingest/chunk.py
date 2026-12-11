"""Turn extracted records into deterministic, cited chunks.

Each source keeps the unit that carries meaning: heading sections for text
PDFs, one slide for decks, and one row for workbooks. Chunk IDs and metadata
follow spec 0002 §5-§6. Build-book step chunks arrive with T-009.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

from tokenizers import Tokenizer

EMBEDDING_MODEL = "bge-small-en-v1.5"
CHUNKER_VERSION = "1"
TOKENIZER_PATH = Path(__file__).resolve().parents[1] / "assets" / EMBEDDING_MODEL / "tokenizer.json"

# bge-small-en-v1.5 truncates at 512 tokens, so a longer chunk would have a
# searchable FTS tail but an invisible vector tail. Atomic blocks may still
# exceed this limit; they must never be split.
MAX_SECTION_TOKENS = 512
MIN_SECTION_TOKENS = 50
OVERLAP_TOKENS = 100
BULLET_PATTERN = re.compile(r"^([-*•]|\d+[.)])\s+")

SESSION_PATTERN = re.compile(r"^\s*session\s*(\d{1,2})\b", re.IGNORECASE)
SENTENCE_END = (".", "!", "?")

KNOWN_SHORT_HEADINGS = {
    "challenge",
    "clean-up",
    "cleanup",
    "introduction",
    "materials",
    "share",
    "welcome",
}


@lru_cache(maxsize=1)
def _tokenizer() -> Tokenizer:
    if not TOKENIZER_PATH.is_file():
        raise RuntimeError(
            f"tokenizer asset missing: {TOKENIZER_PATH}. "
            "Reinstall the package or restore the vendored bge tokenizer."
        )
    return Tokenizer.from_file(str(TOKENIZER_PATH))


def count_tokens(text: str) -> int:
    """Count tokens with the embedding model's own tokenizer."""
    return len(_tokenizer().encode(text, add_special_tokens=False).ids)


def truncate_tokens(text: str, max_tokens: int) -> str:
    """Trim text to at most ``max_tokens`` using the embedding tokenizer."""
    tokenizer = _tokenizer()
    encoded = tokenizer.encode(text, add_special_tokens=False)
    if len(encoded.ids) <= max_tokens:
        return text
    return tokenizer.decode(encoded.ids[:max_tokens]).rstrip()


def normalize_text(text: str) -> str:
    return " ".join(text.split())


def session_number(text: str) -> int | None:
    match = SESSION_PATTERN.match(text)
    if not match:
        return None
    value = int(match.group(1))
    return value if 1 <= value <= 10 else None


def is_section_heading(block: dict[str, Any]) -> bool:
    """Keep structural headings and drop font-size false positives.

    The PDF extractor flags every large line as a heading, which includes
    single letters, all-caps fragments such as ``HAVE``, and whole sentences.
    """
    if not block.get("is_heading"):
        return False
    text = normalize_text(str(block.get("text", "")))
    if not 3 <= len(text) <= 100:
        return False
    if not re.search(r"[A-Za-z]", text):
        return False
    if text.endswith(SENTENCE_END):
        return False
    words = text.split()
    if len(words) > 12:
        return False
    if text.isupper() and len(words) == 1 and len(text) < 6:
        return False
    return not (len(words) == 1 and len(text) <= 3 and text.lower() not in KNOWN_SHORT_HEADINGS)


def _union_bbox(blocks: list[dict[str, Any]], page: int) -> list[float] | None:
    boxes = [block["bbox"] for block in blocks if block.get("page") == page and block.get("bbox")]
    if not boxes:
        return None
    return [
        min(box[0] for box in boxes),
        min(box[1] for box in boxes),
        max(box[2] for box in boxes),
        max(box[3] for box in boxes),
    ]


def _chunk(
    *,
    chunk_id: str,
    doc_id: str,
    source_path: str,
    doc_type: str,
    title: str,
    session: int | str | None,
    text: str,
    sha256: str,
    page: int | None = None,
    slide: int | None = None,
    bbox: list[float] | None = None,
    row: int | None = None,
    sheet: str | None = None,
    step: int | None = None,
    crop_path: str | None = None,
    session_id: str | None = None,
    sessionless_reason: str | None = None,
) -> dict[str, Any]:
    if session_id is None and session is not None:
        session_id = f"session-{session}" if str(session).isdigit() else str(session)
    return {
        "chunk_id": chunk_id,
        "doc_id": doc_id,
        "source_path": source_path,
        "source_url": None,
        "doc_type": doc_type,
        "title": title,
        "session": session,
        "session_id": session_id,
        "sessionless_reason": sessionless_reason,
        "page": page,
        "slide": slide,
        "step": step,
        "row": row,
        "sheet": sheet,
        "bbox": bbox,
        "crop_path": crop_path,
        "text": text,
        "age_band": "all",
        "visibility": "kid",
        "rights_status": "provided",
        "approved": True,
        "retrieved_at": None,
        "sha256": sha256,
        "embedding_model": EMBEDDING_MODEL,
        "chunker_version": CHUNKER_VERSION,
    }


def is_atomic_block(block: dict[str, Any]) -> bool:
    """Tables and lists must survive chunking as one unit."""
    if block.get("is_table"):
        return True
    lines = [line.strip() for line in str(block.get("text", "")).splitlines() if line.strip()]
    if len(lines) < 2:
        return False
    bullets = sum(1 for line in lines if BULLET_PATTERN.match(line))
    return bullets >= max(2, int(len(lines) * 0.6))


def _compose(title: str, blocks: list[dict[str, Any]]) -> str:
    body = "\n".join(str(block["text"]).strip() for block in blocks).strip()
    return f"{title}\n{body}" if body else title


def _tail_overlap(
    blocks: list[dict[str, Any]], budget: int = OVERLAP_TOKENS
) -> list[dict[str, Any]]:
    """Take trailing blocks up to the overlap budget; always at least one."""
    if not blocks:
        return []
    tail: list[dict[str, Any]] = []
    total = 0
    for block in reversed(blocks):
        if is_atomic_block(block):
            break
        cost = count_tokens(str(block["text"]))
        if tail and total + cost > budget:
            break
        tail.append(block)
        total += cost
        if total >= budget:
            break
    return list(reversed(tail))


def _pack_section(title: str, blocks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Greedily pack blocks to the token limit, carrying a short overlap."""
    packed: list[dict[str, Any]] = []
    index = 0
    carry: list[dict[str, Any]] = []

    while index < len(blocks) or carry:
        current = list(carry)
        carry = []
        added = 0
        while index < len(blocks):
            block = blocks[index]
            candidate = [*current, block]
            candidate_tokens = count_tokens(_compose(title, candidate))
            if current and candidate_tokens > MAX_SECTION_TOKENS:
                if added == 0:
                    # The carried overlap alone fills the budget; drop it so
                    # the next block can still make progress.
                    current = []
                    continue
                break
            current = candidate
            index += 1
            added += 1
            if candidate_tokens >= MAX_SECTION_TOKENS:
                break
        if not current:
            current = [blocks[index]]
            index += 1
        packed.append(
            {
                "page": int(current[0].get("page") or 1),
                "blocks": current,
                "text": _compose(title, current),
            }
        )
        if index < len(blocks):
            carry = _tail_overlap(current)

    return packed


def is_boilerplate(text: str) -> bool:
    """Legal/trademark slides repeat identically in every deck."""
    normalized = normalize_text(text)
    return normalized.startswith("LEGO, the LEGO logo") and "All rights reserved" in normalized


def deck_session(doc_id: str) -> int | None:
    match = re.fullmatch(r"slides-(\d{1,2})", doc_id)
    if not match:
        return None
    value = int(match.group(1))
    return value if 1 <= value <= 10 else None


def chunk_pptx(document: dict[str, Any], *, sha256: str) -> list[dict[str, Any]]:
    """Chunk a deck one slide at a time; split only oversized slides by bullet."""
    doc_id = document["doc_id"]
    source_path = document["source_path"]
    session = deck_session(doc_id)
    chunks: list[dict[str, Any]] = []

    for slide in document["slides"]:
        number = int(slide["slide"])
        title = str(slide.get("title") or f"Slide {number}")
        bullets = [str(bullet) for bullet in slide.get("bullets", []) if str(bullet).strip()]
        notes = str(slide.get("notes") or "").strip()
        text = str(slide.get("text") or _compose(title, [{"text": b} for b in bullets]))
        if is_boilerplate(text):
            continue

        if count_tokens(text) <= MAX_SECTION_TOKENS:
            groups: list[list[str]] = [bullets]
            texts = [text]
        else:
            groups = []
            current: list[str] = []
            for bullet in bullets:
                candidate = [*current, bullet]
                if (
                    current
                    and count_tokens(_compose(title, [{"text": t} for t in candidate]))
                    > MAX_SECTION_TOKENS
                ):
                    groups.append(current)
                    current = [bullet]
                else:
                    current = candidate
            groups.append(current)
            texts = [_compose(title, [{"text": bullet} for bullet in group]) for group in groups]

        for index, chunk_text in enumerate(texts, start=1):
            if index == len(texts) and notes and not chunk_text.endswith(notes):
                chunk_text = f"{chunk_text}\n{notes}"
            chunks.append(
                _chunk(
                    chunk_id=f"{doc_id}#s{number:02d}#c{index:02d}",
                    doc_id=doc_id,
                    source_path=source_path,
                    doc_type="pptx",
                    title=title,
                    session=session,
                    slide=number,
                    text=chunk_text,
                    sha256=sha256,
                )
            )

    return chunks


def chunk_xlsx(document: dict[str, Any], *, sha256: str) -> list[dict[str, Any]]:
    """Chunk a workbook one non-empty row at a time."""
    doc_id = document["doc_id"]
    source_path = document["source_path"]
    chunks: list[dict[str, Any]] = []
    sequence = 0

    for sheet in document["sheets"]:
        sheet_name = str(sheet["sheet"])
        for row in sheet["rows"]:
            sequence += 1
            values = [str(value).strip() for value in row.get("values", []) if str(value).strip()]
            title = values[0] if values else sheet_name
            chunks.append(
                _chunk(
                    chunk_id=f"{doc_id}#r{sequence:03d}",
                    doc_id=doc_id,
                    source_path=source_path,
                    doc_type="xlsx",
                    title=title,
                    session=None,
                    row=int(row["row"]),
                    sheet=sheet_name,
                    text=str(row["text"]),
                    sha256=sha256,
                )
            )

    return chunks


def _manifest_lookup(
    manifest: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    by_path: dict[str, dict[str, Any]] = {}
    by_name: dict[str, dict[str, Any]] = {}
    for entry in manifest.get("files", []):
        path = str(entry["path"])
        by_path[path] = entry
        by_name[path.rsplit("/", 1)[-1]] = entry
    return by_path, by_name


def _source_entry(
    source_path: str,
    by_path: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    if source_path in by_path:
        return by_path[source_path]
    name = source_path.rsplit("/", 1)[-1]
    if name in by_name:
        return by_name[name]
    raise ValueError(f"source not found in manifest: {source_path}")


def chunk_all(
    raw_dir: Path,
    chunks_dir: Path,
    manifest_path: Path,
    *,
    doc_ids: Sequence[str] | None = None,
) -> list[dict[str, Any]]:
    """Chunk extracted documents and write ``data/chunks/{doc_id}.jsonl``.

    ``doc_ids`` limits the run to those documents. Duplicate detection is
    seeded from the existing chunk files of unselected documents, so a
    targeted re-chunk keeps the same result as a full-corpus run.
    """
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    by_path, by_name = _manifest_lookup(manifest)
    chunks_dir.mkdir(parents=True, exist_ok=True)
    summaries: list[dict[str, Any]] = []
    seen_texts: set[str] = set()
    selected = set(doc_ids) if doc_ids is not None else None
    if selected is not None:
        for path in sorted(chunks_dir.glob("*.jsonl")):
            if path.stem in selected:
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    seen_texts.add(normalize_text(json.loads(line)["text"]).lower())

    for doc_dir in sorted(path for path in raw_dir.iterdir() if path.is_dir()):
        if selected is not None and doc_dir.name not in selected:
            continue
        pages = doc_dir / "pages.json"
        slides = doc_dir / "slides.json"
        sheets = doc_dir / "sheets.json"
        if pages.is_file():
            document = json.loads(pages.read_text(encoding="utf-8"))
        elif slides.is_file():
            document = json.loads(slides.read_text(encoding="utf-8"))
        elif sheets.is_file():
            document = json.loads(sheets.read_text(encoding="utf-8"))
        else:
            continue

        entry = _source_entry(str(document["source_path"]), by_path, by_name)
        source_path = str(entry["path"])
        doc_type = str(entry["kind"])
        document = {**document, "source_path": source_path}

        if doc_type in {"pdf", "pdf_scanned"}:
            chunks = chunk_pdf(document, sha256=str(entry["sha256"]), doc_type=doc_type)
        elif doc_type == "pptx":
            chunks = chunk_pptx(document, sha256=str(entry["sha256"]))
        elif doc_type == "xlsx":
            chunks = chunk_xlsx(document, sha256=str(entry["sha256"]))
        else:
            raise ValueError(f"unsupported document type: {doc_type}")

        unique: list[dict[str, Any]] = []
        duplicates_skipped = 0
        for chunk in chunks:
            key = normalize_text(chunk["text"]).lower()
            if key in seen_texts:
                duplicates_skipped += 1
                continue
            seen_texts.add(key)
            unique.append(chunk)

        destination = chunks_dir / f"{document['doc_id']}.jsonl"
        destination.write_text(
            "".join(
                json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n" for chunk in unique
            ),
            encoding="utf-8",
        )
        summaries.append(
            {
                "doc_id": document["doc_id"],
                "doc_type": doc_type,
                "chunks": len(unique),
                "duplicates_skipped": duplicates_skipped,
                "output": str(destination),
            }
        )

    return summaries


def _pdf_sections(document: dict[str, Any]) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    current_session: int | None = None

    for page in document["pages"]:
        page_number = int(page["page"])
        for raw_block in page["blocks"]:
            block = {**raw_block, "page": page_number}
            text = str(block.get("text", "")).strip()
            if not text:
                continue
            found = session_number(text)
            if found is not None:
                current_session = found
            if is_section_heading(block):
                current = {
                    "title": normalize_text(text),
                    "session": current_session,
                    "page": page["page"],
                    "blocks": [],
                }
                sections.append(current)
                continue
            if current is None:
                current = {
                    "title": document["doc_id"],
                    "session": current_session,
                    "page": page["page"],
                    "blocks": [],
                }
                sections.append(current)
            current["blocks"].append(block)

    return sections


def chunk_pdf(
    document: dict[str, Any],
    *,
    sha256: str,
    doc_type: str = "pdf",
) -> list[dict[str, Any]]:
    """Chunk a text-PDF document by heading section."""
    doc_id = document["doc_id"]
    source_path = document["source_path"]

    drafts: list[dict[str, Any]] = []
    for section in _pdf_sections(document):
        body_blocks = section["blocks"]
        if not any(str(block["text"]).strip() for block in body_blocks):
            continue
        for packed in _pack_section(section["title"], body_blocks):
            drafts.append(
                {
                    "title": section["title"],
                    "session": section["session"],
                    "page": packed["page"],
                    "blocks": packed["blocks"],
                    "text": packed["text"],
                    "tokens": count_tokens(packed["text"]),
                }
            )

    merged: list[dict[str, Any]] = []
    for draft in drafts:
        if merged and draft["tokens"] < MIN_SECTION_TOKENS:
            previous = merged[-1]
            previous["text"] = f"{previous['text']}\n{draft['text']}"
            previous["blocks"].extend(draft["blocks"])
            previous["tokens"] = count_tokens(previous["text"])
            continue
        merged.append(draft)
    if len(merged) > 1 and merged[0]["tokens"] < MIN_SECTION_TOKENS:
        leading = merged.pop(0)
        merged[0]["text"] = f"{leading['text']}\n{merged[0]['text']}"
        merged[0]["blocks"] = [*leading["blocks"], *merged[0]["blocks"]]

    chunks: list[dict[str, Any]] = []
    page_counts: Counter[int] = Counter()
    for draft in merged:
        page = draft["page"]
        page_counts[page] += 1
        chunks.append(
            _chunk(
                chunk_id=f"{doc_id}#p{page:03d}#c{page_counts[page]:02d}",
                doc_id=doc_id,
                source_path=source_path,
                doc_type=doc_type,
                title=draft["title"],
                session=draft["session"],
                page=page,
                bbox=_union_bbox(draft["blocks"], page),
                text=draft["text"],
                sha256=sha256,
            )
        )

    return chunks
