"""
Media literacy insights endpoints — Layer 6C.

GET /api/insights/blind-spots   — entities/articles covered by only one source
"""
import logging
from fastapi import APIRouter
from cachetools import TTLCache

from ..db import query
from ..models import BlindSpotItem, BlindSpotsResponse

router = APIRouter()
logger = logging.getLogger(__name__)

_cache: TTLCache = TTLCache(maxsize=50, ttl=300)


@router.get("/insights/blind-spots", response_model=BlindSpotsResponse)
def get_blind_spots(limit: int = 12):
    """Show at most one card per URL for entities covered by one publisher."""
    limit = max(1, min(50, limit))
    if limit in _cache:
        return _cache[limit]

    rows = query("""
        WITH mentions AS (
            SELECT ei.* EXCLUDE (source_name), s.source_name, s.link_key
            FROM serve.entity_index ei JOIN reader_sources s USING (entry_id)
            WHERE ei.published_at >= now() - INTERVAL 7 DAYS
              AND ei.entity_type IN ('PERSON', 'ORG', 'PLACE', 'EVENT')
        )
        SELECT * EXCLUDE (link_key, updated_at)
        FROM mentions
        JOIN (SELECT entity_name, entity_type FROM mentions
              GROUP BY entity_name, entity_type HAVING count(DISTINCT source_name) = 1)
        USING (entity_name, entity_type)
        WHERE importance_score > 0.45
        QUALIFY row_number() OVER (
            PARTITION BY link_key ORDER BY importance_score DESC, published_at DESC, entry_id, entity_name
        ) = 1
        ORDER BY importance_score DESC, published_at DESC, entry_id
        LIMIT ?
    """, (limit,))
    result = BlindSpotsResponse(items=[BlindSpotItem(**r) for r in rows])
    _cache[limit] = result
    return result
