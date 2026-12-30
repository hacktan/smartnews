"""
Compiled Stories endpoints — provenance and source links.

GET /api/stories           — list all compiled stories (newest first)
GET /api/story/{story_id}  — full detail: body, key claims, source articles
"""
import json
import logging
from fastapi import APIRouter, HTTPException
from cachetools import TTLCache

from ..db import query
from .claims import load_review
from ..models import ArticleCard, CompiledStory, CompiledStoryDetail, CompiledStoriesResponse

router = APIRouter()
logger = logging.getLogger(__name__)

_list_cache: TTLCache = TTLCache(maxsize=1, ttl=300)
_detail_cache: TTLCache = TTLCache(maxsize=50, ttl=300)


# A reviewed correction may be shorter than the cutoff for unreviewed drafts.
PUBLISHED_BODY = """
    AND (length(compiled_body) >= 300 OR (
        length(trim(compiled_body)) > 0 AND reviewed_claims > 0
    ))
"""


def _is_pending_placeholder(summary: str | None, body: str | None) -> bool:
    s = (summary or "").strip().lower()
    b = (body or "").strip().lower()
    return (
        s.startswith("ai synthesis pending")
        or s.startswith("ai full synthesis is pending")
        or b.startswith("this story has been matched across multiple sources")
    )


def _load_sources(raw: str | None) -> list[ArticleCard]:
    if not raw:
        return []
    ids = json.loads(raw) if raw.lstrip().startswith("[") else raw.split(",")
    rows = query("""
        SELECT s.entry_id, s.title, s.source_name, s.published_at, s.category, s.link,
               a.summary_snippet, a.hype_score, a.credibility_score, a.importance_score,
               CAST(s.published_at::DATE AS VARCHAR) AS publish_date, a.image_url
        FROM reader_sources s LEFT JOIN serve.article_cards a USING (entry_id)
        WHERE s.entry_id IN (SELECT unnest(?::VARCHAR[]))
        QUALIFY row_number() OVER (
            PARTITION BY s.link_key ORDER BY a.entry_id IS NULL, s.published_at DESC, s.entry_id
        ) = 1
        ORDER BY s.published_at DESC, s.entry_id
    """, ([e.strip() for e in ids if e.strip()],))
    return [ArticleCard(**row) for row in rows]


@router.get("/stories", response_model=CompiledStoriesResponse)
def list_compiled_stories(limit: int = 20, include_pending: bool = False):
    """Return compiled stories, newest first."""
    cache_key = f"list_{limit}:{include_pending}"
    if cache_key in _list_cache:
        return _list_cache[cache_key]

    safe_limit = max(1, min(limit, 50))

    body_filter = "" if include_pending else PUBLISHED_BODY
    rows = query(
        f"""
        SELECT
            story_id,
            reviewed_claims,
            reports_conflict,
            compiled_title,
            compiled_summary,
            source_count,
            sources_used,
            category,
            first_published,
            last_published,
            compiled_at,
            entry_ids
        FROM serve.compiled_stories
        LEFT JOIN reader_review_counts c ON c.page_type='story' AND c.page_id=story_id
        WHERE compiled_title IS NOT NULL
          {body_filter}
        ORDER BY last_published DESC, story_id
        LIMIT {safe_limit}
        """
    )

    items = [
        CompiledStory(**r)
        for r in rows
        if include_pending or not _is_pending_placeholder(r.get("compiled_summary"), None)
    ]

    # Optional fallback: expose pending multi-source matches only when explicitly requested.
    if include_pending and len(items) < safe_limit:
        fallback_rows = query(
            f"""
            SELECT
                sm.story_id,
                sm.canonical_title,
                sm.source_count,
                sm.sources,
                sm.category,
                sm.first_published,
                sm.last_published,
                sm.entry_ids,
                sm.matched_at
            FROM gold.story_matches sm
            LEFT JOIN serve.compiled_stories cs ON cs.story_id = sm.story_id
            WHERE cs.story_id IS NULL
              AND sm.source_count >= 2
            ORDER BY sm.last_published DESC
            LIMIT {safe_limit - len(items)}
            """
        )

        for r in fallback_rows:
            items.append(
                CompiledStory(
                    story_id=r["story_id"],
                    compiled_title=r.get("canonical_title") or "Emerging multi-source story",
                    compiled_summary="AI full synthesis is pending; open to compare source coverage now.",
                    source_count=r.get("source_count"),
                    sources_used=r.get("sources"),
                    category=r.get("category"),
                    first_published=r.get("first_published"),
                    last_published=r.get("last_published"),
                    compiled_at=r.get("matched_at"),
                    entry_ids=r.get("entry_ids"),
                )
            )

    result = CompiledStoriesResponse(items=items, total=len(items))
    _list_cache[cache_key] = result
    return result


