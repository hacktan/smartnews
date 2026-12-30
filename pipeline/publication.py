"""Shared rules for the article projection and the reviewed edition builder."""
import json
import math
from urllib.parse import parse_qsl, urlencode, urlsplit

# Different sections and domain aliases can represent one publisher.
PUBLISHERS = {
    "bbc.co.uk": "BBC", "bbc.com": "BBC", "theguardian.com": "The Guardian",
    "nytimes.com": "The New York Times", "sciencedaily.com": "ScienceDaily",
    "ft.com": "Financial Times", "bloomberg.com": "Bloomberg",
    "washingtonpost.com": "The Washington Post",
}


def source_host(link):
    url = urlsplit(link or "")
    if url.scheme not in {"https", "http"} or not url.hostname or url.username is not None:
        return ""
    return url.hostname.removeprefix("www.").rstrip(".")


def publisher_name(link, feed):
    host = source_host(link)
    return PUBLISHERS.get(host, (feed or "").strip() or host)


def link_key(link):
    """Compare equivalent links while keeping the original URL for readers."""
    host = source_host(link)
    if not host:
        return ""
    url = urlsplit(link)
    query = [(k, v) for k, v in parse_qsl(url.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in ("fbclid", "gclid")]
    return host + (url.path or "/") + ("?" + urlencode(query) if query else "")


def score(value):
    """Unknown and invalid ratings stay missing. A measured zero is valid."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return round(number, 3) if math.isfinite(number) and 0 <= number <= 1 else None


def average(values):
    ratings = [x for x in values if x is not None]
    return round(sum(ratings) / len(ratings), 3) if ratings else None


def hype_change(start, end):
    return (None if start is None else round(start, 3),
            None if end is None else round(end, 3),
            None if start is None or end is None else round(end - start, 3))


def restore_scores(db):
    """Recover nullable scores using the original Gold records, never a sentinel."""
    for table in ("article_cards", "article_detail", "category_feeds", "entity_index"):
        fields = ["hype_score", "credibility_score", "importance_score"]
        if table != "entity_index":
            fields.append("freshness_score")
        restore = ", ".join(f"{f} = CASE WHEN g.enriched_at IS NOT NULL THEN g.{f} END" for f in fields)
        db.execute(f"""
            UPDATE serve.{table} a SET {restore}
            FROM archive.gold.news_articles g WHERE a.entry_id = g.entry_id
        """)

    # Recompute grouping, scores and dates from the same corrected membership.
    for table, key, members in (
        ("story_clusters", "cluster_id", "SELECT cluster_id, entry_id FROM serve.article_cards"),
        ("story_arcs", "arc_id", "SELECT arc_id, unnest(entry_ids::VARCHAR[]) entry_id FROM serve.story_arcs"),
    ):
        if table == "story_arcs":
            extra = "category = s.cat, hype_start = s.h1, hype_end = s.h2, hype_trend = round(s.h2 - s.h1, 3)"
        else:
            extra = "top_categories = s.cat, label = 'Cluster ' || (s.cluster_id + 1) || ' - ' || s.cat"
        db.execute(f"""
            UPDATE serve.{table} t SET avg_hype = s.hype, avg_importance = s.imp,
                                      avg_credibility = s.cred, {extra}
            FROM (
                SELECT m.{key}, mode(category ORDER BY category) cat,
                       round(avg(hype_score), 3) hype, round(avg(importance_score), 3) imp,
                       round(avg(credibility_score), 3) cred,
                       first(hype_score ORDER BY published_at, a.entry_id) h1,
                       last(hype_score ORDER BY published_at, a.entry_id) h2
                FROM ({members}) m LEFT JOIN serve.article_cards a USING (entry_id)
                GROUP BY m.{key}
            ) s WHERE s.{key} = t.{key}
        """)
    refresh_topics(db)


def refresh_topics(db):
    """Refresh only the snapshot date represented by the current serving window."""
    as_of = db.execute("SELECT max(updated_at) FROM serve.article_cards").fetchone()[0]
    if as_of is None:
        return
    db.execute("""
        CREATE OR REPLACE TEMP TABLE topic_totals AS
        SELECT coalesce(nullif(subtopic, ''), category) AS topic,
               mode(category ORDER BY category) AS category, count(*) AS article_count,
               round(avg(importance_score), 3) AS avg_importance,
               round(avg(hype_score), 3) AS avg_hype,
               round(avg(credibility_score), 3) AS avg_credibility,
               first(source_name ORDER BY importance_score DESC NULLS LAST, entry_id) AS top_source,
               max(published_at) AS latest_at,
               string_agg(entry_id, ',' ORDER BY importance_score DESC NULLS LAST, entry_id) AS top_entry_ids
        FROM serve.article_cards WHERE publish_date >= ?::DATE - 7
        GROUP BY 1
    """, [as_of])
    db.execute("DELETE FROM serve.trending_topics")
    db.execute("""
        INSERT INTO serve.trending_topics
        SELECT topic, category, article_count, avg_importance, avg_hype,
               top_source, latest_at, top_entry_ids, ?
        FROM topic_totals ORDER BY article_count DESC, avg_importance DESC NULLS LAST, topic LIMIT 50
    """, [as_of])
    db.execute("DELETE FROM serve.hype_snapshots WHERE snapshot_date = ?::DATE", [as_of])
    db.execute("""
        INSERT INTO serve.hype_snapshots
        SELECT topic, category, ?::DATE, article_count, avg_hype, avg_credibility, avg_importance, ?
        FROM topic_totals
    """, [as_of, as_of])
    db.execute("DROP TABLE topic_totals")


def project_sources(db, source_table="gold.news_articles"):
    """Build a compact citation index, including references too short for the feed."""
    # A previous edition can itself be the input. Preserve its unlisted references.
    feed = "source_name" if source_table.endswith("story_sources") else "feed_source"
    rows = db.execute(f"""
        WITH refs AS (
            SELECT unnest(entry_ids::VARCHAR[]) entry_id FROM serve.compiled_stories
            UNION SELECT unnest(entry_ids::VARCHAR[]) entry_id FROM gold.story_matches
        )
        SELECT entry_id, title, source_name, link, published_at, category
        FROM serve.article_cards c
        WHERE NOT EXISTS (SELECT 1 FROM serve.compiled_stories s WHERE s.story_id = c.entry_id)
        UNION ALL
        SELECT g.entry_id, g.title, g.{feed}, g.link, g.published_at, g.category
        FROM {source_table} g JOIN refs USING (entry_id)
        ANTI JOIN serve.article_cards USING (entry_id)
    """).fetchall()
    db.execute("""
        CREATE OR REPLACE TABLE serve.story_sources (
            entry_id VARCHAR PRIMARY KEY, title VARCHAR, source_name VARCHAR,
            link VARCHAR, published_at TIMESTAMPTZ, category VARCHAR, link_key VARCHAR
        )
    """)
    index = {}
    records = []
    for entry, title, name, link, published, category in rows:
        key = link_key(link)
        if not key or not title:
            continue
        publisher = publisher_name(link, name)
        index[entry] = (name, publisher)
        records.append((entry, title, publisher, link, published, category, key))
    if records:
        db.executemany("INSERT INTO serve.story_sources VALUES (?, ?, ?, ?, ?, ?, ?)", records)

    for story, raw_ids, raw_claims in db.execute("""
        SELECT story_id, entry_ids, key_claims FROM serve.compiled_stories
    """).fetchall():
        ids = json.loads(raw_ids)
        if not ids or any(entry not in index for entry in ids):
            raise ValueError(f"Unresolved source reference in {story}")
        aliases = dict(index[entry] for entry in ids)
        names = list(dict.fromkeys(index[entry][1] for entry in ids))
        single = len(names) == 1
        claims = json.loads(raw_claims or "[]")
        for claim in claims:
            for field in ("confirmed_by", "disputed_by"):
                # Legacy summaries sometimes called the same BBC report "Source 1" and "Source 2".
                mapped = [aliases.get(label, label) for label in claim.get(field, [])]
                if single and mapped:
                    mapped = names
                claim[field] = list(dict.fromkeys(n for n in mapped if n in names))
            if single:
                claim["disputed_by"] = []
                claim["confidence"] = None
        db.execute("""
            UPDATE serve.compiled_stories
            SET source_count = ?, sources_used = ?, key_claims = ?,
                consensus_points = CASE WHEN ? THEN '[]' ELSE consensus_points END,
                divergence_points = CASE WHEN ? THEN '[]' ELSE divergence_points END
            WHERE story_id = ?
        """, [len(names), json.dumps(names), json.dumps(claims), single, single, story])

    # Publication dates describe the retained references, not discarded matches.
    db.execute("""
        UPDATE serve.compiled_stories c
        SET first_published = dates.first_date, last_published = dates.last_date
        FROM (
            SELECT story_id, min(published_at) first_date, max(published_at) last_date
            FROM (SELECT story_id, unnest(entry_ids::VARCHAR[]) entry_id FROM serve.compiled_stories)
            JOIN serve.story_sources USING (entry_id)
            GROUP BY story_id
        ) dates WHERE c.story_id = dates.story_id
    """)

    # The pending endpoint uses the same identities as the compiled endpoint.
    # Only update the edition copy. The full pipeline owns its Gold tables.
    pending = db.execute("""
        SELECT story_id, entry_ids FROM gold.story_matches
        WHERE story_id NOT IN (SELECT story_id FROM serve.compiled_stories)
    """).fetchall() if source_table.startswith("archive.") else []
    for story, raw_ids in pending:
        names = sorted({index[e][1] for e in json.loads(raw_ids) if e in index})
        db.execute("UPDATE gold.story_matches SET source_count = ?, sources = ? WHERE story_id = ?",
                   [len(names), json.dumps(names), story])

    for story, group, raw_ids, dissent in db.execute("""
        SELECT story_id, claim_group_id, entry_ids, sources_disputing FROM serve.story_claims
    """).fetchall():
        entries = [index[e] for e in json.loads(raw_ids or "[]") if e in index]
        if not entries:
            continue
        names = list(dict.fromkeys(name for _, name in entries))
        aliases = dict(entries)
        disputed = list(dict.fromkeys(aliases.get(n, n) for n in json.loads(dissent or "[]")))
        # Legacy numeric heuristics put every source on both sides. Retain only
        # explicit opposing publishers when another edition reuses this snapshot.
        disputed = [name for name in disputed if name in names]
        if len(disputed) == len(names):
            disputed = []
        names = [name for name in names if name not in disputed]
        verdict = "DISPUTED" if disputed else ("CONSENSUS" if len(names) > 1 else "SINGLE_SOURCE")
        db.execute("""
            UPDATE serve.story_claims SET sources_confirming = ?, confirm_count = ?,
                sources_disputing = ?, dispute_count = ?, verdict = ?
            WHERE story_id = ? AND claim_group_id = ?
        """, [json.dumps(names), len(names), json.dumps(disputed), len(disputed), verdict, story, group])
