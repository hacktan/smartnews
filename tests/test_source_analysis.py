"""Independence, framing and archive provenance checks for the local edition."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DB_PATH", str(ROOT / "data/edition/smartnews-20261229-r5.duckdb"))

from api.db import query
from api.models import ClaimReview
from api.routers.articles import get_article
from api.routers.claims import list_coverage
from api.routers.stories import get_compiled_story
from pipeline.source_analysis import credit, inspect_pairs, report_row, shared_text, validate_firsthand, wire_candidates, wording


class ProvenanceRules(unittest.TestCase):
    def test_wire_aliases_require_byline_evidence(self):
        self.assertEqual(credit("Reporter, Associated Press"), "Associated Press")
        self.assertEqual(credit("Australian Associated Press"), "Australian Associated Press")
        self.assertEqual(credit("Guardian staff and agencies"), "Unnamed agencies")
        self.assertEqual(credit("Agence France-Presse in Kathmandu"), "Agence France-Presse")
        for value in ("Apple", "Statement", "Raphael", "Staff and contributors", None):
            self.assertIsNone(credit(value))

    def test_a_topic_or_a_byline_alone_cannot_connect_reports(self):
        title = "Housing committee calls emergency meeting in London"
        sources = {"a": ("A", title, "https://a.org"), "b": ("B", title, "https://b.org")}
        meta = {k: {"agency": "Associated Press"} for k in sources}
        self.assertTrue(wire_candidates(sources, meta))
        meta["b"]["agency"] = "Reuters"
        self.assertFalse(wire_candidates(sources, meta))
        for row in meta.values():
            row["agency"] = "Unnamed agencies"
        self.assertFalse(wire_candidates(sources, meta))
        for row in meta.values():
            row["agency"] = "Associated Press"
        sources["b"] = ("B", "Another meeting next week", "https://b.org")
        self.assertFalse(wire_candidates(sources, meta))

    def test_overlap_is_a_signal_only_for_distinct_publishers_and_long_passages(self):
        body = " ".join(f"token{x}" for x in range(150))
        self.assertTrue(shared_text(body, body.upper() + " extra words"))
        self.assertFalse(shared_text("Short lead", "Short lead"))
        self.assertFalse(shared_text("word " * 120, "word " * 120))
        reports = [dict(name="A", agency=None, url="https://a.org/1"),
                   dict(name="B", agency=None, url="https://b.org/2")]
        material = {r["url"]: body for r in reports}
        self.assertEqual(len(inspect_pairs(reports, material)), 1)
        reports[1]["name"] = "A"
        self.assertEqual(inspect_pairs(reports, material), [])

    def test_note_titles_never_become_publisher_language(self):
        source = ("A", "A stunning editorial headline", "https://a.org/article")
        meta = {"body": "An archived report.", "agency": None}
        result = report_row(source, {}, meta, is_note=True)
        self.assertEqual((result["headline"], result["cues"]), ("", []))
        with self.assertRaises(ValueError):
            report_row(source, dict(phrase="fake", note="Example"), meta)
        with self.assertRaises(ValueError):
            report_row(source, dict(phrase="stunning", note="Example", credit="absent"), meta)

    def test_independence_requires_distinct_checked_accounts(self):
        a = dict(agency=None, role="Firsthand reporting", attribution="Our reporter attended the meeting")
        b = dict(agency=None, role="Firsthand reporting", attribution="We recorded the proceedings")
        validate_firsthand([a, b], [])
        for pair in ([a], [a, a], [a, dict(b, attribution=None)], [a, dict(b, agency="Associated Press")]):
            with self.assertRaises(ValueError):
                validate_firsthand(pair, [])
        with self.assertRaises(ValueError):
            validate_firsthand([a, b], ["Extensive overlap"])

    def test_non_matches_and_qualified_language(self):
        self.assertEqual(wording("Event planned in May 2026"), [])
        self.assertEqual(wording("The claimants reviewed their statements"), [])
        self.assertIn({"word": "could", "label": "Uncertainty"}, wording("Change could affect data"))
        self.assertEqual(wording("What happened?")[0]["label"], "Question")


class MacEdition(unittest.TestCase):
    def test_catalogue_counts_each_review_once(self):
        pages = list_coverage()
        self.assertEqual(len(set(p.page_id for p in pages)), 32)
        self.assertEqual(Counter(p.analysis.status for p in pages),
                         dict(single=15, shared=9, mixed=2, limited=1, unclear=3, relayed=1, wire=1))
        for p in pages:
            self.assertTrue(p.analysis.question.endswith("?") and p.analysis.alternative)
            for report in p.analysis.reports:
                self.assertIn(report.phrase, report.headline)
                self.assertTrue(report.url.startswith("https://"))

    def test_every_article_and_story_uses_the_right_scope(self):
        rows = query("SELECT * FROM reader_claim_reviews")
        self.assertEqual(len(rows), 1073)
        reviewed = Counter()
        for row in rows:
            panel = ClaimReview.model_validate_json(row["payload"])
            a = panel.analysis
            self.assertIsNotNone(a)
            if a.reviewed_on:
                reviewed[row["page_type"]] += 1
            else:
                self.assertFalse(a.framing or a.question or a.alternative)
            if panel.source_story_ids:
                self.assertIn(a.story_id, panel.source_story_ids)
            self.assertEqual(a.publisher_count, len({r.name for r in a.reports}))
            self.assertTrue(all(c.origin_note for c in panel.claims if c.coverage == "agreement"))
            for r in a.reports:
                self.assertTrue(all(cue.word in r.headline for cue in r.cues))
        self.assertEqual(reviewed, dict(story=23, article=49))

    def test_duplicated_feed_links_inherit_one_analysis(self):
        story = get_compiled_story("6ab8b0b75dfde8ea59def923c15a6104")
        a = story.claim_review.analysis
        self.assertEqual((a.feed_count, a.publisher_count, len(a.reports)), (2, 1, 1))
        for entry in json.loads(story.entry_ids):
            self.assertEqual(get_article(entry).claim_review.analysis, a)

    def test_agency_credit_and_fact_check_are_independent(self):
        guardian = get_article("e4d4dc46cb8253e96f7ae6c9d94802d4")
        npr = get_article("d34880372549ee5f26949a36ce7ba41e")
        self.assertEqual(guardian.claim_review.analysis, npr.claim_review.analysis)
        panel = npr.claim_review
        self.assertIsNone(panel.reviewed_on)
        self.assertEqual(panel.analysis.status, "wire")
        self.assertEqual({r.agency for r in panel.analysis.reports}, {"Associated Press"})
        self.assertTrue(all(c.assessment == "not_checked" for c in panel.claims))

    def test_agreement_does_not_create_independent_sources(self):
        story = get_compiled_story("569f1b849ec55df364e45a62d8c88c30")
        panel = story.claim_review
        self.assertEqual(panel.claims[0].coverage, "agreement")
        self.assertEqual(panel.claims[0].assessment, "unverified")
        self.assertEqual(panel.analysis.status, "relayed")
        self.assertIn("Times", panel.claims[0].origin_note)
        self.assertTrue(any(r.attribution for r in panel.analysis.reports))

    def test_company_claim_and_independent_check_are_scoped(self):
        key = "claude-desktop-test-20261229"
        panel = get_compiled_story(key).claim_review
        self.assertEqual(panel, get_article(key).claim_review)
        self.assertEqual(panel.analysis.status, "mixed")
        self.assertTrue(all(r.supplied_headline for r in panel.analysis.reports))
        self.assertIn("Anthropic", panel.claims[0].origin_note)
        self.assertIsNone(panel.claims[2].origin_note)


if __name__ == "__main__":
    unittest.main()
