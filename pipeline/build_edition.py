"""Combine reviewed English digests with a read-only archive for the SmartNews API."""
import argparse
import html
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import duckdb

if __package__:
    from .claim_reviews import project_reviews
    from .publication import project_sources, publisher_name, restore_scores, source_host
else:
    from claim_reviews import project_reviews
    from publication import project_sources, publisher_name, restore_scores, source_host

TABLES = (
    "article_cards", "article_detail", "category_feeds", "compiled_stories",
    "daily_briefing", "entity_index", "hype_snapshots", "story_arcs",
    "story_claims", "story_clusters", "trending_topics",
)
SITE = "https://frontend-chi-brown-98.vercel.app"
BYLINE = "SmartNews · GPT-6.3 Astra"


def uid(value):
    return sha256(value.encode()).hexdigest()[:32]


def insert(db, table, **row):
    names = ", ".join(row)
    marks = ", ".join("?" for _ in row)
    db.execute(f"INSERT INTO serve.{table} ({names}) VALUES ({marks})", list(row.values()))


def validate(story):
    sources = story["sources"]
    urls = [urlsplit(s["url"]) for s in sources]
    labels = {s["name"].strip().casefold() for s in sources}
    names = {publisher_name(s["url"], s["name"]).casefold() for s in sources}
    hosts = {source_host(s["url"]) for s in sources}
    if (len(sources) < 2 or len(names) != len(sources) or len(labels) != len(sources) or not all(labels)
            or not all(hosts) or not all(names) or len(hosts) != len(sources)
            or any(url.scheme != "https" or not url.hostname for url in urls)):
        raise ValueError("Check source names and domains")
    if not re.fullmatch(r"[a-z0-9-]+", story["id"]) or not story["title"].strip():
        raise ValueError("Invalid story ID or title")
    if "image" in story:
        image = story["image"]
        if (not re.fullmatch(r"/photos/[a-z0-9-]+[.]webp", image)
                or not (Path(__file__).resolve().parents[1] / "frontend/public" / image[1:]).is_file()):
            raise ValueError(f"Missing licensed editorial photo: {image}")
    for source in sources:
        if "feed_entry_id" in source and source["feed_entry_id"] != uid(source["url"]):
            raise ValueError("Feed item and published URL differ")
    scores = story["scores"]
    if (set(scores) != {"importance_score", "credibility_score", "hype_score"}
            or any(type(v) not in (int, float) or not 0 <= v <= 1 for v in scores.values())):
        raise ValueError("Invalid editorial scores")
    if len("\n\n".join(story["body"])) < 300 or not story["claims"]:
        raise ValueError("Missing story text or claims")
    for claim in story["claims"]:
        support = claim["support"]
        if (not support or len(support) != len(set(support))
                or not set(support) <= set(range(len(sources)))):
            raise ValueError("Invalid claim attribution")


