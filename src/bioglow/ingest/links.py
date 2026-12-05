"""Link extraction, canonicalization, snapshots, and approval-gated visibility."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import parse_qs, unquote, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

_TRACKING_PARAMETERS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "_gl",
    "gclid",
    "fbclid",
    "si",
    "ref",
    "source",
}
_YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
_BOOK_RETAIL_HOSTS = {
    "amazon.com",
    "www.amazon.com",
    "barnesandnoble.com",
    "www.barnesandnoble.com",
    "bookshop.org",
    "www.bookshop.org",
    "books.google.com",
    "indiebound.org",
    "www.indiebound.org",
    "powells.com",
    "www.powells.com",
    "scholastic.com",
    "www.scholastic.com",
}


@dataclass(frozen=True)
class LinkTarget:
    original_url: str
    canonical_url: str
    domain_class: str
    skip_reason: str | None


def _decoded_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.hostname and parsed.hostname.endswith("safelinks.protection.outlook.com"):
        wrapped = parse_qs(parsed.query).get("url", [])
        if wrapped:
            return unquote(wrapped[0])
    return url.strip()


def _domain_class(host: str) -> str:
    normalized = host.casefold().removeprefix("www.")
    if normalized in _YOUTUBE_HOSTS or normalized.endswith(".youtube.com"):
        return "youtube"
    if host.casefold() in _BOOK_RETAIL_HOSTS or normalized in _BOOK_RETAIL_HOSTS:
        return "book_retail"
    if normalized == "firstinspires.org" or normalized.endswith(".firstinspires.org"):
        return "first"
    if normalized == "firstlegoleague.org" or normalized.endswith(".firstlegoleague.org"):
        return "first"
    if normalized == "lego.com" or normalized.endswith(".lego.com"):
        return "lego"
    return "other"


def normalize_link(url: str) -> LinkTarget:
    """Decode wrappers, remove tracking, and classify one source URL."""
    original = url.strip()
    decoded = _decoded_url(original)
    parsed = urlparse(decoded)
    host = (parsed.hostname or "").casefold()
    if parsed.scheme.casefold() not in {"http", "https"}:
        return LinkTarget(original, decoded, "unsupported", "unsupported_scheme")
    if not host:
        return LinkTarget(original, decoded, "unsupported", "missing_host")
    domain_class = _domain_class(host)
    query = [
        (key, value)
        for key, values in parse_qs(parsed.query, keep_blank_values=True).items()
        if key.casefold() not in _TRACKING_PARAMETERS
        for value in values
    ]
    canonical = urlunparse(
        (
            parsed.scheme.casefold(),
            parsed.netloc.casefold(),
            parsed.path.rstrip("/") or "/",
            "",
            "&".join(f"{key}={value}" for key, value in query),
            "",
        )
    )
    skip_reason = domain_class if domain_class in {"youtube", "book_retail"} else None
    return LinkTarget(original, canonical, domain_class, skip_reason)


@dataclass(frozen=True)
class IndexLink:
    link_id: str
    source_url: str
    canonical_url: str
    domain_class: str
    page: int
    bbox: tuple[float, float, float, float]
    section: str
    status: str
    skip_reason: str | None
    aliases: tuple[str, ...] = ()


def _nearest_section(page: object, rect: object) -> str:
    blocks = page.get_text("blocks")  # type: ignore[attr-defined]
    candidates: list[tuple[float, str]] = []
    for block in blocks:
        if len(block) < 5:
            continue
        x0, y0, x1, y1, text = block[:5]
        if float(y1) > float(rect.y0):  # type: ignore[attr-defined]
            continue
        label = " ".join(str(text).split())
        if label:
            candidates.append((float(y1), label))
    if not candidates:
        return "uncategorized"
    return max(candidates, key=lambda item: item[0])[1]


def extract_index_links(path: Path) -> tuple[IndexLink, ...]:
    """Extract deduped, source-located links from an index PDF's annotations."""
    import pymupdf

    document = pymupdf.open(path)  # type: ignore[no-untyped-call]
    links: list[IndexLink] = []
    seen: dict[str, int] = {}
    try:
        for page_number, page in enumerate(document, start=1):  # type: ignore[arg-type, var-annotated]
            for raw_link in page.get_links():
                uri = raw_link.get("uri")
                if not isinstance(uri, str) or not uri.strip():
                    continue
                target = normalize_link(uri)
                if target.canonical_url in seen:
                    index = seen[target.canonical_url]
                    existing = links[index]
                    if (
                        uri not in existing.aliases
                        and uri != existing.source_url
                    ):
                        links[index] = replace(
                            existing, aliases=existing.aliases + (uri,)
                        )
                    continue
                seen[target.canonical_url] = len(links)
                rect = raw_link.get("from")
                bbox = (
                    float(rect.x0),
                    float(rect.y0),
                    float(rect.x1),
                    float(rect.y1),
                )
                links.append(
                    IndexLink(
                        link_id=f"link-{len(links) + 1:03d}",
                        source_url=uri,
                        canonical_url=target.canonical_url,
                        domain_class=target.domain_class,
                        page=page_number,
                        bbox=bbox,
                        section=_nearest_section(page, rect),
                        status=(
                            "skipped" if target.skip_reason is not None else "pending"
                        ),
                        skip_reason=target.skip_reason,
                    )
                )
    finally:
        document.close()  # type: ignore[no-untyped-call]
    return tuple(links)


