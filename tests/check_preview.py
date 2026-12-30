"""Walk the restored Mac preview only, without contacting the linked publishers."""
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.error import HTTPError
from urllib.parse import urlencode

from check_edition import Page, fetch

SITE = "http://127.0.0.1:3000"
API = "http://127.0.0.1:8000/api"


def api(path):
    return json.loads(fetch(API + path))


def missing(url):
    try:
        fetch(url)
    except HTTPError as exc:
        assert exc.code == 404, (url, exc.code)
        return
    raise AssertionError(f"Unknown slug did not return 404 for {url}")


def check_page(path):
    page = Page(SITE + path)
    for marker in ("warming up", "temporarily unavailable", "Could not load", "Unable to load",
                   "Something went wrong", "This page could not be found"):
        assert not page.contains(marker), (path, marker)
    return page


def check_story(item):
    path = "/story/" + item["story_id"]
    detail = api(path)
    page = check_page(path)
    assert page.contains(item["compiled_title"]) and page.contains(item["category"]), path
    review = detail["claim_review"]
    assert page.contains("Claim review") and review["claims"], path
    for claim in review["claims"]:
        assert page.contains(claim["text"]) and page.contains(claim["reason"]), path
        for evidence in claim["evidence"]:
            assert evidence["url"] in page.links, path
    links = {a["link"] for a in detail["source_articles"]}
    assert links and links <= page.links, path
    count = item["source_count"]
    assert page.contains(f"{count} publisher" + ("s" if count != 1 else "")), path
    if count == 1:
        assert page.contains("Single publisher.") and not page.contains("Shared reporting"), path
    if item["story_id"].endswith(("20261230", "20261229", "20261228")):
        assert not page.contains("Model confidence"), path
    return len(links)


def main():
    home = check_page("/")
    links = sorted(h for h in home.links if h and h.startswith("/") and not h.startswith("//"))
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = dict(zip(links, pool.map(check_page, links)))
        print(f"PASS {len(pages)} distinct home links")
        catalog = api("/categories")["categories"]
        assert len(catalog) == 15
        assert sum(c["article_count"] for c in catalog) == 1068
        for category in catalog:
            path = "/category/" + category["slug"]
            page = pages[path]
            feed = api(path)
            assert page.contains(category["label"]) and page.contains(feed["items"][0]["title"]), path
            assert not page.contains("No articles found."), path
            assert feed["total"] == category["article_count"], path
            assert all("/article/" + a["entry_id"] in page.links for a in feed["items"]), path
            params = urlencode(dict(q=feed["items"][0]["title"][:45], category=category["slug"]))
            found = api("/search?" + params)
            assert found["items"] and all(a["category"] == category["label"] for a in found["items"]), path
        missing(API + "/category/unknown-label")
        missing(SITE + "/category/unknown-label")
        print("PASS 15 category pages, search filters and missing-category responses")
        stories = api("/stories?limit=50")["items"]
        counts = list(pool.map(check_story, stories))
        assert len(stories) == 29 and sum(counts) == 53
        print("PASS 29 stories and 53 source links in rendered HTML")
    for entry, expected in (
        ("992c15cdc864e1ebea3ea484525abbf3", "Unscored"),
        ("728c63ea422771a273bf5ed9889c507c", "50/100"),
        ("8d5c36be00455b0dbd8f9048898fd2bd", "0/100"),
        ("house-ai-hearing-20261229", "Editorial estimates"),
    ):
        page = check_page("/article/" + entry)
        if expected.endswith("/100"):
            # React may emit a comment between the numeric value and its unit.
            assert expected in "".join(page.text), (entry, expected)
        else:
            assert page.contains(expected), (entry, expected)
    query = "/search?q=a&max_hype=0"
    result = api(query)
    assert result["total"] > 0 and all(a["hype_score"] == 0 for a in result["items"])
    assert check_page(query).contains(f"{result['total']} result")
    print("PASS missing, midpoint, zero and editorial scores and zero-valued search filter")


if __name__ == "__main__":
    main()
