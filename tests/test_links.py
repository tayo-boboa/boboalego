from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.links import (  # noqa: E402
    FetchResult,
    HttpLinkFetcher,
    IndexLink,
    LinkStore,
    dedupe_links,
    extract_index_links,
    normalize_link,
    run_link_cli,
    set_link_approval,
    snapshot_links,
    visible_links,
)


def write_link_pdf(path: Path) -> None:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Session 1: Canopy Connections", fontsize=14)
    page.insert_link(
        {
            "kind": pymupdf.LINK_URI,
            "from": pymupdf.Rect(72, 90, 300, 110),
            "uri": "https://example.com/rainforest?utm_source=test",
        }
    )
    page.insert_text((72, 150), "Video Resources", fontsize=12)
    page.insert_link(
        {
            "kind": pymupdf.LINK_URI,
            "from": pymupdf.Rect(72, 170, 300, 190),
            "uri": "https://youtu.be/abc123?si=tracking",
        }
    )
    document.save(path)
    document.close()


class ExtractIndexLinksTests(unittest.TestCase):
    def test_extracts_source_located_links_with_skipped_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "index.pdf"
            write_link_pdf(path)

            links = extract_index_links(path)

            self.assertEqual(len(links), 2)
            self.assertEqual(links[0].canonical_url, "https://example.com/rainforest")
            self.assertEqual(links[0].status, "pending")
            self.assertEqual(links[0].page, 1)
            self.assertEqual(links[0].section, "Session 1: Canopy Connections")
            self.assertEqual(links[1].domain_class, "youtube")
            self.assertEqual(links[1].status, "skipped")


class FakeFetcher:
    def __init__(self, results: dict[str, FetchResult]) -> None:
        self.results = results
        self.calls: list[str] = []

    def fetch(self, url: str) -> FetchResult:
        self.calls.append(url)
        return self.results[url]


def index_link(
    link_id: str,
    url: str,
    *,
    status: str = "pending",
    skip_reason: str | None = None,
) -> IndexLink:
    return IndexLink(
        link_id=link_id,
        source_url=url,
        canonical_url=url,
        domain_class="other",
        page=2,
        bbox=(10.0, 10.0, 50.0, 30.0),
        section="Session 1: Canopy Connections",
        status=status,
        skip_reason=skip_reason,
    )


class FakeResponse:
    def __init__(self, status_code: int, text: str, url: str) -> None:
        self.status_code = status_code
        self.text = text
        self.url = url


class FakeClient:
    def __init__(self, response: FakeResponse) -> None:
        self.response = response

    def __enter__(self) -> FakeClient:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def get(self, url: str, **kwargs: object) -> FakeResponse:
        return self.response


class LinkCliTests(unittest.TestCase):
    def test_approve_command_updates_visibility_from_cli(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            store = LinkStore(
                data_dir / "raw" / "links",
                chunks_dir=data_dir / "chunks",
            )
            fetcher = FakeFetcher(
                {
                    "https://example.com/rainforest": FetchResult(
                        status_code=200,
                        html="<html>facts</html>",
                        text="Rainforest facts",
                        retrieval_date="2026-12-04T10:00:00+00:00",
                        final_url="https://example.com/rainforest",
                    )
                }
            )
            snapshot_links(
                [index_link("link-001", "https://example.com/rainforest")],
                store,
                fetcher,
            )

            code = run_link_cli(
                [
                    "--data-dir",
                    str(data_dir),
                    "approve",
                    "--link-id",
                    "link-001",
                    "--reviewer",
                    "coach",
                ]
            )

            self.assertEqual(code, 0)
            self.assertEqual(
                [record.status for record in store.load()],
                ["approved"],
            )


class HttpLinkFetcherTests(unittest.TestCase):
    def test_robots_disallow_prevents_the_fetch(self) -> None:
        fetcher = HttpLinkFetcher(robots_allowed=lambda url: False)

        result = fetcher.fetch("https://example.com/blocked")

        self.assertIsNone(result.status_code)
        self.assertEqual(result.error, "robots.txt disallowed")

    def test_fetch_records_http_status_text_and_retrieval_date(self) -> None:
        response = FakeResponse(
            200,
            "<html><script>bad()</script><body><p>Rainforest facts</p></body></html>",
            "https://example.com/rainforest",
        )
        fetcher = HttpLinkFetcher(
            robots_allowed=lambda url: True,
            client_factory=lambda: FakeClient(response),
            now=lambda: "2026-12-04T10:00:00+00:00",
        )

        result = fetcher.fetch("https://example.com/rainforest")

        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.retrieval_date, "2026-12-04T10:00:00+00:00")
        self.assertEqual(result.text, "Rainforest facts")
        self.assertEqual(result.final_url, "https://example.com/rainforest")


