"""Copy this file to: fyp_backend/app/routers/share_likes.py
Then add to app/main.py:
    from app.routers.share_likes import router as share_likes_router
    app.include_router(share_likes_router)
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.services.auth_service import require_user

router = APIRouter(prefix="/shares")


class ShareLikeResponse(BaseModel):
    share_id: int
    liked: bool
    likes: int


@router.get(
    "/{share_id}/like",
    response_model=ShareLikeResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_share_like(
    share_id: int,
    authorization: str | None = Header(default=None),
) -> ShareLikeResponse:
    user = require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            existing = conn.execute(
                "SELECT 1 FROM share_likes WHERE share_id = ? AND user_id = ?",
                (share_id, user.id),
            ).fetchone()
            count_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM share_likes WHERE share_id = ?",
                (share_id,),
            ).fetchone()
    return ShareLikeResponse(
        share_id=share_id,
        liked=existing is not None,
        likes=int(count_row["cnt"]) if count_row else 0,
    )


@router.post(
    "/{share_id}/like",
    response_model=ShareLikeResponse,
    dependencies=[Depends(bearer_scheme)],
)
def toggle_share_like(
    share_id: int,
    authorization: str | None = Header(default=None),
) -> ShareLikeResponse:
    user = require_user(authorization)
    now = datetime.now(UTC).isoformat()
    with get_db_lock():
        with get_db_connection() as conn:
            existing = conn.execute(
                "SELECT 1 FROM share_likes WHERE share_id = ? AND user_id = ?",
                (share_id, user.id),
            ).fetchone()
            if existing:
                conn.execute(
                    "DELETE FROM share_likes WHERE share_id = ? AND user_id = ?",
                    (share_id, user.id),
                )
                liked = False
            else:
                conn.execute(
                    "INSERT INTO share_likes (share_id, user_id, created_at) VALUES (?, ?, ?)",
                    (share_id, user.id, now),
                )
                liked = True
            conn.commit()
            count_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM share_likes WHERE share_id = ?",
                (share_id,),
            ).fetchone()
    return ShareLikeResponse(
        share_id=share_id,
        liked=liked,
        likes=int(count_row["cnt"]) if count_row else 0,
    )
