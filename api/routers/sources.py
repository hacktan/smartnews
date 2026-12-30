"""
GET /api/sources/leaderboard

Aggregates stats per source from serve.article_cards.
"""
import logging
from fastapi import APIRouter
from typing import List

from ..db import query
from ..models import SourceLeaderboardItem, SourceLeaderboardResponse

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/sources/leaderboard", response_model=SourceLeaderboardResponse)
def get_source_leaderboard():
    """Compare external publishers with at least two distinct scored articles."""
    sql = """
        WITH scored AS (
            SELECT s.source_name, c.credibility_score, c.hype_score, c.importance_score
            FROM serve.article_cards c JOIN reader_sources s USING (entry_id)
            WHERE c.credibility_score IS NOT NULL AND s.source_name IS NOT NULL
            QUALIFY row_number() OVER (
                PARTITION BY s.link_key ORDER BY c.published_at DESC, c.entry_id
            ) = 1
        )
        SELECT source_name, count(*) AS article_count,
               round(avg(credibility_score), 3) AS avg_credibility,
               round(avg(hype_score), 3) AS avg_hype,
               round(avg(importance_score), 3) AS avg_importance
        FROM scored
        GROUP BY source_name
        HAVING count(*) > 1
        ORDER BY avg_credibility DESC, article_count DESC, source_name
        LIMIT 50
    """
    rows = query(sql)
    return SourceLeaderboardResponse(
        sources=[SourceLeaderboardItem(**r) for r in rows]
    )