class SnapshotLinksTests(unittest.TestCase):
    def test_snapshots_pending_links_and_records_skipped_links(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            store = LinkStore(root / "links", chunks_dir=root / "chunks")
            fetcher = FakeFetcher(
                {
                    "https://example.com/rainforest": FetchResult(
                        status_code=200,
                        html="<html><body><p>Rainforest facts</p></body></html>",
                        text="Rainforest facts",
                        retrieval_date="2026-12-04T10:00:00+00:00",
                        final_url="https://example.com/rainforest",
                        error=None,
                    )
                }
            )

            records = snapshot_links(
                [
                    index_link("link-001", "https://example.com/rainforest"),
                    index_link(
                        "link-002",
                        "https://youtu.be/abc",
                        status="skipped",
                        skip_reason="youtube",
                    ),
                ],
                store,
                fetcher,
            )

            self.assertEqual([record.status for record in records], ["pending", "skipped"])
            self.assertEqual(fetcher.calls, ["https://example.com/rainforest"])
            self.assertTrue((root / "links" / "snapshots" / "link-001.html").is_file())
            self.assertTrue((root / "links" / "snapshots" / "link-001.txt").is_file())
            self.assertEqual(records[0].retrieval_date, "2026-12-04T10:00:00+00:00")


class ApprovalVisibilityTests(unittest.TestCase):
    def test_approval_flips_coach_visibility_without_refetching(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            store = LinkStore(root / "links", chunks_dir=root / "chunks")
            fetcher = FakeFetcher(
                {
                    "https://example.com/rainforest": FetchResult(
                        status_code=200,
                        html="<html>facts</html>",
                        text="Rainforest facts",
                        retrieval_date="2026-12-04T10:00:00+00:00",
                        final_url="https://example.com/rainforest",
                    )
                }
            )
            records = snapshot_links(
                [index_link("link-001", "https://example.com/rainforest")],
                store,
                fetcher,
            )

            self.assertEqual(visible_links(records, role="coach"), ())
            self.assertEqual(visible_links(records, role="kid"), ())

            approved = set_link_approval(
                store,
                "link-001",
                approved=True,
                reviewer="coach",
                date="2026-12-04T10:05:00+00:00",
            )

            self.assertEqual(approved.status, "approved")
            self.assertTrue(approved.approved)
            self.assertEqual(
                [record.link_id for record in visible_links(store.load(), role="coach")],
                ["link-001"],
            )
            self.assertEqual(visible_links(store.load(), role="kid"), ())
            self.assertEqual(fetcher.calls, ["https://example.com/rainforest"])
            chunk = json.loads(
                (root / "chunks" / "link-001.jsonl").read_text(encoding="utf-8")
            )
            self.assertTrue(chunk["approved"])


class NormalizeLinkTests(unittest.TestCase):
    def test_decodes_safelinks_and_strips_tracking_parameters(self) -> None:
        url = (
            "https://nam12.safelinks.protection.outlook.com/"
            "?url=https%3A%2F%2FExample.COM%2FRainforest%2F"
            "%3Futm_source%3Dnewsletter%26_gl%3D1%26id%3D42%23section"
            "&data=abc%3D"
        )

        target = normalize_link(url)

        self.assertEqual(
            target.canonical_url,
            "https://example.com/Rainforest?id=42",
        )
        self.assertIsNone(target.skip_reason)

    def test_skips_youtube_and_book_retail_links(self) -> None:
        youtube = normalize_link("https://youtu.be/ABC123?si=tracking")
        retail = normalize_link(
            "https://www.amazon.com/Some-Book/dp/123?tag=club-20"
        )

        self.assertEqual(youtube.domain_class, "youtube")
        self.assertEqual(youtube.skip_reason, "youtube")
        self.assertEqual(retail.domain_class, "book_retail")
        self.assertEqual(retail.skip_reason, "book_retail")

    def test_dedupes_canonical_urls_and_keeps_source_order(self) -> None:
        targets = dedupe_links(
            [
                "https://Example.com/a/?utm_source=x",
                "https://example.com/a",
                "https://example.com/b#part",
                "https://youtu.be/abc",
            ]
        )

        self.assertEqual(
            [target.canonical_url for target in targets],
            ["https://example.com/a", "https://example.com/b"],
        )
        self.assertEqual(
            [target.skip_reason for target in targets],
            [None, None],
        )