@dataclass(frozen=True)
class FetchResult:
    status_code: int | None
    html: str
    text: str
    retrieval_date: str
    final_url: str | None
    error: str | None = None
    sections: tuple[tuple[str, str], ...] = ()


class LinkFetcher(Protocol):
    def fetch(self, url: str) -> FetchResult: ...


_USER_AGENT = "BIOGLOWCompanion/0.1 (local club use)"


class _ReadableText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.casefold() in {"script", "style"}:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.casefold() in {"script", "style"} and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip_depth and data.strip():
            self.parts.append(" ".join(data.split()))


def _readable_text(html: str) -> str:
    parser = _ReadableText()
    parser.feed(html)
    return " ".join(parser.parts)


class _ReadableSections(HTMLParser):
    """Group page text under the nearest heading for reviewable sections."""

    _HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
    _BLOCKS = {"p", "li", "div", "br", "tr"}

    def __init__(self) -> None:
        super().__init__()
        self.sections: list[tuple[str, str]] = []
        self._heading = ""
        self._heading_parts: list[str] = []
        self._body_parts: list[str] = []
        self._in_heading = False
        self._skip_depth = 0

    def _flush(self) -> None:
        body = " ".join(" ".join(self._body_parts).split())
        if body:
            self.sections.append((self._heading, body))
        self._body_parts = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        name = tag.casefold()
        if name in {"script", "style"}:
            self._skip_depth += 1
        elif name in self._HEADINGS:
            self._flush()
            self._in_heading = True
            self._heading_parts = []
        elif name in self._BLOCKS and not self._in_heading:
            self._body_parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        name = tag.casefold()
        if name in {"script", "style"} and self._skip_depth:
            self._skip_depth -= 1
        elif name in self._HEADINGS and self._in_heading:
            self._heading = " ".join(" ".join(self._heading_parts).split())
            self._heading_parts = []
            self._in_heading = False
        elif name in self._BLOCKS:
            self._body_parts.append(" ")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._in_heading:
            self._heading_parts.append(data)
        elif data.strip():
            self._body_parts.append(" ".join(data.split()))

    def close(self) -> None:
        super().close()
        self._flush()


def _readable_sections(html: str) -> tuple[tuple[str, str], ...]:
    parser = _ReadableSections()
    parser.feed(html)
    parser.close()
    return tuple(parser.sections)


