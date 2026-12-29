"""Copy this file to: fyp_backend/app/routers/share_comments.py
Then add to app/main.py:
    from app.routers.share_comments import router as share_comments_router
    app.include_router(share_comments_router)
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.services.auth_service import require_user

router = APIRouter(prefix="/shares")


class CreateShareCommentRequest(BaseModel):
    body: str = Field(..., min_length=1, max_length=2000)


class ShareCommentItem(BaseModel):
    id: int
    share_id: int
    user_id: int
    author_name: str
    body: str
    created_at: str


class ShareCommentListResponse(BaseModel):
    share_id: int
    comments: list[ShareCommentItem]


def _ensure_participant(conn, share_id: int, user_id: int) -> None:
    row = conn.execute(
        "SELECT sender_id, recipient_id FROM code_shares WHERE id = ?",
        (share_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Share not found")
    if int(row["sender_id"]) != user_id and int(row["recipient_id"]) != user_id:
        raise HTTPException(status_code=403, detail="Not allowed to access this share")


@router.get(
    "/{share_id}/comments",
    response_model=ShareCommentListResponse,
    dependencies=[Depends(bearer_scheme)],
)
def list_share_comments(
    share_id: int,
    authorization: str | None = Header(default=None),
) -> ShareCommentListResponse:
    user = require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            _ensure_participant(conn, share_id, user.id)
            rows = conn.execute(
                """
                SELECT c.id, c.share_id, c.user_id, u.name AS author_name, c.body, c.created_at
                FROM share_comments c
                JOIN users u ON u.id = c.user_id
                WHERE c.share_id = ?
                ORDER BY c.id ASC
                """,
                (share_id,),
            ).fetchall()

    return ShareCommentListResponse(
        share_id=share_id,
        comments=[
            ShareCommentItem(
                id=int(r["id"]),
                share_id=int(r["share_id"]),
                user_id=int(r["user_id"]),
                author_name=r["author_name"],
                body=r["body"],
                created_at=r["created_at"],
            )
            for r in rows
        ],
    )


@router.post(
    "/{share_id}/comments",
    response_model=ShareCommentItem,
    dependencies=[Depends(bearer_scheme)],
)
def add_share_comment(
    share_id: int,
    payload: CreateShareCommentRequest,
    authorization: str | None = Header(default=None),
) -> ShareCommentItem:
    user = require_user(authorization)
    now = datetime.now(UTC).isoformat()
    text = payload.body.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Comment cannot be blank")

    with get_db_lock():
        with get_db_connection() as conn:
            _ensure_participant(conn, share_id, user.id)
            cur = conn.execute(
                """
                INSERT INTO share_comments (share_id, user_id, body, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (share_id, user.id, text, now),
            )
            conn.commit()
            comment_id = int(cur.lastrowid) if cur.lastrowid else 0

    return ShareCommentItem(
        id=comment_id,
        share_id=share_id,
        user_id=user.id,
        author_name=user.name,
        body=text,
        created_at=now,
    )