@router.get("/story/{story_id}", response_model=CompiledStoryDetail)
def get_compiled_story(story_id: str, include_pending: bool = False):
    """Return full compiled story detail including body, claims, and source articles."""
    cache_key = f"{story_id}:{include_pending}"
    if cache_key in _detail_cache:
        return _detail_cache[cache_key]

    detail_body_filter = "" if include_pending else PUBLISHED_BODY

    rows = query(
        f"""
        SELECT
            story_id,
            reviewed_claims,
            reports_conflict,
            compiled_title,
            compiled_summary,
            compiled_body,
            source_count,
            sources_used,
            category,
            first_published,
            last_published,
            compiled_at,
            entry_ids,
            key_claims,
            consensus_points,
            divergence_points
        FROM serve.compiled_stories
        LEFT JOIN reader_review_counts c ON c.page_type='story' AND c.page_id=story_id
        WHERE story_id = ?
                    {detail_body_filter}
        LIMIT 1
                """,
        params=(story_id,),
    )

    if not rows and not include_pending:
        raise HTTPException(status_code=404, detail="Compiled story not found.")

    if not rows:
        fallback = query(
            """
            SELECT
                story_id,
                canonical_title,
                source_count,
                sources,
                category,
                first_published,
                last_published,
                entry_ids,
                matched_at
            FROM gold.story_matches
            WHERE story_id = ?
              AND source_count >= 2
            LIMIT 1
            """,
            params=(story_id,),
        )

        if not fallback:
            raise HTTPException(status_code=404, detail="Compiled story not found.")

        f = fallback[0]
        detail = CompiledStoryDetail(
            story_id=f["story_id"],
            compiled_title=f.get("canonical_title") or "Emerging multi-source story",
            compiled_summary="AI full synthesis is pending; this view lists source coverage and key article snippets.",
            compiled_body="",
            source_count=f.get("source_count"),
            sources_used=f.get("sources"),
            category=f.get("category"),
            first_published=f.get("first_published"),
            last_published=f.get("last_published"),
            compiled_at=f.get("matched_at"),
            entry_ids=f.get("entry_ids"),
            key_claims="[]",
            consensus_points="[]",
            divergence_points="[]",
            source_articles=[],
        )

        detail.source_articles = _load_sources(detail.entry_ids)
        detail.compiled_body = (
            "This story has been matched across multiple sources, but full AI synthesis is not available yet.\n\n"
            + "\n".join(f"- {c.title} ({c.source_name})" for c in detail.source_articles[:6])
        )

        _detail_cache[cache_key] = detail
        return detail

    row = rows[0]
    if not include_pending and _is_pending_placeholder(row.get("compiled_summary"), row.get("compiled_body")):
        raise HTTPException(status_code=404, detail="Compiled story not found.")

    detail = CompiledStoryDetail(**row, claim_review=load_review("story", story_id))

    detail.source_articles = _load_sources(detail.entry_ids)
    _detail_cache[cache_key] = detail
    return detail