class HttpLinkFetcher:
    """Fetch links once per second with robots.txt and a 15-second timeout."""

    def __init__(
        self,
        *,
        robots_allowed: Callable[[str], bool] | None = None,
        client_factory: Callable[[], Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], str] | None = None,
    ) -> None:
        self._robots_allowed = robots_allowed or self._default_robots_allowed
        self._client_factory = client_factory or self._default_client
        self._sleep = sleep
        self._now = now or (lambda: datetime.now(UTC).isoformat(timespec="seconds"))
        self._last_request: float | None = None
        self._robots_cache: dict[str, bool] = {}

    @staticmethod
    def _default_client() -> Any:
        import httpx

        return httpx.Client(
            timeout=15.0,
            headers={"User-Agent": _USER_AGENT},
        )

    def _default_robots_allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        host_key = f"{parsed.scheme}://{parsed.netloc}"
        if host_key in self._robots_cache:
            return self._robots_cache[host_key]
        robots_url = f"{host_key}/robots.txt"
        try:
            with self._client_factory() as client:
                response = client.get(robots_url, follow_redirects=True)
            parser = RobotFileParser()
            parser.parse(str(response.text).splitlines())
            allowed = parser.can_fetch(_USER_AGENT, url)
        except Exception:
            allowed = True
        self._robots_cache[host_key] = allowed
        return allowed

    def _rate_limit(self) -> None:
        current = time.monotonic()
        if self._last_request is not None:
            remaining = 1.0 - (current - self._last_request)
            if remaining > 0:
                self._sleep(remaining)
        self._last_request = time.monotonic()

    def fetch(self, url: str) -> FetchResult:
        if not self._robots_allowed(url):
            return FetchResult(
                status_code=None,
                html="",
                text="",
                retrieval_date=self._now(),
                final_url=None,
                error="robots.txt disallowed",
            )
        self._rate_limit()
        try:
            with self._client_factory() as client:
                response = client.get(url, follow_redirects=True)
        except Exception as exc:
            return FetchResult(
                status_code=None,
                html="",
                text="",
                retrieval_date=self._now(),
                final_url=None,
                error=str(exc),
            )
        html = str(response.text)
        return FetchResult(
            status_code=int(response.status_code),
            html=html,
            text=_readable_text(html),
            retrieval_date=self._now(),
            final_url=str(response.url),
            sections=_readable_sections(html),
        )


@dataclass(frozen=True)
class LinkRecord:
    link_id: str
    source_url: str
    canonical_url: str
    domain_class: str
    page: int
    bbox: tuple[float, float, float, float]
    section: str
    status: str
    skip_reason: str | None
    http_status: int | None
    retrieval_date: str | None
    html_path: str | None
    text_path: str | None
    error: str | None
    approved: bool
    review_state: str
    chunk_id: str | None
    approved_by: str | None = None
    approved_at: str | None = None
    source_hash: str | None = None
    rights_status: str = "unknown"
    aliases: tuple[str, ...] = ()
    duplicate_of: str | None = None


@dataclass(frozen=True)
class LinkSection:
    section_id: str
    link_id: str
    source_url: str
    canonical_url: str
    source_hash: str
    retrieval_date: str | None
    rights_status: str
    page: int
    bbox: tuple[float, float, float, float]
    heading: str
    text: str
    locator: dict[str, Any]
    approved: bool
    review_state: str
    approved_by: str | None = None
    approved_at: str | None = None
    aliases: tuple[str, ...] = ()
    audience: str = "unknown"


LINK_CONSUMER_USES = frozenset({"course_authoring", "child_game_suggestion"})
PERMITTED_LINK_RIGHTS = frozenset({"article_snapshot", "provided", "local"})
CHILD_LINK_AUDIENCES = frozenset({"learner", "mixed"})


