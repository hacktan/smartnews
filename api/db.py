"""
DuckDB connection for SmartNews API.
Connects read-only to smartnews.duckdb.
DB_PATH must be set and the file must exist before starting the server.
"""
import logging
import os
from threading import RLock
from typing import Any

import duckdb

logger = logging.getLogger(__name__)

DB_PATH = os.getenv("DB_PATH", "smartnews.duckdb")

_connection: duckdb.DuckDBPyConnection | None = None
_lock = RLock()


def _prepare_views(con: duckdb.DuckDBPyConnection) -> None:
    """Read both the upgraded projection and older card-only snapshots."""
    available = {r[0] for r in con.execute("""
        SELECT table_schema || '.' || table_name FROM information_schema.tables
    """).fetchall()}
    if "serve.claim_reviews" in available:
        con.execute("CREATE TEMP VIEW reader_claim_reviews AS SELECT * FROM serve.claim_reviews")
    else:
        con.execute("""
            CREATE TEMP VIEW reader_claim_reviews AS
            SELECT NULL::VARCHAR page_type, NULL::VARCHAR page_id, NULL::VARCHAR payload WHERE FALSE
        """)
    if "serve.story_sources" in available:
        con.execute("CREATE TEMP VIEW reader_sources AS SELECT * FROM serve.story_sources")
    else:
        logger.warning("Legacy snapshot without a publisher index. Rebuild for complete attribution.")
        table = "gold.news_articles" if "gold.news_articles" in available else "serve.article_cards"
        name = "feed_source" if table == "gold.news_articles" else "source_name"
        con.execute(f"""
            CREATE TEMP VIEW reader_sources AS
            SELECT entry_id, title, {name} AS source_name, link, published_at, category, link AS link_key
            FROM {table} a
            WHERE NOT EXISTS (SELECT 1 FROM serve.compiled_stories s WHERE s.story_id = a.entry_id)
              AND regexp_matches(link, '^https?://')
        """)
    con.execute("""
        CREATE TEMP VIEW reader_digests AS
        SELECT s.story_id, s.entry_ids, c.publish_date
        FROM serve.compiled_stories s JOIN serve.article_cards c ON c.entry_id = s.story_id
    """)
    # The snapshot is immutable for the life of this connection. Parse badges once.
    con.execute("""
        CREATE TEMP TABLE reader_review_counts AS
        SELECT page_type, page_id, json_array_length(payload, '$.claims') AS reviewed_claims,
               list_contains(json_extract_string(payload, '$.claims[*].coverage'), 'conflict') AS reports_conflict
        FROM reader_claim_reviews
        WHERE json_extract_string(payload, '$.reviewed_on') IS NOT NULL
    """)
    for table in ("article_cards", "article_detail", "category_feeds"):
        con.execute(f"""
            CREATE TEMP VIEW reader_{table} AS
            SELECT a.*, c.reviewed_claims,
                   EXISTS (SELECT 1 FROM reader_digests d WHERE d.story_id = a.entry_id) AS is_digest
            FROM serve.{table} a LEFT JOIN reader_review_counts c
              ON c.page_type='article' AND c.page_id=a.entry_id
        """)


def get_connection() -> duckdb.DuckDBPyConnection:
    global _connection
    if _connection is None:
        con = duckdb.connect(DB_PATH, read_only=True)
        try:
            _prepare_views(con)
        except Exception:
            con.close()
            raise
        _connection = con
        logger.info("DuckDB connection opened: %s", DB_PATH)
    return _connection


def close_connection() -> None:
    global _connection
    if _connection is not None:
        _connection.close()
        _connection = None
        logger.info("DuckDB connection closed.")


def _run_query(sql: str, params: tuple) -> list[dict[str, Any]]:
    con = get_connection()
    result = con.execute(sql, list(params))
    if result.description is None:
        return []
    columns = [col[0] for col in result.description]
    return [dict(zip(columns, row)) for row in result.fetchall()]


def query(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    """Execute a SELECT query and return results as list of dicts."""
    # DuckDB execute and fetch share cursor state. Keep retries inside the same lock.
    with _lock:
        try:
            return _run_query(sql, params)
        except duckdb.ConnectionException as err:
            logger.warning("Connection failed (%s), reconnecting once...", err)
            close_connection()
            return _run_query(sql, params)


def execute(sql: str, params: tuple = ()) -> None:
    """Execute a write statement. (API is read-only - this is a no-op guard.)"""
    raise RuntimeError("API is read-only. Use pipeline scripts to write data.")
