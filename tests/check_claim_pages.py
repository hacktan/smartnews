"""Verify the reader and its claim panels against the Mac snapshot without opening external links."""
import collections
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
from urllib.parse import quote

import duckdb

from check_edition import Page

ROOT = Path(__file__).resolve().parents[1]
SITE = "http://127.0.0.1:3000"
DB_PATH = os.environ.get("DB_PATH", ROOT / "data/edition/smartnews-20261230-local.duckdb")


class ReaderPage(Page):
    def __init__(self, url):
        self.headings = 0
        self.ids = []
        self.images = []
        super().__init__(url)

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        values = dict(attrs)
        if values.get("id"):
            self.ids.append(values["id"])
        if tag == "h1":
            self.headings += 1
        if tag == "img":
            self.images.append(values)


def check(row):
    kind, key, payload = row
    review = json.loads(payload)
    path = f"/{kind}/{quote(key, safe='')}"
    page = ReaderPage(SITE + path)
    assert page.headings == 1 and page.ids.count("reader") == 1, path
    assert len(set(page.ids)) == len(page.ids), path
    assert all(link[1:] in page.ids for link in page.links if link and link.startswith("#")), path
    assert "#article-text" in page.links and page.contains("At a glance"), path
    for image in page.images:
        assert image.get("width") and image.get("height") and "alt" in image, path
        if image["src"].startswith("/photos/"):
            location = ROOT / "frontend/public" / image["src"].lstrip("/")
            assert location.is_file() and image["alt"] and not page.contains("AI illustration"), path
            assert location.with_name(location.stem + "-small.webp").is_file(), path
            assert any(link and link.startswith(("https://creativecommons.org/", "https://www.nasa.gov/nasa-brand-center/"))
                       for link in page.links), path
        if image["src"].startswith("/illustrations/"):
            location = ROOT / "frontend/public" / image["src"].lstrip("/")
            assert location.is_file() and image["alt"] and page.contains("AI illustration by SmartNews"), path
            assert location.with_name(location.stem + "-small.webp").is_file(), path
    assert page.contains("Claim review") and "#claim-review" in page.links, path
    assert not page.contains("Model confidence"), path
    analysis = review.get("analysis")
    if analysis:
        assert "#source-analysis" in page.links and page.contains("Sources & framing"), path
        for report in analysis["reports"]:
            assert report["url"] in page.links, path
            if report["phrase"]:
                assert page.contains(report["phrase"]), path
        if analysis["reviewed_on"]:
            assert page.contains(analysis["alternative"]) and page.contains(analysis["question"]), path
        else:
            assert page.contains("Automatic reading notes"), path
    if not review["reviewed_on"]:
        assert page.contains("Not checked") and page.contains("Claim review pending") and "#claim-1" not in page.links, path
        return "pending"
    for i, claim in enumerate(review["claims"], start=1):
        assert f"#claim-{i}" in page.links and page.contains(claim["text"]), path
        if claim["origin"] == "headline" and claim["assessment"] == "needs_context":
            assert page.contains("Headline needs context") and page.contains(claim["reason"]), path
        for citation in claim["evidence"] + claim["reports"]:
            assert citation["url"] in page.links, (path, citation["url"])
    return f"reviewed {kind}"


if __name__ == "__main__":
    with duckdb.connect(str(DB_PATH), read_only=True) as db:
        records = db.execute("SELECT page_type, page_id, payload FROM serve.claim_reviews").fetchall()
    assert records
    with ThreadPoolExecutor(max_workers=4) as workers:
        totals = collections.Counter(workers.map(check, records))
    print(f"PASS {len(records)} rendered claim panels", dict(totals))
