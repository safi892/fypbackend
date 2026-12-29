"""Copy this file to: fyp_backend/app/routers/history_tags.py
Then add to app/main.py:
    from app.routers.history_tags import router as history_tags_router
    app.include_router(history_tags_router)
"""

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.schemas.history import HistoryEntry, HistoryListResponse
from app.services.auth_service import require_user

router = APIRouter()


class SetTagRequest(BaseModel):
    tag: str = Field(..., min_length=1, max_length=40)


@router.post("/analyze/history/{entry_id}/tag", dependencies=[Depends(bearer_scheme)])
def set_history_tag(
    entry_id: int,
    payload: SetTagRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, str | int]:
    user = require_user(authorization)
    tag = payload.tag.strip()
    with get_db_lock():
        with get_db_connection() as conn:
            cur = conn.execute(
                "UPDATE analysis_history SET tag = ? WHERE id = ? AND user_id = ?",
                (tag, entry_id, user.id),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="History entry not found")
    return {"entry_id": entry_id, "tag": tag, "message": "Tag saved"}


@router.get(
    "/analyze/history/by-tag",
    response_model=HistoryListResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_history_by_tag(
    tag: str = Query(..., min_length=1, max_length=40),
    authorization: str | None = Header(default=None),
) -> HistoryListResponse:
    user = require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, input_code, commented_code, explanation, source, created_at,
                       optimized_code, optimization_verified, speedup, optimization_note
                FROM analysis_history
                WHERE user_id = ? AND LOWER(tag) = LOWER(?)
                ORDER BY id DESC
                """,
                (user.id, tag.strip()),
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
    return HistoryListResponse(items=items, total=len(items), limit=len(items), offset=0)
