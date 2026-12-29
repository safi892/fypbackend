"""Copy this file to: fyp_backend/app/routers/stats.py
Then add to app/main.py:
    from app.routers.stats import router as stats_router
    app.include_router(stats_router)
"""

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.services.auth_service import require_user

router = APIRouter(prefix="/stats")


class StatsSummaryResponse(BaseModel):
    analyses: int
    optimizations: int
    shares_sent: int
    shares_received: int


@router.get(
    "/summary",
    response_model=StatsSummaryResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_stats_summary(
    authorization: str | None = Header(default=None),
) -> StatsSummaryResponse:
    user = require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            u = conn.execute(
                "SELECT analyze_count, optimize_count FROM users WHERE id = ?",
                (user.id,),
            ).fetchone()
            sent = conn.execute(
                "SELECT COUNT(*) AS cnt FROM code_shares WHERE sender_id = ? AND deleted_by_sender = 0",
                (user.id,),
            ).fetchone()
            received = conn.execute(
                "SELECT COUNT(*) AS cnt FROM code_shares WHERE recipient_id = ? AND deleted_by_recipient = 0",
                (user.id,),
            ).fetchone()

    return StatsSummaryResponse(
        analyses=int(u["analyze_count"]) if u else 0,
        optimizations=int(u["optimize_count"]) if u else 0,
        shares_sent=int(sent["cnt"]) if sent else 0,
        shares_received=int(received["cnt"]) if received else 0,
    )
