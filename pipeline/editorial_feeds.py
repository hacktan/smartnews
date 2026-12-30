"""Stage publisher-supplied RSS/Atom content for editorial review, outside public releases."""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit

import duckdb
import feedparser
import httpx
from lxml import etree, html

INBOX = Path(__file__).resolve().parents[1] / "data" / "ingestion"


@dataclass(frozen=True)
class Feed:
    name: str
    url: str
    # Only feeds sampled for article bodies qualify. Each entry still needs review.
    body: bool = False


FEEDS = (
    Feed("NASA", "https://www.nasa.gov/feed/", True),
    Feed("NASA", "https://www.nasa.gov/blogs/spacestation/feed/", True),
    Feed("MIT News", "https://news.mit.edu/rss/feed", True),
    Feed("Space.com", "https://www.space.com/feeds/all", True),
    Feed("Global Voices", "https://globalvoices.org/feed/", True),
    Feed("The Conversation", "https://theconversation.com/us/articles.atom", True),
    Feed("Wikimedia Diff", "https://diff.wikimedia.org/feed/", True),
    Feed("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml"),
    Feed("Mongabay", "https://news.mongabay.com/feed/"),
    Feed("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index"),
    Feed("The Guardian", "https://www.theguardian.com/sport/rss"),
    Feed("The Guardian", "https://www.theguardian.com/business/rss"),
    Feed("The Guardian", "https://www.theguardian.com/world/rss"),
)
TRUNCATED = re.compile(
    r"(?:…|\.{3}|\[\s*…\s*\]|read (?:more|the full (?:article|story))|continue reading)\s*[.→»]*$",
    re.I,
)


def absolute(base, value):
    url = urlsplit(urljoin(base, unescape(value.strip()))) if value else None
    if url and url.scheme in {"http", "https"} and url.hostname and not url.username:
        return url._replace(fragment="").geturl()
    return None


def canonical(url):
    parsed = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid"}]
    path = parsed.path
    if parsed.hostname == "news.un.org":
        path = path.replace("/feed/view/en/story/", "/en/story/")
    return parsed._replace(path=path, query=urlencode(query), fragment="").geturl()


def document(value):
    tree = html.fragment_fromstring(value or "", create_parent="div")
    for node in tree.xpath("//script|//style|//iframe|//form|//noscript|//nav|//footer"):
        node.drop_tree()
    return tree


def paragraphs(tree):
    for node in tree.xpath("//figure|//figcaption"):
        node.drop_tree()
    for node in tree.xpath("//p|//h2|//h3|//li|//br|//div"):
        node.tail = "\n" + (node.tail or "")
    lines = [" ".join(line.split()) for line in tree.text_content().splitlines()]
    return "\n\n".join(line for line in lines if line)


def width(media):
    return int(media["width"]) if str(media.get("width", "")).isdigit() else 0


def image_candidate(entry, base, trees):
    """Return a review candidate only. No image, enclosure or article URL is fetched."""
    media = sorted(entry.get("media_content", []), key=width, reverse=True)
    links = [item for item in entry.get("links", []) if item.get("rel") == "enclosure"]
    for item in [*media, *links]:
        src = absolute(base, item.get("url") or item.get("href"))
        if not src or item.get("medium") in {"video", "audio"}:
            continue
        if (item.get("medium") == "image" or item.get("type", "").startswith("image/")
                or re.search(r"\.(?:jpe?g|png|webp|avif|gif)$", urlsplit(src).path, re.I)):
            if not 0 < width(item) < 80:
                return src, entry.get("media_text") or ""
    for tree in trees:
        for img in tree.xpath("//img"):
            src = absolute(base, img.get("data-src") or img.get("src"))
            if not src or any(str(img.get(k, "")).rstrip("px") in {"0", "1", "2"}
                              for k in ("width", "height")):
                continue
            if re.search(r"(?:pixel|tracker|/track/|/1x1[.])", src, re.I):
                continue
            caption = img.xpath("ancestor::figure[1]//figcaption")
            return src, caption[0].text_content() if caption else img.get("alt", "")
    for item in sorted(entry.get("media_thumbnail", []), key=width, reverse=True):
        src = absolute(base, item.get("url"))
        if src and not 0 < width(item) < 80:
            return src, ""
    return None, ""


def extract(feed, entry):
    link = absolute(feed.url, entry.get("link"))
    title = unescape(entry.get("title", "")).strip()
    if not link or not title:
        return None
    link = canonical(link)
    date = entry.get("published_parsed") or entry.get("updated_parsed")
    content = max((it.get("value", "") for it in entry.get("content", [])
                   if it.get("type", "text/html") in {"text/html", "application/xhtml+xml", "text/plain"}),
                  key=len, default="")
    body, summary = document(content), document(entry.get("summary"))
    image, caption = image_candidate(entry, link, (body, summary))
    text, excerpt = paragraphs(body), paragraphs(summary)
    if not feed.body:
        kind = "excerpt"
    elif len(text.split()) < 60 or text == excerpt or TRUNCATED.search(text):
        kind = "short_or_truncated"
    else:
        kind = "feed_body"
    credit = dict.fromkeys(i["content"] for i in entry.get("media_credit", []) if i.get("content"))
    return dict(entry_id=sha256(link.encode()).hexdigest()[:32], title=title, link=link,
                feed_source=feed.name, feed_url=feed.url, summary=excerpt or text[:320],
                published_at=datetime(*date[:6], tzinfo=timezone.utc) if date else None,
                author=entry.get("author"), tags=",".join(t.get("term", "") for t in entry.get("tags", [])),
                rss_image_url=image, caption=" ".join(str(caption).split()), credit=" · ".join(credit),
                kind=kind, full_text=text if kind == "feed_body" else None)


