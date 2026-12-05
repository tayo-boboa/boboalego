from __future__ import annotations

import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.links import (  # noqa: E402
    FetchResult,
    IndexLink,
    LinkStore,
    release_link_suggestions,
    set_link_approval,
    set_section_approval,
    snapshot_links,
)


class FakeFetcher:
    def __init__(self, results: dict[str, FetchResult]) -> None:
        self.results = results

    def fetch(self, url: str) -> FetchResult:
        return self.results[url]


def fetched() -> FetchResult:
    return FetchResult(
        status_code=200,
        html="<html><body><h1>Facts</h1><p>Rainforest facts</p></body></html>",
        text="Facts Rainforest facts",
        retrieval_date="2026-12-05T10:00:00+00:00",
        final_url=None,
        sections=(("Facts", "Rainforest facts"), ("Actions", "Plant trees")),
    )


def link(link_id: str = "link-001") -> IndexLink:
    return IndexLink(
        link_id=link_id,
        source_url="https://example.com/a",
        canonical_url="https://example.com/a",
        domain_class="other",
        page=2,
        bbox=(10.0, 10.0, 50.0, 30.0),
        section="Session 1",
        status="pending",
        skip_reason=None,
    )


def approved_sections(store: LinkStore, audience: str = "unknown"):
    set_section_approval(
        store,
        "link-001#s01",
        approved=True,
        reviewer="coach",
        date="2026-12-05T10:05:00+00:00",
    )
    return [
        replace(section, audience=audience)
        if section.section_id == "link-001#s01"
        else section
        for section in store.load_sections()
    ]


class LinkSuggestionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = LinkStore(self.root / "links", chunks_dir=self.root / "chunks")
        self.records = snapshot_links(
            [link()],
            self.store,
            FakeFetcher({"https://example.com/a": fetched()}),
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_course_gets_only_approved_sections_as_supplemental(self) -> None:
        sections = approved_sections(self.store)

        batch = release_link_suggestions(
            self.records, sections, consumer="course_authoring"
        )

        self.assertEqual(len(batch.eligible), 1)
        suggestion = batch.eligible[0]
        self.assertEqual(suggestion.section_id, "link-001#s01")
        self.assertEqual(suggestion.canonical_url, "https://example.com/a")
        self.assertEqual(suggestion.source_hash, self.records[0].source_hash)
        self.assertEqual(suggestion.locator["page"], 2)
        self.assertEqual(suggestion.approval_state, "approved")
        self.assertTrue(suggestion.supplemental)
        self.assertFalse(suggestion.curriculum_aligned)

        excluded = {item.section_id: item for item in batch.excluded}
        self.assertEqual(
            excluded["link-001#s02"].reason_code, "section_not_approved"
        )

    def test_unapproved_candidate_stays_suppressed(self) -> None:
        batch = release_link_suggestions(
            self.records,
            self.store.load_sections(),
            consumer="child_game_suggestion",
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(
            {item.reason_code for item in batch.excluded},
            {"section_not_approved"},
        )

    def test_child_rejects_unknown_audience_but_accepts_learner(self) -> None:
        unknown = approved_sections(self.store, audience="unknown")
        unknown_batch = release_link_suggestions(
            self.records, unknown, consumer="child_game_suggestion"
        )
        self.assertEqual(unknown_batch.eligible, ())
        self.assertIn(
            "audience_unknown",
            {item.reason_code for item in unknown_batch.excluded},
        )

        learner = approved_sections(self.store, audience="learner")
        learner_batch = release_link_suggestions(
            self.records, learner, consumer="child_game_suggestion"
        )
        self.assertEqual(len(learner_batch.eligible), 1)
        self.assertEqual(learner_batch.eligible[0].audience, "learner")

    def test_changed_snapshot_does_not_inherit_approval(self) -> None:
        sections = approved_sections(self.store)
        changed = [replace(section, source_hash="different") for section in sections]

        batch = release_link_suggestions(
            self.records, changed, consumer="course_authoring"
        )

        self.assertIn(
            "snapshot_changed",
            {item.reason_code for item in batch.excluded},
        )

    def test_unavailable_and_disallowed_rights_are_excluded(self) -> None:
        failed = [
            replace(
                self.records[0],
                status="failed",
                error="HTTP 404",
                source_hash=None,
            )
        ]
        sections = approved_sections(self.store)
        unavailable = release_link_suggestions(
            failed, sections, consumer="course_authoring"
        )
        self.assertIn(
            "source_unavailable",
            {item.reason_code for item in unavailable.excluded},
        )

        disallowed = release_link_suggestions(
            self.records,
            [replace(section, rights_status="unknown") for section in sections],
            consumer="course_authoring",
        )
        self.assertIn(
            "rights_not_permitted",
            {item.reason_code for item in disallowed.excluded},
        )

    def test_link_level_approval_also_releases_sections(self) -> None:
        set_link_approval(
            self.store,
            "link-001",
            approved=True,
            reviewer="coach",
            date="2026-12-05T10:05:00+00:00",
        )
        batch = release_link_suggestions(
            self.store.load(),
            self.store.load_sections(),
            consumer="course_authoring",
        )
        self.assertEqual(
            [item.section_id for item in batch.eligible],
            ["link-001#s01", "link-001#s02"],
        )


if __name__ == "__main__":
    unittest.main()