def add_article(db, story, now, entry, name, title, summary, url, published, related,
                *, body=None):
    # Source cards carry links and original short notes. Only our digest has a full text.
    scores = story["scores"] if body else {}
    common = dict(entry_id=entry, title=title, source_name=name, category=story["category"],
                  subtopic=story["subtopic"], published_at=published,
                  publish_date=published.date(), link=url, language="en",
                  updated_at=now, **scores)
    if body and story.get("image"):
        common["image_url"] = story["image"]
    insert(db, "category_feeds", **common, summary_snippet=summary)
    if body:
        words = len(body.split())
        common.update(word_count=words, read_time_min=(words + 219) // 220)
    insert(db, "article_cards", **common, summary_snippet=summary)
    entities = []
    if body:
        for entity, kind in story.get("entities", {}).items():
            entities.append({"name": entity, "type": kind})
            insert(db, "entity_index", entity_name=entity, entity_type=kind,
                   entry_id=entry, title=title, source_name=name, category=story["category"],
                   published_at=published, updated_at=now, **scores)
    insert(db, "article_detail", **common, clean_summary=summary,
           entities=json.dumps(entities), related_entry_ids=",".join(related),
           has_full_text=bool(body), full_text=body, ai_summary=summary if body else None,
           why_it_matters=story["why"] if body else None)


def add_story(db, story, now, site):
    validate(story)
    key = story["id"]
    if db.execute("SELECT 1 FROM serve.compiled_stories WHERE story_id = ?", [key]).fetchone():
        raise ValueError(f"Story already in archive: {key}")
    sources = story["sources"]
    names = [s["name"] for s in sources]
    dates = [datetime.fromisoformat(s["published"]).astimezone(timezone.utc)
             if "T" in s["published"] else datetime.fromisoformat(s["published"]).replace(tzinfo=timezone.utc)
             for s in sources]
    if max(dates) > now:
        raise ValueError("Source date after publication")
    ids = [uid(s["url"]) for s in sources]
    for source, published, entry in zip(sources, dates, ids):
        add_article(db, story, now, entry, source["name"], source["title"], source["note"],
                    source["url"], published, [key])
    body = "\n\n".join(story["body"])
    add_article(db, story, now, key, BYLINE, story["title"], story["summary"],
                f"{site}/story/{key}", now, ids, body=body)

    claims, consensus = [], []
    for c in story["claims"]:
        text = c["text"]
        by = [names[i] for i in c["support"]]
        if len(by) > 1:
            consensus.append(text)
        claims.append(dict(claim=text, confirmed_by=by, disputed_by=[], confidence=None))
        insert(db, "story_claims", story_id=key, claim_group_id=uid(key + text),
               claim_text=text, claim_normalized=text.casefold(),
               verdict="CONSENSUS" if len(by) > 1 else "SINGLE_SOURCE",
               confirm_count=len(by), dispute_count=0, sources_confirming=json.dumps(by),
               sources_disputing="[]", entry_ids=json.dumps([ids[i] for i in c["support"]]),
               updated_at=now)
    insert(db, "compiled_stories", story_id=key, compiled_title=story["title"],
           compiled_summary=story["summary"], compiled_body=body,
           source_count=len(names), sources_used=json.dumps(names), key_claims=json.dumps(claims),
           consensus_points=json.dumps(consensus), divergence_points="[]", entry_ids=json.dumps(ids),
           category=story["category"], first_published=min(dates), last_published=max(dates),
           compiled_at=now, updated_at=now)


def apply_article_categories(db, categories):
    """A reviewed correction is keyed by entry ID and applies to all serving surfaces."""
    if not categories:
        return
    db.execute("CREATE TEMP TABLE reviewed_categories(entry_id VARCHAR PRIMARY KEY, category VARCHAR)")
    db.executemany("INSERT INTO reviewed_categories VALUES (?, ?)",
                   [(entry, label) for label, entries in categories.items() for entry in entries])
    if db.execute("""
        SELECT entry_id FROM reviewed_categories ANTI JOIN serve.article_cards USING (entry_id)
    """).fetchone():
        raise ValueError("Unrecognized archived article in category review")
    for table in ("article_cards", "article_detail", "category_feeds", "entity_index"):
        db.execute(f"""
            UPDATE serve.{table} a SET category = r.category
            FROM reviewed_categories r WHERE r.entry_id = a.entry_id
        """)
    db.execute("DROP TABLE reviewed_categories")


def apply_archive_review(db, review):
    """Apply reviewed metadata to the serving copy. Retain the original match history."""
    for story, changes in review.items():
        row = db.execute("""
            SELECT category, compiled_body, entry_ids FROM serve.compiled_stories WHERE story_id = ?
        """, [story]).fetchone()
        if not row:
            raise ValueError(f"Unknown story in archive review: {story}")
        category, body, raw_ids = row
        if "attribution" in changes:
            original, correction = changes["attribution"]
            if body.count(original) != 1:
                raise ValueError(f"Unexpected archived attribution in {story}")
            body = body.replace(original, correction)
        ids = json.loads(raw_ids)
        excluded = list(changes.get("exclude_sources", {}))
        if excluded:
            if not set(excluded) < set(ids):
                raise ValueError(f"Invalid source exclusions in {story}")
            ids = [e for e in ids if e not in excluded]
            db.execute("""
                DELETE FROM serve.story_claims WHERE story_id = ?
                AND list_has_any(entry_ids::VARCHAR[], ?::VARCHAR[])
            """, [story, excluded])
        db.execute("""
            UPDATE serve.compiled_stories SET category = ?, compiled_body = ?, entry_ids = ?
            WHERE story_id = ?
        """, [changes.get("category", category), body, json.dumps(ids), story])


def paragraph_text(raw, saved):
    """Recover RSS block boundaries only where the archived text still matches."""
    parts = re.split(r"</(?:p|li|div|h[1-6])\s*>|<br\s*/?>", html.unescape(raw), flags=re.I)
    paragraphs = [" ".join(re.sub(r"<[^>]+>", "", part).split()) for part in parts]
    result = "\n\n".join(filter(None, paragraphs))
    if "\n\n" in result and "".join(result.split()) == "".join(saved.split()):
        return result
    return saved


def restore_paragraphs(db):
    rows = db.execute("""
        SELECT a.entry_id, r.summary, a.clean_summary
        FROM archive.bronze.rss_raw r JOIN serve.article_detail a USING (entry_id)
        WHERE coalesce(a.full_text, '') = '' AND a.clean_summary IS NOT NULL AND r.summary IS NOT NULL
    """).fetchall()
    changes = [(text, key) for key, raw, saved in rows if (text := paragraph_text(raw, saved)) != saved]
    if changes:
        db.executemany("UPDATE serve.article_detail SET clean_summary = ? WHERE entry_id = ?", changes)


def build(archive, edition, output, site=SITE):
    day = date.fromisoformat(edition["date"])
    stories = edition["stories"]
    now = datetime.fromisoformat(edition["published_at"]).astimezone(timezone.utc)
    if not stories or now.date() != day or now > datetime.now(timezone.utc):
        raise ValueError("Check edition date and publication time")
    if output.exists() or not archive.is_file():
        raise ValueError("Use an existing input archive and a new output file")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp) / "edition.duckdb"
        with duckdb.connect(str(candidate)) as db:
            db.execute("SET TimeZone = 'UTC'")
            path = str(archive.resolve()).replace("'", "''")
            db.execute(f"ATTACH '{path}' AS archive (READ_ONLY)")
            db.execute("CREATE SCHEMA serve")
            for table in TABLES:
                db.execute(f"CREATE TABLE serve.{table} AS SELECT * FROM archive.serve.{table}")
            db.execute("CREATE SCHEMA gold")
            db.execute("CREATE TABLE gold.story_matches AS SELECT * FROM archive.gold.story_matches")
            available = {row[0] for row in db.execute("""
                SELECT table_schema || '.' || table_name FROM information_schema.tables
                WHERE table_catalog = 'archive'
            """).fetchall()}
            apply_article_categories(db, edition.get("article_category_review"))
            if "gold.news_articles" in available:
                restore_scores(db)
                source_table = "archive.gold.news_articles"
            elif "serve.story_sources" in available:
                source_table = "archive.serve.story_sources"
            else:
                raise ValueError("Rebuild from the full archive to recover missing scores and sources")
            if db.execute("SELECT 1 FROM serve.daily_briefing WHERE briefing_date = ?", [day]).fetchone():
                raise ValueError("Edition already exists for this day")
            apply_archive_review(db, edition.get("archive_review", {}))
            for story in stories:
                add_story(db, story, now, site.rstrip("/"))
            bullets = "\n".join("- " + s["brief"] for s in stories)
            insert(db, "daily_briefing", briefing_date=day, briefing_text=bullets,
                   bullet_points=bullets, article_count=len(stories),
                   top_entry_ids=",".join(s["id"] for s in stories), generated_at=now)
            if db.execute("SELECT entry_id FROM serve.article_cards GROUP BY 1 HAVING count(*) > 1").fetchone():
                raise ValueError("Duplicate article or source URL")
            project_sources(db, source_table)
            ledger = None
            if edition.get("claim_reviews"):
                path = Path(__file__).resolve().parents[1] / "editions" / edition["claim_reviews"]
                ledger = json.loads(path.read_text(encoding="utf-8"))
            analysis = None
            if edition.get("coverage"):
                path = Path(__file__).resolve().parents[1] / "editions" / edition["coverage"]
                analysis = json.loads(path.read_text(encoding="utf-8"))
            project_reviews(db, ledger, previous="serve.claim_reviews" in available,
                            coverage_file=analysis,
                            gold_table=source_table if "gold.news_articles" in available else None)
            if "bronze.rss_raw" in available:
                restore_paragraphs(db)
        # A hard link publishes a complete file locally and refuses to replace an existing one.
        output.hardlink_to(candidate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archive", type=Path, default=Path("smartnews.duckdb"))
    parser.add_argument("--site", default=SITE)
    args = parser.parse_args()
    edition = json.loads(args.edition.read_text(encoding="utf-8"))
    build(args.archive, edition, args.output, args.site)
    print(f"Built {args.output} with {len(edition['stories'])} new stories")