def prepare(db):
    db.execute("""CREATE TABLE IF NOT EXISTS bronze.article_fulltext (
        entry_id VARCHAR PRIMARY KEY, full_text VARCHAR, image_url VARCHAR, text_length INTEGER,
        extraction_ok BOOLEAN, extraction_err VARCHAR, source_domain VARCHAR, robots_allowed BOOLEAN,
        scraped_at TIMESTAMPTZ, pipeline_run_id VARCHAR)""")
    db.execute("""CREATE TABLE IF NOT EXISTS bronze.feed_evidence (
        entry_id VARCHAR PRIMARY KEY, kind VARCHAR, credit VARCHAR, caption VARCHAR,
        rights_status VARCHAR, pipeline_run_id VARCHAR)""")


def stage(db, rows, now):
    run = now.isoformat()
    db.begin()
    try:
        for row in rows:
            key, text, image = row["entry_id"], row["full_text"], row["rss_image_url"]
            db.execute("""INSERT OR REPLACE INTO bronze.rss_raw
                (entry_id,title,link,summary,published_at,author,tags,feed_source,feed_url,
                 rss_image_url,ingested_at,pipeline_run_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                       [key, row["title"], row["link"], row["summary"], row["published_at"],
                        row["author"], row["tags"], row["feed_source"], row["feed_url"], image, now, run])
            db.execute("""INSERT OR REPLACE INTO bronze.feed_evidence
                VALUES (?,?,?,?,?,?)""", [key, row["kind"], row["credit"], row["caption"],
                                          "review_required" if image else "no_image", run])
            # Remove stale bodies if the publisher has replaced a story with a stub.
            if text:
                db.execute("""INSERT OR REPLACE INTO bronze.article_fulltext
                    VALUES (?,?,?,?,true,NULL,?,NULL,NULL,?)""",
                           [key, text, image, len(text), urlsplit(row["link"]).hostname, run])
            else:
                db.execute("DELETE FROM bronze.article_fulltext WHERE entry_id = ?", [key])
        db.commit()
    except Exception:
        db.rollback()
        raise


def read(feed):
    try:
        response = httpx.get(feed.url, timeout=20, follow_redirects=True,
                             headers={"User-Agent": "SmartNews/1.0 RSS reader (+https://github.com/hacktan/smartnews)"})
        response.raise_for_status()
        parsed = feedparser.parse(response.content)
        rows = [row for e in parsed.entries if (row := extract(feed, e))]
        if not rows:
            raise ValueError("No usable entries")
        return rows, None
    except (httpx.HTTPError, etree.LxmlError, ValueError, TypeError, KeyError) as error:
        return [], str(error)


def collect(create_raw_table):
    INBOX.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    selected, errors = {}, {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for feed, (rows, error) in zip(FEEDS, pool.map(read, FEEDS)):
            if error:
                errors[feed.url] = error
                print(f"ERROR {feed.url} {error}")
                continue
            print(f"{feed.url}: {len(rows)} entries, {sum(bool(r['full_text']) for r in rows)} "
                  f"bodies, {sum(bool(r['rss_image_url']) for r in rows)} images")
            for row in rows:
                key = row["entry_id"]
                if key not in selected or (row["full_text"] and not selected[key]["full_text"]):
                    selected[key] = row
    if not selected:
        return 1
    with duckdb.connect(str(INBOX / "editorial.duckdb")) as db:
        create_raw_table(db)
        prepare(db)
        stage(db, selected.values(), now)
    items = [{k: row[k] for k in ("entry_id", "title", "link", "feed_source", "kind", "published_at")}
             | dict(words=len((row["full_text"] or "").split()), image=bool(row["rss_image_url"]))
             for row in selected.values()]
    out = INBOX / "latest.json"
    out.with_suffix(".tmp").write_text(json.dumps(dict(collected_at=now, errors=errors, items=items),
                                                   default=str, indent=2, ensure_ascii=False))
    out.with_suffix(".tmp").replace(out)
    print(f"{len(items)} unique entries staged. Review {out}")
    return int(bool(errors))


def verify(edition_path, inbox=INBOX):
    """Match selected publisher records and headline comparisons without making a network request."""
    edition = json.loads(edition_path.read_text())
    coverage = json.loads(edition_path.with_name(edition["coverage"]).read_text())
    counts = {"feed_body": 0, "excerpt": 0, "short_or_truncated": 0, "external": 0}
    with duckdb.connect(str(inbox / "editorial.duckdb"), read_only=True) as db:
        for story in edition["stories"]:
            reports = coverage["stories"][story["id"]]["reports"]
            for source in story["sources"]:
                key = source.get("feed_entry_id")
                if not key:
                    counts["external"] += 1
                    continue
                row = db.execute("""
                    SELECT r.link, r.feed_source, r.title, e.kind, f.full_text IS NOT NULL
                    FROM bronze.rss_raw r JOIN bronze.feed_evidence e USING (entry_id)
                    LEFT JOIN bronze.article_fulltext f USING (entry_id)
                    WHERE r.entry_id = ?
                """, [key]).fetchone()
                expected = (source["url"], source["name"], reports[key]["headline"])
                if not row or row[:3] != expected or (row[3] == "feed_body") != row[4]:
                    raise ValueError(f"Recheck article and headline before release: {source['url']}")
                counts[row[3]] += 1
    print("Selected source records:", counts)
    return counts
