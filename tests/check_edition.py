"""Check the current reviewed edition against a running API and optional website."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.request import Request, urlopen


def fetch(url):
    req = Request(url, headers={"User-Agent": "SmartNews/edition-check"})
    with urlopen(req, timeout=90) as response:
        return response.read().decode("utf-8")


class Page(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.links = set()
        self.headlines = []
        self.text = []
        self.skip = False
        self.feed(fetch(url))

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.skip = True
        if tag == "article" and dict(attrs).get("data-rank"):
            self.headlines.append(int(dict(attrs)["data-rank"]))
        if tag == "a":
            self.links.add(dict(attrs).get("href"))

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head"):
            self.skip = False

    def handle_data(self, text):
        if not self.skip:
            self.text.append(text)

    def contains(self, text):
        return " ".join(text.split()) in " ".join(" ".join(self.text).split())


def check(edition, api, site):
    def get(path):
        return json.loads(fetch(f"{api}/api/{path}"))

    stories = edition["stories"]
    ids = {s["id"] for s in stories}
    home = get("home")
    leads = home["top_stories"]
    assert ids == {row["entry_id"] for row in leads} and len(leads) == len(ids), "Wrong edition"
    assert all(row["is_digest"] for row in leads), "Non-digest in lead stories"
    assert ids <= {row["story_id"] for row in get("stories")["items"]}, "Missing compilations"
    briefing = get("briefing/daily")
    assert briefing["briefing_date"] == edition["date"], "Briefing date"
    assert briefing["article_count"] == len(stories)
    assert set(briefing["top_entry_ids"].split(",")) == ids
    if site:
        homepage = Page(site)
        assert homepage.headlines == list(range(1, len(leads) + 1)), "Unexpected layout ranks"
        positions = [" ".join(homepage.text).index(row["title"]) for row in leads]
        assert positions == sorted(positions), "Headlines differ from the ranked edition"
        for row in leads:
            assert homepage.contains(f'Impact {round(row["importance_score"] * 100)}'), row["entry_id"]
            if row["reviewed_claims"]:
                for anchor in ("claim-review", "source-analysis"):
                    assert f'/article/{row["entry_id"]}#{anchor}' in homepage.links, anchor
        story_list = Page(site + "/stories")
        daily = Page(site + "/briefing")
        coverage = Page(site + "/coverage")
        reviews = Page(site + "/reviews")
        categories = {r["label"]: r["slug"] for r in get("categories")["categories"]}
        feeds = {label: Page(f"{site}/category/{categories[label]}") for label in {s["category"] for s in stories}}
    for story in stories:
        key = story["id"]
        article = get(f"article/{key}")
        detail = get(f"story/{key}")
        response = get(f"story/{key}/claims")
        claims = response["items"]
        if edition.get("claim_reviews"):
            panel = detail["claim_review"]
            assert article["claim_review"] == panel == response["claim_review"]
            assert panel["reviewed_on"] and [c["text"] for c in panel["claims"]] == [
                c["text"] for c in story["claims"]
            ]
        assert article["title"] == detail["compiled_title"] == story["title"]
        assert article["full_text"] == detail["compiled_body"] == "\n\n".join(story["body"])
        assert article["link"].endswith("/story/" + key)
        if story.get("image"):
            assert article["image_url"] == story["image"], key
            assert detail["claim_review"]["analysis"]["reviewed_on"], key
        urls = {s["url"] for s in story["sources"]}
        assert {a["link"] for a in article["related_articles"]} == urls
        assert {a["link"] for a in detail["source_articles"]} == urls
        assert len(claims) == len(story["claims"])
        for c in story["claims"]:
            claim = next(row for row in claims if row["claim_text"] == c["text"])
            assert json.loads(claim["sources_confirming"]) == [
                story["sources"][i]["name"] for i in c["support"]
            ]
        assert story["brief"] in briefing["briefing_text"]
        if site:
            assert f"/article/{key}" in homepage.links, f"Missing card: {key}"
            assert f"/story/{key}" in story_list.links, f"Missing story link: {key}"
            assert daily.contains(story["brief"].split("**")[-1].strip(" —")), f"Briefing: {key}"
            assert f"/article/{key}" in daily.links, f"Missing daily card: {key}"
            assert f"/article/{key}" in feeds[story["category"]].links, f"Missing category card: {key}"
            if edition.get("coverage"):
                assert f"/story/{key}#source-analysis" in coverage.links, f"Missing source analysis: {key}"
            if edition.get("claim_reviews"):
                for i in range(1, len(claims) + 1):
                    assert f"/story/{key}#claim-{i}" in reviews.links, f"Missing review: {key}/{i}"
            reader = Page(f"{site}/article/{key}")
            sources = Page(f"{site}/story/{key}")
            assert article["link"] in reader.links, f"Missing cross-link: {key}"
            assert urls <= sources.links, f"Missing source URL: {key}"
            for paragraph in story["body"]:
                assert sources.contains(paragraph) and reader.contains(paragraph), f"Missing text: {key}"
        print(f"PASS {key} | {len(urls)} sources | {len(claims)} claims")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", type=Path)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--site")
    args = parser.parse_args()
    check(json.loads(args.edition.read_text(encoding="utf-8")), args.api.rstrip("/"),
          args.site.rstrip("/") if args.site else None)
