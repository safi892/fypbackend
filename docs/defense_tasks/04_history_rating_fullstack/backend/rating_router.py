"""Copy this file to: fyp_backend/app/routers/rating.py
Then add to app/main.py:
    from app.routers.rating import router as rating_router
    app.include_router(rating_router)
"""

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.services.auth_service import require_user

router = APIRouter()


class UpdateRatingRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)


class RatingResponse(BaseModel):
    entry_id: int
    rating: int
    message: str


@router.post(
    "/analyze/history/{entry_id}/rating",
    response_model=RatingResponse,
    dependencies=[Depends(bearer_scheme)],
)
def rate_history_entry(
    entry_id: int,
    payload: UpdateRatingRequest,
    authorization: str | None = Header(default=None),
) -> RatingResponse:
    user = require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            cur = conn.execute(
                "UPDATE analysis_history SET rating = ? WHERE id = ? AND user_id = ?",
                (payload.rating, entry_id, user.id),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="History entry not found")
    return RatingResponse(entry_id=entry_id, rating=payload.rating, message="Rating saved")


@router.get(
    "/analyze/history/{entry_id}/rating",
    response_model=RatingResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_history_rating(
    entry_id: int,
    authorization: str | None = Header(default=None),
) -> RatingResponse:
    user = require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            row = conn.execute(
                "SELECT rating FROM analysis_history WHERE id = ? AND user_id = ?",
                (entry_id, user.id),
            ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="History entry not found")
    return RatingResponse(entry_id=entry_id, rating=int(row["rating"] or 0), message="ok")
