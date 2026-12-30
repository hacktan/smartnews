"""Offline checks for edition intake, including RSS extensions and Atom content."""
from datetime import datetime, timezone
from importlib import import_module
import json
from pathlib import Path
import sys
import tempfile
import unittest

import duckdb
import feedparser

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.editorial_feeds import Feed, extract, prepare, stage, verify

create_raw_table = import_module("pipeline.01_bronze_ingestion").create_raw_table
BODY = "A research team published its data for open review. " * 9
FEED = Feed("Example News", "https://example.org/feed", True)
ITEM = dict(title="An experiment", link="https://example.org/news?a=1&utm_source=test#story",
            content=[dict(value=BODY)], summary="A short overview.")


class FeedTests(unittest.TestCase):
    def test_content_encoded_caption_and_tracking(self):
        entry = feedparser.parse(f"""<rss xmlns:content="http://purl.org/rss/1.0/modules/content/">
          <channel><item><title>A report</title><link>https://example.org/story/</link>
          <description>Overview</description>
          <content:encoded><![CDATA[<img width="1" height="1" src="/pixel.gif">
          <figure><img src="/photo?id=5"><figcaption>Field work</figcaption></figure>
          <p>{BODY}</p><p>Second paragraph.</p><script>hidden</script>]]></content:encoded>
          </item></channel></rss>""".encode()).entries[0]
        row = extract(FEED, entry)
        self.assertEqual(row["full_text"], BODY.strip() + "\n\nSecond paragraph.")
        self.assertEqual(row["rss_image_url"], "https://example.org/photo?id=5")
        self.assertEqual(row["caption"], "Field work")
        self.assertIsNone(row["published_at"])

    def test_multiple_content_parts_and_media_credit(self):
        entry = dict(ITEM, content=[dict(type="text/plain", value="News"),
                                    dict(type="text/html", value=f"<p>{BODY}</p>")],
                     media_content=[dict(type="video/mp4", url="https://cdn.org/video"),
                                    dict(url="/small.jpg", width="96"),
                                    dict(url="/large.jpeg?width=900", width="900")],
                     media_credit=[dict(content="A. Photographer")])
        row = extract(FEED, entry)
        self.assertEqual(row["kind"], "feed_body")
        self.assertEqual(row["link"], "https://example.org/news?a=1")
        self.assertEqual(row["credit"], "A. Photographer")
        self.assertTrue(row["rss_image_url"].endswith("/large.jpeg?width=900"))
        self.assertEqual(row["full_text"], BODY.strip())

    def test_preview_and_summary_never_pass_as_body(self):
        self.assertIsNone(extract(Feed("Excerpt", FEED.url), ITEM)["full_text"])
        for entry in [dict(ITEM, content=[], summary=BODY), dict(ITEM, summary=BODY)]:
            self.assertIsNone(extract(FEED, entry)["full_text"])
        for suffix in ["…", "<a>Continue reading</a>", "Read the full article", "[…]"]:
            entry = dict(ITEM, content=[dict(value=BODY + suffix)])
            self.assertIsNone(extract(FEED, entry)["full_text"])

    def test_atom_enclosure_and_invalid_protocol(self):
        self.assertIsNone(extract(FEED, dict(ITEM, link="javascript:void(0)")))
        xml = f"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
          <title>New paper</title><updated>2026-12-29T04:30:00+02:00</updated>
          <link href="https://news.un.org/feed/view/en/story/2026/12/123"/>
          <link rel="enclosure" type="image/jpeg" href="https://cdn.org/image?id=4"/>
          <content type="html">&lt;p&gt;{BODY}&lt;/p&gt;</content></entry></feed>"""
        row = extract(FEED, feedparser.parse(xml.encode()).entries[0])
        self.assertEqual(row["link"], "https://news.un.org/en/story/2026/12/123")
        self.assertEqual(row["published_at"].hour, 2)
        self.assertEqual(row["rss_image_url"], "https://cdn.org/image?id=4")

    def test_refresh_deduplication_review_and_atomicity(self):
        with tempfile.TemporaryDirectory() as path:
            inbox = Path(path)
            row = extract(FEED, ITEM)
            key = row["entry_id"]
            now = datetime.now(timezone.utc)
            with duckdb.connect(str(inbox / "editorial.duckdb")) as db:
                create_raw_table(db)
                prepare(db)
                stage(db, [row], now)
                updated = extract(FEED, dict(ITEM, title="Updated", link=row["link"]))
                stage(db, [updated], now)
                self.assertEqual(db.sql("SELECT title FROM bronze.rss_raw").fetchall(), [("Updated",)])
                self.assertEqual(db.sql("SELECT count(*) FROM bronze.article_fulltext").fetchone()[0], 1)
                with self.assertRaises(KeyError):
                    stage(db, [row, {}], now)
                self.assertEqual(db.sql("SELECT title FROM bronze.rss_raw").fetchone()[0], "Updated")
                stage(db, [extract(FEED, dict(ITEM, content=[]))], now)
                self.assertEqual(db.sql("SELECT count(*) FROM bronze.article_fulltext").fetchone()[0], 0)
                stage(db, [row], now)
            source = dict(name=FEED.name, url=row["link"], feed_entry_id=key)
            edition = dict(coverage="coverage.json", stories=[dict(id="test", sources=[source])])
            (inbox / "edition.json").write_text(json.dumps(edition))
            for headline in [row["title"], "A different headline"]:
                reports = {key: dict(headline=headline)}
                (inbox / "coverage.json").write_text(json.dumps(dict(stories=dict(test=dict(reports=reports)))))
                if headline == row["title"]:
                    self.assertEqual(verify(inbox / "edition.json", inbox)["feed_body"], 1)
                else:
                    with self.assertRaises(ValueError):
                        verify(inbox / "edition.json", inbox)


if __name__ == "__main__":
    unittest.main()
