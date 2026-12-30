"""Regression checks for the December restoration. Run with the API virtualenv."""
from copy import deepcopy
from importlib import import_module
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))
os.environ.setdefault("DB_PATH", str(ROOT / "data/edition/smartnews-20261229-r5.duckdb"))

from api import db
from api.db import query
from api.routers.home import _fetch_home_data
from build_edition import build, paragraph_text, validate
from publication import average, hype_change, link_key, publisher_name, score
from api.routers.categories import get_categories, get_category_feed, _slug_to_label
from api.routers.insights import get_blind_spots
from api.routers.narratives import list_narratives, get_narrative
from api.routers.sources import get_source_leaderboard
from api.routers.stories import get_compiled_story, list_compiled_stories


class DecemberEdition(unittest.TestCase):
    def test_reviewed_categories_across_all_readers(self):
        edition = json.loads((ROOT / "editions/2026-12-29.json").read_text())
        reviewed = {eid: name for name, ids in edition["article_category_review"].items() for eid in ids}
        self.assertEqual(len(reviewed), 681)
        cards = {r["entry_id"]: r["category"] for r in query("SELECT entry_id, category FROM serve.article_cards")}
        self.assertTrue(all(cards[eid] == label for eid, label in reviewed.items()))
        for table in ("category_feeds", "article_detail", "entity_index", "story_sources"):
            self.assertFalse(query(f"""
                SELECT 1 FROM serve.article_cards a JOIN serve.{table} t USING (entry_id)
                WHERE t.category IS DISTINCT FROM a.category LIMIT 1
            """))
        self.assertFalse(query("""
            SELECT link FROM serve.article_cards GROUP BY link HAVING count(DISTINCT category) > 1
        """))
        self.assertFalse(query("""
            SELECT 1 FROM serve.story_clusters c JOIN (
                SELECT cluster_id, round(avg(importance_score), 3) expected
                FROM serve.article_cards GROUP BY cluster_id
            ) a USING (cluster_id) WHERE c.avg_importance IS DISTINCT FROM a.expected
        """))

    def test_digest_leads_and_source_notes(self):
        home = _fetch_home_data()
        self.assertEqual(len(home.top_stories), 3)
        self.assertTrue(all(a.is_digest for a in home.top_stories))
        refs = query("SELECT unnest(entry_ids::varchar[]) AS id FROM reader_digests")
        self.assertEqual(len(refs), 6)
        self.assertFalse({a.entry_id for a in home.latest_briefs} & {r["id"] for r in refs})
        self.assertEqual(_slug_to_label("business-startups"), "Business & Markets")
        self.assertEqual(_slug_to_label("general-tech"), "General News")

    def test_category_pagination(self):
        cats = get_categories().categories
        self.assertEqual(len({c.slug for c in cats}), 13)
        seen = set()
        for cat in cats:
            self.assertEqual(_slug_to_label(cat.slug), cat.label)
            page = get_category_feed(cat.slug, 1, "importance")
            entries = []
            for n in range(1, 1 + (cat.article_count + page.page_size - 1) // page.page_size):
                result = get_category_feed(cat.slug, n, "importance")
                self.assertEqual(result.total, cat.article_count)
                entries.extend(item.entry_id for item in result.items if item.category == cat.label)
            self.assertEqual(len(set(entries)), cat.article_count)
            self.assertFalse(seen.intersection(entries))
            seen.update(entries)
        self.assertEqual(len(seen), 1050)
        self.assertIsNone(_slug_to_label("unknown-label"))

    def test_resolved_references(self):
        rows = query("""
            WITH refs AS (
                SELECT unnest(coalesce(m.entry_ids, c.entry_ids)::varchar[]) AS entry_id
                FROM serve.compiled_stories c LEFT JOIN gold.story_matches m USING (story_id)
            )
            SELECT count(*) AS refs, count(link) AS resolved FROM refs
            LEFT JOIN serve.story_sources USING (entry_id)
        """)
        self.assertEqual(rows, [{"refs": 49, "resolved": 49}])

    def test_distinct_publishers(self):
        stories = list_compiled_stories(limit=50).items
        self.assertEqual(len(stories), 23)
        counts, links = [], []
        for story in stories:
            detail = get_compiled_story(story.story_id)
            articles = detail.source_articles
            publishers = {a.source_name for a in articles}
            self.assertEqual(set(json.loads(story.sources_used)), publishers)
            self.assertEqual(len(publishers), detail.source_count)
            self.assertEqual(story.source_count, detail.source_count)
            self.assertTrue(all(a.link.startswith("https://") for a in articles))
            links.extend(a.link for a in articles)
            self.assertEqual(len(articles), len({a.link for a in articles}))
            counts.append(len(publishers))
            if len(publishers) == 1:
                self.assertEqual(json.loads(detail.consensus_points), [])
                self.assertEqual(json.loads(detail.divergence_points), [])
            for claim in json.loads(detail.key_claims):
                self.assertTrue(set(claim["confirmed_by"]) <= publishers)
                self.assertEqual(len(set(claim["confirmed_by"])), len(claim["confirmed_by"]))
        self.assertEqual((len(links), counts.count(1), sum(c > 1 for c in counts)), (41, 7, 16))

    def test_reviewed_evidence(self):
        story_id = "9a260e06b2e0dbbea9df05138760786c"
        item = get_compiled_story(story_id)
        self.assertEqual(item.category, "Policy & Politics")
        self.assertEqual([a.entry_id for a in item.source_articles], ["c6eb4e8950aaa8a58a73b27024def58e"])
        claims = query("SELECT entry_ids FROM serve.story_claims WHERE story_id = ?", (story_id,))
        self.assertEqual(len(claims), 5)
        self.assertTrue(all(c["entry_ids"] == item.entry_ids for c in claims))
        bbc = get_compiled_story("b039b5aadbf67da095512edcc39165f2")
        self.assertEqual(bbc.category, "Science & Research")
        self.assertNotIn("both BBC", bbc.compiled_body)

    def test_missing_and_genuine_scores(self):
        for table in ("article_cards", "article_detail", "category_feeds"):
            row = query(f"""
                SELECT count(*) FILTER (WHERE hype_score IS NULL AND credibility_score IS NULL
                                               AND importance_score IS NULL) AS missing,
                       count(*) FILTER (WHERE hype_score = .5 AND credibility_score = .5
                                               AND importance_score = .5) AS midpoint,
                       count(*) FILTER (WHERE hype_score = 0) AS zero_hype,
                       count(credibility_score) AS scored
                FROM serve.{table}
            """)[0]
            self.assertEqual(row, dict(missing=854, midpoint=2, zero_hype=3, scored=196))

    def test_publisher_statistics(self):
        rows = get_source_leaderboard().sources
        names = {row.source_name for row in rows}
        self.assertIn("BBC", names)
        self.assertFalse(any(n.startswith(("SmartNews", "BBC ")) for n in names))
        self.assertTrue(all(row.article_count > 1 and 0 <= row.avg_credibility <= 1 for row in rows))

    def test_topic_clusters_are_not_measured_trends(self):
        items = list_narratives(limit=20).items
        groups = [a for a in items if a.arc_id.startswith("cluster-")]
        self.assertTrue(groups)
        for group in groups:
            self.assertIsNone(group.hype_trend)
            self.assertIn(group.category, group.subtopic)
            detail = get_narrative(group.arc_id)
            self.assertIsNone(detail.hype_trend)
            self.assertEqual(detail.subtopic, group.subtopic)

    def test_blind_spots(self):
        items = get_blind_spots(12).items
        self.assertFalse(any(a.source_name.startswith("SmartNews") for a in items))
        self.assertEqual(len(items), len({a.entry_id for a in items}))
        self.assertLessEqual(len(get_blind_spots(1).items), 1)


class ProjectionRules(unittest.TestCase):
    def setUp(self):
        self.edition = json.loads((ROOT / "editions/2026-12-29.json").read_text())

    def test_source_domain_aliases(self):
        story = self.edition["stories"][0]
        for urls in (("https://www.example.org/x", "https://example.org/y"),
                     ("https://www.bbc.com/x", "https://bbc.co.uk/y")):
            for src, url in zip(story["sources"], urls):
                src["url"] = url
            with self.assertRaises(ValueError):
                validate(story)
        self.assertEqual(publisher_name("https://www.bbc.com/x", "BBC World"), "BBC")
        self.assertEqual(link_key("https://www.example.org/x?utm_source=feed&id=1#title"),
                         link_key("https://example.org/x?id=1"))
        self.assertNotEqual(link_key("https://example.org/x?id=1"), link_key("https://example.org/x?id=2"))
        self.assertFalse(link_key("javascript:void(0)"))

    def test_absence_is_not_a_score(self):
        for value in (None, float("nan"), -1, 1.5, True, "unknown"):
            self.assertIsNone(score(value))
        self.assertEqual([score(0), score("0.5"), score(1)], [0, .5, 1])
        self.assertIsNone(average([None, None]))
        self.assertEqual(average([0, None, .5]), .25)
        self.assertEqual(hype_change(0, None), (0, None, None))
        self.assertEqual(hype_change(.5, 0), (.5, 0, -.5))

    def test_restore_only_verified_feed_boundaries(self):
        raw = "<p>First &amp; second</p><p><a href='/'>Detail</a>.</p>"
        self.assertEqual(paragraph_text(raw, "First & secondDetail."), "First & second\n\nDetail.")
        self.assertEqual(paragraph_text(raw, "Edited text"), "Edited text")
        self.assertEqual(paragraph_text("<strong>One</strong> line", "One line"), "One line")

    def test_category_terms_respect_word_boundaries(self):
        categorize = import_module("02_silver_transformation").categorize
        self.assertEqual(categorize("Funding boosts startups", ""), "Technology Business")
        self.assertEqual(categorize("Rain delays opening", ""), "General News")
        self.assertEqual(categorize("What happens next?", ""), "General News")
        self.assertEqual(categorize("New AI model", ""), "AI & Machine Learning")
        self.assertEqual(categorize("UN summit", ""), "World & Geopolitics")

    def test_five_story_edition(self):
        # Exercise the actual builder, without publishing synthetic data.
        for n in (4, 5):
            item = deepcopy(self.edition["stories"][0])
            item["id"] = f"fixture-{n}"
            for i, source in enumerate(item["sources"]):
                source["url"] = f"https://publisher-{i}.example/{n}"
            self.edition["stories"].append(item)
        with TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "five.duckdb"
            build(ROOT / "smartnews.duckdb", self.edition, candidate, "http://127.0.0.1:3000")
            db.close_connection()
            with patch.object(db, "DB_PATH", str(candidate)):
                try:
                    home = _fetch_home_data()
                    self.assertEqual(len(home.top_stories), 5)
                    self.assertEqual({a.entry_id for a in home.top_stories},
                                     {s["id"] for s in self.edition["stories"]})
                    self.assertTrue(all(a.is_digest for a in home.top_stories))
                finally:
                    db.close_connection()


if __name__ == "__main__":
    unittest.main()
