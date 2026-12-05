from __future__ import annotations

import hashlib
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
    IndexLink,
    LinkStore,
    build_link_report,
    extract_index_links,
    set_link_approval,
    set_section_approval,
    snapshot_links,
    visible_link_sections,
)


def index_link(
    link_id: str,
    url: str,
    *,
    aliases: tuple[str, ...] = (),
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
        aliases=aliases,
    )


class FakeFetcher:
    def __init__(self, results: dict[str, FetchResult]) -> None:
        self.results = results
        self.calls: list[str] = []

    def fetch(self, url: str) -> FetchResult:
        self.calls.append(url)
        return self.results[url]


def fetched_result(
    *,
    text: str = "Rainforest facts Plant trees.",
    sections: tuple[tuple[str, str], ...] = (
        ("Rainforest facts", "The rainforest is wet."),
        ("Actions", "Plant trees."),
    ),
) -> FetchResult:
    return FetchResult(
        status_code=200,
        html="<html><body><p>Rainforest facts</p></body></html>",
        text=text,
        retrieval_date="2026-12-05T10:00:00+00:00",
        final_url=None,
        sections=sections,
    )


class LinkSectionSnapshotTests(unittest.TestCase):
    def test_snapshot_preserves_hash_rights_aliases_and_sections(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            store = LinkStore(root / "links", chunks_dir=root / "chunks")
            fetcher = FakeFetcher(
                {"https://example.com/rainforest": fetched_result()}
            )

            records = snapshot_links(
                [
                    index_link(
                        "link-001",
                        "https://example.com/rainforest",
                        aliases=("https://example.com/rainforest-alias",),
                    )
                ],
                store,
                fetcher,
            )

            record = records[0]
            text = "Rainforest facts Plant trees."
            self.assertEqual(
                record.source_hash,
                hashlib.sha256(text.encode("utf-8")).hexdigest(),
            )
            self.assertEqual(record.rights_status, "article_snapshot")
            self.assertEqual(
                record.aliases, ("https://example.com/rainforest-alias",)
            )
            self.assertFalse(record.approved)
            self.assertEqual(record.review_state, "pending")

            sections = store.load_sections()
            self.assertEqual(
                [section.section_id for section in sections],
                ["link-001#s01", "link-001#s02"],
            )
            self.assertEqual(
                [section.heading for section in sections],
                ["Rainforest facts", "Actions"],
            )
            self.assertEqual(sections[0].locator["section_index"], 0)
            self.assertEqual(sections[0].locator["page"], 2)
            self.assertFalse(sections[0].approved)
            self.assertEqual(sections[0].review_state, "pending")

            chunk = json.loads(
                (root / "chunks" / "link-001#s01.jsonl").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(chunk["link_section_id"], "link-001#s01")
            self.assertEqual(chunk["link_section_heading"], "Rainforest facts")
            self.assertFalse(chunk["approved"])
            self.assertTrue((root / "chunks" / "link-001.jsonl").is_file())


class LinkSectionApprovalTests(unittest.TestCase):
    def snapshot(self, store: LinkStore) -> None:
        snapshot_links(
            [index_link("link-001", "https://example.com/rainforest")],
            store,
            FakeFetcher({"https://example.com/rainforest": fetched_result()}),
        )

    def test_approving_one_section_does_not_approve_the_other(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            store = LinkStore(root / "links", chunks_dir=root / "chunks")
            self.snapshot(store)

            set_section_approval(
                store,
                "link-001#s01",
                approved=True,
                reviewer="coach",
                date="2026-12-05T10:05:00+00:00",
            )

            visible = visible_link_sections(store.load_sections(), role="coach")
            self.assertEqual([section.section_id for section in visible], ["link-001#s01"])
            self.assertFalse(store.load()[0].approved)
            first = json.loads(
                (root / "chunks" / "link-001#s01.jsonl").read_text(encoding="utf-8")
            )
            second = json.loads(
                (root / "chunks" / "link-001#s02.jsonl").read_text(encoding="utf-8")
            )
            self.assertTrue(first["approved"])
            self.assertFalse(second["approved"])
            self.assertEqual(visible_link_sections(store.load_sections(), role="kid"), ())

    def test_link_approval_approves_every_section(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            store = LinkStore(root / "links", chunks_dir=root / "chunks")
            self.snapshot(store)

            set_link_approval(
                store,
                "link-001",
                approved=True,
                reviewer="coach",
                date="2026-12-05T10:05:00+00:00",
            )

            sections = store.load_sections()
            self.assertTrue(all(section.approved for section in sections))
            self.assertEqual(
                [section.section_id for section in visible_link_sections(sections, role="coach")],
                ["link-001#s01", "link-001#s02"],
            )

    def test_cli_approves_one_section(self) -> None:
        from bioglow.ingest.links import run_link_cli

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            store = LinkStore(
                root / "raw" / "links", chunks_dir=root / "chunks"
            )
            self.snapshot(store)

            code = run_link_cli(
                [
                    "--data-dir",
                    str(root),
                    "approve-section",
                    "--section-id",
                    "link-001#s02",
                    "--reviewer",
                    "coach",
                ]
            )

            self.assertEqual(code, 0)
            approved = {
                section.section_id
                for section in store.load_sections()
                if section.approved
            }
            self.assertEqual(approved, {"link-001#s02"})


class LinkDeduplicationTests(unittest.TestCase):
    def test_content_duplicate_keeps_citation_history(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            store = LinkStore(root / "links", chunks_dir=root / "chunks")
            fetcher = FakeFetcher(
                {
                    "https://example.com/a": fetched_result(),
                    "https://example.com/b": fetched_result(),
                }
            )

            records = snapshot_links(
                [
                    index_link("link-001", "https://example.com/a"),
                    index_link("link-002", "https://example.com/b"),
                ],
                store,
                fetcher,
            )

            self.assertEqual(records[0].status, "pending")
            self.assertEqual(records[1].status, "duplicate")
            self.assertEqual(records[1].duplicate_of, "link-001")
            self.assertIn("https://example.com/b", records[0].aliases)
            self.assertEqual(
                [section.section_id for section in store.load_sections()],
                ["link-001#s01", "link-001#s02"],
            )

    def test_extraction_retains_url_aliases(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "index.pdf"
            document = pymupdf.open()
            page = document.new_page()
            page.insert_text((72, 72), "Resources", fontsize=14)
            for index, url in enumerate(
                (
                    "https://example.com/a?utm_source=one",
                    "https://example.com/a?utm_source=two",
                )
            ):
                page.insert_link(
                    {
                        "kind": pymupdf.LINK_URI,
                        "from": pymupdf.Rect(72, 90 + index * 30, 300, 110 + index * 30),
                        "uri": url,
                    }
                )
            document.save(path)
            document.close()

            links = extract_index_links(path)

            self.assertEqual(len(links), 1)
            self.assertEqual(links[0].canonical_url, "https://example.com/a")
            self.assertEqual(len(links[0].aliases), 1)
            self.assertIn("utm_source=two", links[0].aliases[0])


class LinkReportTests(unittest.TestCase):
    def test_report_keeps_unavailable_and_needs_review_explicit(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            store = LinkStore(root / "links", chunks_dir=root / "chunks")
            fetcher = FakeFetcher(
                {
                    "https://example.com/a": fetched_result(),
                    "https://example.com/b": FetchResult(
                        status_code=404,
                        html="",
                        text="",
                        retrieval_date="2026-12-05T10:00:00+00:00",
                        final_url=None,
                        error="HTTP 404",
                    ),
                }
            )
            records = snapshot_links(
                [
                    index_link("link-001", "https://example.com/a"),
                    index_link("link-002", "https://example.com/b"),
                    index_link(
                        "link-003",
                        "https://youtu.be/abc",
                        status="skipped",
                        skip_reason="youtube",
                    ),
                ],
                store,
                fetcher,
            )

            report = build_link_report(records, store.load_sections())

            self.assertEqual(report.total_links, 3)
            self.assertEqual(report.unavailable_link_ids, ("link-002", "link-003"))
            self.assertEqual(
                report.needs_review_section_ids,
                ("link-001#s01", "link-001#s02"),
            )
            self.assertEqual(report.covered_section_ids, ())


if __name__ == "__main__":
    unittest.main()
