"""
Story Claim Verification endpoints.

GET /api/story/{story_id}/claims - grouped claims with verdicts.
"""

from fastapi import APIRouter
from cachetools import TTLCache

from ..db import query
from ..models import ClaimReview, CoveragePage, ReviewPage, SourceAnalysis, StoryClaim, StoryClaimsResponse

router = APIRouter()

_claims_cache: TTLCache = TTLCache(maxsize=100, ttl=180)


def load_review(kind: str, page_id: str) -> ClaimReview | None:
    rows = query("SELECT payload FROM reader_claim_reviews WHERE page_type=? AND page_id=?", (kind, page_id))
    return ClaimReview.model_validate_json(rows[0]["payload"]) if rows else None


@router.get("/coverage", response_model=list[CoveragePage])
def list_coverage():
    """List reviewed origins without counting digests, partners or source mirrors again."""
    rows = query("""
        WITH indexed AS (
            SELECT page_type, page_id, json_extract(payload, '$.analysis') analysis
            FROM reader_claim_reviews
            WHERE json_extract_string(payload, '$.analysis.reviewed_on') IS NOT NULL
        )
        SELECT page_type, page_id, analysis, coalesce(s.compiled_title, a.title) AS title
        FROM indexed
        LEFT JOIN serve.compiled_stories s ON s.story_id=page_id
        LEFT JOIN serve.article_detail a ON a.entry_id=page_id
        WHERE page_type='story' OR (
            json_extract_string(analysis, '$.story_id') IS NULL
            AND coalesce(json_extract_string(analysis, '$.canonical_article'), page_id)=page_id
        )
        ORDER BY json_extract_string(analysis, '$.reviewed_on') DESC,
                 coalesce(s.last_published, a.published_at) DESC, page_id
        LIMIT 100
    """)
    return [CoveragePage(page_type=r["page_type"], page_id=r["page_id"], title=r["title"],
                         analysis=SourceAnalysis.model_validate_json(r["analysis"])) for r in rows]


@router.get("/reviews", response_model=list[ReviewPage])
def list_reviews():
    """Include each reviewed story once, omitting mirrors on digests and source pages."""
    rows = query("""
        SELECT page_type, page_id, payload, coalesce(s.compiled_title, a.title) AS title
        FROM reader_claim_reviews r
        LEFT JOIN serve.compiled_stories s ON s.story_id=r.page_id
        LEFT JOIN serve.article_detail a ON a.entry_id=r.page_id
        WHERE json_extract_string(payload, '$.reviewed_on') IS NOT NULL
          AND (page_type='story' OR (s.story_id IS NULL AND json_extract(payload, '$.source_story_ids') IS NULL))
        ORDER BY json_extract_string(payload, '$.reviewed_on') DESC,
                 coalesce(s.last_published, a.published_at) DESC, page_id
        LIMIT 100
    """)
    return [ReviewPage(page_type=r["page_type"], page_id=r["page_id"], title=r["title"],
                       review=ClaimReview.model_validate_json(r["payload"])) for r in rows]


@router.get("/story/{story_id}/claims", response_model=StoryClaimsResponse)
def get_story_claims(story_id: str):
    if story_id in _claims_cache:
        return _claims_cache[story_id]

    rows = query(
        """
        SELECT
            story_id,
            claim_group_id,
            claim_text,
            claim_normalized,
            verdict,
            confidence,
            confirm_count,
            dispute_count,
            sources_confirming,
            sources_disputing,
            entry_ids
        FROM serve.story_claims
        WHERE story_id = ?
        ORDER BY
            CASE verdict
                WHEN 'DISPUTED' THEN 0
                WHEN 'CONSENSUS' THEN 1
                ELSE 2
            END,
            confidence DESC,
            confirm_count DESC
        """,
        (story_id,),
    )

    items = [StoryClaim(**r) for r in rows]
    result = StoryClaimsResponse(story_id=story_id, items=items, total=len(items),
                                 claim_review=load_review("story", story_id))
    _claims_cache[story_id] = result
    return result