class LinkStore:
    """Deterministic JSONL link state plus per-link snapshot artifacts."""

    def __init__(self, root: Path, *, chunks_dir: Path | None = None) -> None:
        self.root = Path(root)
        self.chunks_dir = Path(chunks_dir) if chunks_dir is not None else None

    @property
    def records_path(self) -> Path:
        return self.root / "links.jsonl"

    @property
    def sections_path(self) -> Path:
        return self.root / "sections.jsonl"

    def save(self, records: Sequence[LinkRecord]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.records_path.write_text(
            "".join(
                json.dumps(asdict(record), ensure_ascii=False, sort_keys=True) + "\n"
                for record in records
            ),
            encoding="utf-8",
        )

    def load(self) -> tuple[LinkRecord, ...]:
        if not self.records_path.is_file():
            return ()
        records: list[LinkRecord] = []
        for line in self.records_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            raw["aliases"] = tuple(raw.get("aliases") or ())
            raw["bbox"] = tuple(raw.get("bbox") or ())
            records.append(LinkRecord(**raw))
        return tuple(records)

    def save_sections(self, sections: Sequence[LinkSection]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.sections_path.write_text(
            "".join(
                json.dumps(asdict(section), ensure_ascii=False, sort_keys=True) + "\n"
                for section in sections
            ),
            encoding="utf-8",
        )

    def load_sections(self) -> tuple[LinkSection, ...]:
        if not self.sections_path.is_file():
            return ()
        sections: list[LinkSection] = []
        for line in self.sections_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            raw["aliases"] = tuple(raw.get("aliases") or ())
            raw["bbox"] = tuple(raw.get("bbox") or ())
            sections.append(LinkSection(**raw))
        return tuple(sections)

    def write_chunks(self, records: Sequence[LinkRecord]) -> None:
        if self.chunks_dir is None:
            return
        self.chunks_dir.mkdir(parents=True, exist_ok=True)
        for record in records:
            chunk_path = self.chunks_dir / f"{record.link_id}.jsonl"
            if not record.text_path:
                chunk_path.unlink(missing_ok=True)
                continue
            text_path = self.root / record.text_path
            text = text_path.read_text(encoding="utf-8") if text_path.is_file() else ""
            chunk = {
                "chunk_id": record.chunk_id,
                "doc_id": record.link_id,
                "source_path": record.text_path,
                "source_url": record.canonical_url,
                "doc_type": "link",
                "title": record.section,
                "session": None,
                "page": record.page,
                "slide": None,
                "step": None,
                "bbox": list(record.bbox),
                "crop_path": None,
                "text": text,
                "rights_status": "article_snapshot",
                "approved": record.approved,
                "review_state": record.review_state,
                "visibility": "coach",
                "link_schema_version": "1",
                "link_status": record.status,
                "link_domain_class": record.domain_class,
                "link_retrieval_date": record.retrieval_date,
                "link_section": record.section,
                "link_skip_reason": record.skip_reason,
            }
            chunk_path.write_text(
                json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n",
                encoding="utf-8",
            )

    def write_section_chunks(self, sections: Sequence[LinkSection]) -> None:
        if self.chunks_dir is None:
            return
        self.chunks_dir.mkdir(parents=True, exist_ok=True)
        for section in sections:
            chunk = {
                "chunk_id": section.section_id,
                "doc_id": section.link_id,
                "source_path": None,
                "source_url": section.canonical_url,
                "doc_type": "link",
                "unit_type": "link_section",
                "title": section.heading,
                "session": None,
                "page": section.page,
                "slide": None,
                "step": None,
                "bbox": list(section.bbox),
                "crop_path": None,
                "text": section.text,
                "rights_status": section.rights_status,
                "approved": section.approved,
                "review_state": section.review_state,
                "visibility": "coach",
                "link_schema_version": "2",
                "link_section_id": section.section_id,
                "link_section_heading": section.heading,
                "link_section_index": section.locator.get("section_index"),
                "link_retrieval_date": section.retrieval_date,
                "link_source_hash": section.source_hash,
                "link_aliases": list(section.aliases),
            }
            (self.chunks_dir / f"{section.section_id}.jsonl").write_text(
                json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n",
                encoding="utf-8",
            )


def _snapshot_record(
    link: IndexLink,
    *,
    status: str,
    http_status: int | None = None,
    retrieval_date: str | None = None,
    html_path: str | None = None,
    text_path: str | None = None,
    error: str | None = None,
    source_hash: str | None = None,
    rights_status: str = "unknown",
    duplicate_of: str | None = None,
) -> LinkRecord:
    return LinkRecord(
        link_id=link.link_id,
        source_url=link.source_url,
        canonical_url=link.canonical_url,
        domain_class=link.domain_class,
        page=link.page,
        bbox=link.bbox,
        section=link.section,
        status=status,
        skip_reason=link.skip_reason,
        http_status=http_status,
        retrieval_date=retrieval_date,
        html_path=html_path,
        text_path=text_path,
        error=error,
        approved=False,
        review_state="pending",
        chunk_id=f"{link.link_id}#c01" if text_path else None,
        source_hash=source_hash,
        rights_status=rights_status,
        aliases=link.aliases,
        duplicate_of=duplicate_of,
    )


def _build_link_sections(
    link: IndexLink,
    result: FetchResult,
    source_hash: str,
) -> tuple[LinkSection, ...]:
    raw_sections = result.sections or (
        (link.section or "Page content", result.text),
    )
    sections: list[LinkSection] = []
    for index, (heading, text) in enumerate(raw_sections):
        body = " ".join(text.split())
        if not body:
            continue
        normalized_heading = " ".join(heading.split()) or (
            link.section or "Page content"
        )
        sections.append(
            LinkSection(
                section_id=f"{link.link_id}#s{len(sections) + 1:02d}",
                link_id=link.link_id,
                source_url=link.source_url,
                canonical_url=link.canonical_url,
                source_hash=source_hash,
                retrieval_date=result.retrieval_date,
                rights_status="article_snapshot",
                page=link.page,
                bbox=link.bbox,
                heading=normalized_heading,
                text=body,
                locator={
                    "link_id": link.link_id,
                    "canonical_url": link.canonical_url,
                    "source_url": link.source_url,
                    "section_index": index,
                    "heading": normalized_heading,
                    "page": link.page,
                    "bbox": list(link.bbox),
                },
                approved=False,
                review_state="pending",
                aliases=link.aliases,
            )
        )
    return tuple(sections)


def snapshot_links(
    links: Sequence[IndexLink],
    store: LinkStore,
    fetcher: LinkFetcher,
) -> tuple[LinkRecord, ...]:
    """Snapshot permitted links and record every source URL's status."""
    records: list[LinkRecord] = []
    sections: list[LinkSection] = []
    hash_to_index: dict[str, int] = {}
    snapshots = store.root / "snapshots"
    snapshots.mkdir(parents=True, exist_ok=True)
    for link in links:
        if link.status == "skipped" or link.skip_reason is not None:
            records.append(_snapshot_record(link, status="skipped"))
            continue
        try:
            result = fetcher.fetch(link.canonical_url)
        except Exception as exc:  # pragma: no cover - defensive boundary
            records.append(_snapshot_record(link, status="failed", error=str(exc)))
            continue
        if (
            result.error is not None
            or result.status_code is None
            or not 200 <= result.status_code < 300
        ):
            records.append(
                _snapshot_record(
                    link,
                    status="failed",
                    http_status=result.status_code,
                    retrieval_date=result.retrieval_date,
                    error=result.error or f"HTTP {result.status_code}",
                )
            )
            continue
        html_path = snapshots / f"{link.link_id}.html"
        text_path = snapshots / f"{link.link_id}.txt"
        html_path.write_text(result.html, encoding="utf-8")
        text_path.write_text(result.text, encoding="utf-8")
        source_hash = hashlib.sha256(result.text.encode("utf-8")).hexdigest()
        if source_hash in hash_to_index:
            first_index = hash_to_index[source_hash]
            first = records[first_index]
            aliases = first.aliases
            if (
                link.canonical_url not in aliases
                and link.canonical_url != first.canonical_url
            ):
                aliases = aliases + (link.canonical_url,)
                records[first_index] = replace(first, aliases=aliases)
            records.append(
                _snapshot_record(
                    link,
                    status="duplicate",
                    http_status=result.status_code,
                    retrieval_date=result.retrieval_date,
                    html_path=html_path.relative_to(store.root).as_posix(),
                    text_path=text_path.relative_to(store.root).as_posix(),
                    source_hash=source_hash,
                    rights_status="article_snapshot",
                    duplicate_of=first.link_id,
                )
            )
            continue
        hash_to_index[source_hash] = len(records)
        sections.extend(_build_link_sections(link, result, source_hash))
        records.append(
            _snapshot_record(
                link,
                status="pending",
                http_status=result.status_code,
                retrieval_date=result.retrieval_date,
                html_path=html_path.relative_to(store.root).as_posix(),
                text_path=text_path.relative_to(store.root).as_posix(),
                source_hash=source_hash,
                rights_status="article_snapshot",
            )
        )
    store.save(records)
    store.save_sections(sections)
    store.write_chunks(records)
    store.write_section_chunks(sections)
    return tuple(records)


def visible_links(
    records: Sequence[LinkRecord],
    *,
    role: str,
) -> tuple[LinkRecord, ...]:
    """Return approved links to the coach view; never expose links to children."""
    if role != "coach":
        return ()
    return tuple(record for record in records if record.approved)


def visible_link_sections(
    sections: Sequence[LinkSection],
    *,
    role: str,
) -> tuple[LinkSection, ...]:
    """Return only coach-approved link sections; children never receive links."""
    if role != "coach":
        return ()
    return tuple(section for section in sections if section.approved)


def set_section_approval(
    store: LinkStore,
    section_id: str,
    *,
    approved: bool,
    reviewer: str,
    date: str,
) -> LinkSection:
    """Approve or reject one candidate section without approving the whole link."""
    sections = list(store.load_sections())
    for index, section in enumerate(sections):
        if section.section_id != section_id:
            continue
        updated = replace(
            section,
            approved=approved,
            review_state="approved" if approved else "rejected",
            approved_by=reviewer,
            approved_at=date,
        )
        sections[index] = updated
        store.save_sections(sections)
        store.write_section_chunks(sections)
        return updated
    raise KeyError(f"Unknown section_id {section_id!r}.")


@dataclass(frozen=True)
class LinkReport:
    total_links: int
    fetched_link_ids: tuple[str, ...]
    unavailable_link_ids: tuple[str, ...]
    duplicate_link_ids: tuple[str, ...]
    section_count: int
    covered_section_ids: tuple[str, ...]
    needs_review_section_ids: tuple[str, ...]
    rejected_section_ids: tuple[str, ...]


def build_link_report(
    records: Sequence[LinkRecord],
    sections: Sequence[LinkSection],
) -> LinkReport:
    """Report approved coverage separately from pending and unavailable links."""
    unavailable = tuple(
        record.link_id
        for record in records
        if record.status in {"failed", "skipped"}
    )
    duplicates = tuple(
        record.link_id for record in records if record.status == "duplicate"
    )
    fetched = tuple(
        record.link_id
        for record in records
        if record.status in {"pending", "approved", "rejected", "duplicate"}
        and record.http_status is not None
        and bool(record.text_path)
    )
    covered = tuple(
        section.section_id for section in sections if section.approved
    )
    needs_review = tuple(
        section.section_id
        for section in sections
        if section.review_state == "pending"
    )
    rejected = tuple(
        section.section_id
        for section in sections
        if section.review_state == "rejected"
    )
    return LinkReport(
        total_links=len(records),
        fetched_link_ids=fetched,
        unavailable_link_ids=unavailable,
        duplicate_link_ids=duplicates,
        section_count=len(sections),
        covered_section_ids=covered,
        needs_review_section_ids=needs_review,
        rejected_section_ids=rejected,
    )


@dataclass(frozen=True)
class LinkSuggestion:
    section_id: str
    link_id: str
    canonical_url: str
    source_hash: str
    retrieval_date: str | None
    rights_status: str
    audience: str
    locator: dict[str, Any]
    heading: str
    text: str
    approval_state: str
    supplemental: bool
    curriculum_aligned: bool


@dataclass(frozen=True)
class ExcludedLinkSection:
    section_id: str
    link_id: str
    canonical_url: str
    reason_code: str
    reason: str


@dataclass(frozen=True)
class LinkSuggestionBatch:
    consumer: str
    eligible: tuple[LinkSuggestion, ...]
    excluded: tuple[ExcludedLinkSection, ...]


def release_link_suggestions(
    records: Sequence[LinkRecord],
    sections: Sequence[LinkSection],
    *,
    consumer: str,
) -> LinkSuggestionBatch:
    """Release approved link sections for one downstream consumer.

    Every released section stays supplemental: no section-level crosswalk is
    stored, so it is never labelled curriculum-aligned.
    """
    if consumer not in LINK_CONSUMER_USES:
        raise ValueError(
            f"Unsupported consumer {consumer!r}; expected one of "
            f"{sorted(LINK_CONSUMER_USES)}."
        )
    records_by_id = {record.link_id: record for record in records}
    eligible: list[LinkSuggestion] = []
    excluded: list[ExcludedLinkSection] = []

    for section in sections:
        record = records_by_id.get(section.link_id)
        reason: tuple[str, str] | None = None
        if record is None:
            reason = ("source_missing", "link source record is missing")
        elif record.status in {"failed", "skipped", "duplicate"}:
            reason = (
                "source_unavailable",
                f"link source status is {record.status!r}",
            )
        elif section.rights_status not in PERMITTED_LINK_RIGHTS:
            reason = (
                "rights_not_permitted",
                f"rights_status {section.rights_status!r} is not permitted",
            )
        elif (
            record.source_hash is not None
            and section.source_hash != record.source_hash
        ):
            reason = (
                "snapshot_changed",
                "section hash does not match the current source snapshot",
            )
        elif not section.approved or section.review_state != "approved":
            reason = (
                "section_not_approved",
                f"section review_state is {section.review_state!r}",
            )
        elif consumer == "child_game_suggestion":
            if section.audience == "unknown":
                reason = (
                    "audience_unknown",
                    "unknown audience is not eligible for child-facing use",
                )
            elif section.audience not in CHILD_LINK_AUDIENCES:
                reason = (
                    "audience_disallowed",
                    f"audience {section.audience!r} is not child-facing",
                )
        if reason is not None:
            excluded.append(
                ExcludedLinkSection(
                    section_id=section.section_id,
                    link_id=section.link_id,
                    canonical_url=section.canonical_url,
                    reason_code=reason[0],
                    reason=reason[1],
                )
            )
            continue
        eligible.append(
            LinkSuggestion(
                section_id=section.section_id,
                link_id=section.link_id,
                canonical_url=section.canonical_url,
                source_hash=section.source_hash,
                retrieval_date=section.retrieval_date,
                rights_status=section.rights_status,
                audience=section.audience,
                locator=dict(section.locator),
                heading=section.heading,
                text=section.text,
                approval_state=section.review_state,
                supplemental=True,
                curriculum_aligned=False,
            )
        )
    return LinkSuggestionBatch(
        consumer=consumer,
        eligible=tuple(eligible),
        excluded=tuple(excluded),
    )


def set_link_approval(
    store: LinkStore,
    link_id: str,
    *,
    approved: bool,
    reviewer: str,
    date: str,
) -> LinkRecord:
    """Approve or reject a snapshot and all of its sections without refetching."""
    records = list(store.load())
    for index, record in enumerate(records):
        if record.link_id != link_id:
            continue
        updated = replace(
            record,
            status="approved" if approved else "rejected",
            approved=approved,
            review_state="approved" if approved else "rejected",
            approved_by=reviewer,
            approved_at=date,
        )
        records[index] = updated
        sections = [
            replace(
                section,
                approved=approved,
                review_state="approved" if approved else "rejected",
                approved_by=reviewer,
                approved_at=date,
            )
            if section.link_id == link_id
            else section
            for section in store.load_sections()
        ]
        store.save(records)
        store.save_sections(sections)
        store.write_chunks(records)
        store.write_section_chunks(sections)
        return updated
    raise KeyError(f"Unknown link_id {link_id!r}.")


def run_link_cli(argv: Sequence[str] | None = None) -> int:
    """Extract, snapshot, list, and approve/reject links."""
    import argparse
    import sys

    repo_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description="T-010 link snapshot and approval queue.")
    parser.add_argument("--data-dir", type=Path, default=repo_root / "data")
    parser.add_argument(
        "--index",
        type=Path,
        default=repo_root
        / "docs/source/First-Inspires/First-Inspires/Team Resources"
        / "Supporting-Material-Index-Page.pdf",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    extract_parser = subparsers.add_parser("extract")
    extract_parser.add_argument("--report", type=Path, default=None)
    snapshot_parser = subparsers.add_parser("snapshot")
    snapshot_parser.add_argument("--limit", type=int, default=None)
    list_parser = subparsers.add_parser("list")
    list_parser.add_argument("--status", default=None)
    for command in ("approve", "reject"):
        approval_parser = subparsers.add_parser(command)
        approval_parser.add_argument("--link-id", required=True)
        approval_parser.add_argument("--reviewer", required=True)
    for command in ("approve-section", "reject-section"):
        section_parser = subparsers.add_parser(command)
        section_parser.add_argument("--section-id", required=True)
        section_parser.add_argument("--reviewer", required=True)
    sections_parser = subparsers.add_parser("sections")
    sections_parser.add_argument("--status", default=None)
    subparsers.add_parser("report")
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir)
    store = LinkStore(data_dir / "raw" / "links", chunks_dir=data_dir / "chunks")
    if args.command in {"approve-section", "reject-section"}:
        try:
            section = set_section_approval(
                store,
                args.section_id,
                approved=args.command == "approve-section",
                reviewer=args.reviewer,
                date=datetime.now(UTC).isoformat(timespec="seconds"),
            )
        except KeyError as exc:
            print(f"T-057 error: {exc}", file=sys.stderr)
            return 2
        print(f"{section.section_id}: {section.review_state}")
        return 0

    if args.command == "sections":
        for section in store.load_sections():
            if args.status is None or section.review_state == args.status:
                print(
                    f"{section.section_id}\t{section.review_state}\t"
                    f"{section.canonical_url}\t{section.heading}"
                )
        return 0

    if args.command == "report":
        report = build_link_report(store.load(), store.load_sections())
        print(json.dumps(asdict(report), ensure_ascii=False, sort_keys=True))
        return 0

    if args.command == "approve" or args.command == "reject":
        try:
            record = set_link_approval(
                store,
                args.link_id,
                approved=args.command == "approve",
                reviewer=args.reviewer,
                date=datetime.now(UTC).isoformat(timespec="seconds"),
            )
        except KeyError as exc:
            print(f"T-010 error: {exc}", file=sys.stderr)
            return 2
        print(f"{record.link_id}: {record.status}")
        return 0

    if args.command == "list":
        records = store.load()
        for record in records:
            if args.status is None or record.status == args.status:
                print(f"{record.link_id}\t{record.status}\t{record.canonical_url}")
        return 0

    try:
        links = extract_index_links(Path(args.index))
    except (OSError, ValueError) as exc:
        print(f"T-010 error: {exc}", file=sys.stderr)
        return 2

    if args.command == "extract":
        report_path = args.report or (data_dir / "raw" / "links" / "index.jsonl")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            "".join(
                json.dumps(asdict(link), ensure_ascii=False, sort_keys=True) + "\n"
                for link in links
            ),
            encoding="utf-8",
        )
        counts = {
            status: sum(1 for link in links if link.status == status)
            for status in ("pending", "skipped")
        }
        print(f"T-010 extracted {len(links)} links ({counts}) -> {report_path}")
        return 0

    selected = links[: args.limit] if args.limit is not None else links
    records = snapshot_links(selected, store, HttpLinkFetcher())
    counts = {
        status: sum(1 for record in records if record.status == status)
        for status in ("pending", "skipped", "failed")
    }
    print(f"T-010 snapshotted {len(records)} links ({counts}) -> {store.records_path}")
    return 0


def dedupe_links(urls: Iterable[str]) -> tuple[LinkTarget, ...]:
    """Canonicalize links, drop skipped domains, and preserve first-seen order."""
    seen: set[str] = set()
    targets: list[LinkTarget] = []
    for url in urls:
        target = normalize_link(url)
        if target.skip_reason is not None or target.canonical_url in seen:
            continue
        seen.add(target.canonical_url)
        targets.append(target)
    return tuple(targets)
