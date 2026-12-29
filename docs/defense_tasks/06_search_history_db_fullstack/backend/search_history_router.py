"""Copy this file to: fyp_backend/app/routers/search_history.py
Then add to app/main.py:
    from app.routers.search_history import router as search_history_router
    app.include_router(search_history_router)
"""

from fastapi import APIRouter, Depends, Header, Query

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.schemas.history import HistoryEntry, HistoryListResponse
from app.services.auth_service import require_user

router = APIRouter()


@router.get(
    "/analyze/history/search",
    response_model=HistoryListResponse,
    dependencies=[Depends(bearer_scheme)],
)
def search_history(
    q: str = Query(..., min_length=1, max_length=200),
    limit: int = Query(default=20, ge=1, le=100),
    authorization: str | None = Header(default=None),
) -> HistoryListResponse:
    user = require_user(authorization)
    pattern = f"%{q.strip()}%"
    with get_db_lock():
        with get_db_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, input_code, commented_code, explanation, source, created_at,
                       optimized_code, optimization_verified, speedup, optimization_note
                FROM analysis_history
                WHERE user_id = ?
                  AND (input_code LIKE ? OR explanation LIKE ? OR commented_code LIKE ?)
                ORDER BY id DESC
                LIMIT ?
                """,
                (user.id, pattern, pattern, pattern, limit),
            ).fetchall()

    items = [
        HistoryEntry(
            id=int(r["id"]),
            input_code=r["input_code"],
            commented_code=r["commented_code"],
            explanation=r["explanation"],
            source=r["source"],
            created_at=r["created_at"],
            optimized_code=r["optimized_code"],
            optimization_verified=(
                bool(r["optimization_verified"])
                if r["optimization_verified"] is not None
                else None
            ),
            speedup=float(r["speedup"]) if r["speedup"] is not None else None,
            optimization_note=r["optimization_note"],
        )
        for r in rows
    ]
    return HistoryListResponse(items=items, total=len(items), limit=limit, offset=0)
