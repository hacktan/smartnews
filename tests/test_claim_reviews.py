"""Exercise the offline assessment rules and every page in the reviewed Mac edition."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import unittest
from tempfile import TemporaryDirectory

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DB_PATH", str(ROOT / "data/edition/smartnews-20261229-r5.duckdb"))

from api.db import _prepare_views, query
from api.models import ClaimReview
from api.routers.articles import get_article
from api.routers.claims import get_story_claims, list_reviews
from api.routers.stories import get_compiled_story
from pipeline.build_edition import build
from pipeline.claim_reviews import candidates, check_excerpts, coverage, draft, evaluate, review
from pipeline.publication import link_key

BURKINA = "fe6f61c3f1fb0e9f5274499ea5b2305c"
FLY = "3bc28cb2116e9a29dd2bd8f00e105ca6"
ARTEMIS = "b039b5aadbf67da095512edcc39165f2"
HOUSE = "house-ai-hearing-20261229"


class ReviewRules(unittest.TestCase):
    def setUp(self):
        self.claim = dict(text="The council set a date.", assessment="supported",
                          origin="report", reason="The published agenda gives a date.",
                          reports={"A": dict(stance="supports", note="")}, checks={"ref": "supports"})
        self.ref = dict(kind="official_record", url="https://council.example/item", title="Agenda")
        self.sources = {"A": {"key": "https://a.example/item"}}

    def test_primary_evidence_required_in_same_direction(self):
        for kind in ("reporting", "company_statement"):
            with self.assertRaises(ValueError):
                evaluate(self.claim, self.sources, {"ref": dict(self.ref, kind=kind)})
        for checks in ({}, {"ref": "context"}, {"ref": "disputes"}, {"unknown": "supports"}):
            with self.assertRaises(ValueError):
                evaluate(dict(self.claim, checks=checks), self.sources, {"ref": self.ref})
        with self.assertRaises(ValueError):
            evaluate(dict(self.claim, checks={"ref": "supports", "other": "disputes"}),
                     self.sources, {"ref": self.ref, "other": self.ref})

    def test_disagreement_and_noncoverage_are_distinct(self):
        one = dict(name="A", url="https://a.example/a", stance="supports")
        other = dict(name="B", url="https://b.example/b", stance="context")
        self.assertEqual(coverage([one, other]), "single")
        self.assertEqual(coverage([one, dict(other, stance="supports")]), "agreement")
        self.assertEqual(coverage([one, dict(other, stance="disputes")]), "conflict")
        for duplicate in (dict(other, name="a"), dict(other, url="https://www.a.example/b")):
            with self.assertRaises(ValueError):
                coverage([one, duplicate])

    def test_reject_unsafe_links_unmatched_labels_and_stale_reviews(self):
        for url in ("javascript:void(0)", "http://example.org", "https://user@example.org", "https://"):
            with self.assertRaises(ValueError):
                evaluate(self.claim, self.sources, {"ref": dict(self.ref, url=url)})
        with self.assertRaises(ValueError):
            evaluate(self.claim, {}, {"ref": self.ref})
        with self.assertRaises(ValueError):
            evaluate(dict(self.claim, origin="previous_summary"), self.sources, {"ref": self.ref})
        with self.assertRaises(ValueError):
            review({"title": "Original", "claims": [self.claim]}, "Updated", self.sources, {})

    def test_archive_fragment_must_match_source_verbatim(self):
        with duckdb.connect() as con:
            con.execute("ATTACH ':memory:' AS archive")
            con.execute("CREATE SCHEMA archive.gold")
            con.execute("""CREATE TABLE archive.gold.news_articles AS
                SELECT 'a' entry_id, 'https://a.example/b' link, 'The year was 2022.' clean_summary,
                       DATE '2022-10-01' published_at""")
            report = dict(name="A", url="https://a.example/b", excerpt="The year was 2023.")
            with self.assertRaises(ValueError):
                check_excerpts(con, [{"reports": [report]}], {"a": "A"})
            report["excerpt"] = "year was 2022"
            check_excerpts(con, [{"reports": [report]}], {"a": "A"})
            self.assertEqual(report["published_on"], "2022-10-01")

    def test_unchecked_text_and_model_certainty_cannot_get_verdicts(self):
        self.assertFalse(candidates("What comes next?", "")["claims"])
        item = draft("Title", "", [dict(claim="Unverified assertion", confidence=1.0,
                                        confirmed_by=["A", "B"])])["claims"][0]
        self.assertEqual((item["assessment"], item["coverage"]), ("not_checked", "unassessed"))
        self.assertFalse(item["evidence"])

    def test_legacy_snapshot_without_review_table_still_opens(self):
        with duckdb.connect(str(ROOT / "smartnews.duckdb"), read_only=True) as db:
            _prepare_views(db)
            self.assertFalse(db.execute("SELECT * FROM reader_claim_reviews").fetchall())


class ReviewEdition(unittest.TestCase):
    def test_panel_for_every_page_and_no_unchecked_verdict(self):
        panels = query("SELECT * FROM reader_claim_reviews")
        pages = query("""SELECT 'article' kind, entry_id id FROM serve.article_detail UNION ALL
                         SELECT 'story', story_id FROM serve.compiled_stories""")
        self.assertEqual(len(panels), 1073)
        self.assertEqual({(p["page_type"], p["page_id"]) for p in panels},
                         {(p["kind"], p["id"]) for p in pages})
        for row in panels:
            panel = ClaimReview.model_validate_json(row["payload"])
            if row["page_type"] == "story":
                self.assertTrue(panel.reviewed_on and panel.claims)
            for claim in panel.claims:
                self.assertEqual(claim.assessment == "not_checked", panel.reviewed_on is None)
                if claim.assessment in ("supported", "contradicted"):
                    expected = "supports" if claim.assessment == "supported" else "disputes"
                    self.assertTrue(any(e.stance == expected and e.kind in ("official_record", "study", "survey")
                                        for e in claim.evidence))
                if claim.origin == "previous_summary":
                    self.assertEqual(claim.reports, [])

    def test_index_counts_canonical_pages_only(self):
        pages = list_reviews()
        self.assertEqual(Counter(p.page_type for p in pages), {"story": 23, "article": 8})
        self.assertEqual(len({p.page_id for p in pages}), len(pages))
        self.assertEqual(Counter(c.assessment for p in pages for c in p.review.claims),
                         dict(supported=22, contradicted=5, needs_context=9, unverified=16))
        self.assertEqual(sum(c.coverage == "conflict" for p in pages for c in p.review.claims), 1)
        for page in pages:
            if page.page_type == "story":
                article = get_compiled_story(page.page_id)
                self.assertEqual(page.review, article.claim_review)
                self.assertEqual(page.review, get_story_claims(page.page_id).claim_review)
                self.assertEqual(page.title, article.compiled_title)
            else:
                self.assertEqual(page.review, get_article(page.page_id).claim_review)

    def test_publisher_conflict_legacy_groups_and_correction(self):
        story = get_compiled_story(BURKINA)
        first, second = story.claim_review.claims
        self.assertEqual((first.coverage, first.assessment), ("conflict", "contradicted"))
        self.assertEqual((second.coverage, second.assessment), ("agreement", "unverified"))
        self.assertIn("September 30, 2022", story.compiled_body)
        self.assertNotIn("September 18", story.compiled_body)
        self.assertIn("September 18", story.claim_review.revision.note)
        self.assertTrue(all(r.excerpt and r.published_on for r in first.reports))
        group = get_story_claims(BURKINA).items[0]
        self.assertEqual(group.verdict, "DISPUTED")
        self.assertEqual(json.loads(group.sources_confirming), ["BBC"])
        self.assertEqual(json.loads(group.sources_disputing), ["The Guardian"])

    def test_science_and_previous_summary_have_distinct_origins(self):
        headline, experiment = get_article(FLY).claim_review.claims
        self.assertEqual(headline.assessment, "needs_context")
        self.assertEqual(experiment.assessment, "supported")
        self.assertEqual(experiment.evidence[0].kind, "study")
        story = get_compiled_story(ARTEMIS)
        self.assertEqual(story.source_count, 1)
        self.assertNotIn("2024", story.compiled_body)
        self.assertEqual(story.claim_review.claims[0].origin, "previous_summary")
        self.assertNotIn("2024", story.key_claims)

    def test_later_snapshot_preserves_conflicts_and_unreviewed_draft(self):
        edition = json.loads((ROOT / "editions/2026-12-29.json").read_text())
        extra = edition["stories"][0]
        extra["id"] = "mock-article"
        for i, source in enumerate(extra["sources"]):
            source["url"] = f"https://fixture-{i}.example/original"
            source["published"] = "2026-12-27"
        # Use a free fixture day so this test never has to publish a future date.
        fixture = {"stories": [extra], "date": "2026-12-27", "published_at": "2026-12-27T18:00:00Z"}
        with TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "combined.duckdb"
            build(Path(os.environ["DB_PATH"]), fixture, candidate, "http://127.0.0.1:3000")
            with duckdb.connect(str(candidate), read_only=True) as db:
                row = db.execute("""SELECT sources_confirming, sources_disputing FROM serve.story_claims
                                 WHERE story_id = ? AND verdict='DISPUTED'""", [BURKINA]).fetchone()
                self.assertEqual(list(map(json.loads, row)), [["BBC"], ["The Guardian"]])
                for sid, checked in ((BURKINA, True), (extra["id"], False)):
                    raw = db.execute("""SELECT payload FROM serve.claim_reviews
                                      WHERE page_type='story' AND page_id=?""", [sid]).fetchone()[0]
                    panel = ClaimReview.model_validate_json(raw)
                    self.assertEqual(bool(panel.reviewed_on), checked)
                    if not checked:
                        self.assertEqual([c.text for c in panel.claims], [c["text"] for c in extra["claims"]])

    def test_digest_mirror_and_proper_source_subsets(self):
        digest = get_article(HOUSE)
        self.assertEqual(digest.claim_review, get_compiled_story(HOUSE).claim_review)
        for source in digest.related_articles:
            note = get_article(source.entry_id)
            claims = note.claim_review.claims
            self.assertEqual(len(claims), 3 if source.source_name == "The Guardian" else 2)
            for c in claims:
                self.assertIn(link_key(note.link), {link_key(r.url) for r in c.reports})
        for row in query("""SELECT page_id, payload, link FROM reader_claim_reviews
                   JOIN serve.article_detail ON entry_id=page_id
                   WHERE page_type='article' AND json_extract(payload,'$.source_story_ids') IS NOT NULL"""):
            for c in ClaimReview.model_validate_json(row["payload"]).claims:
                self.assertIn(link_key(row["link"]), {link_key(r.url) for r in c.reports if r.stance != "context"})


if __name__ == "__main__":
    unittest.main()
