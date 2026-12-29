"""Copy this file to: fyp_backend/app/routers/quiz_deadline.py
Then add to app/main.py:
    from app.routers.quiz_deadline import router as quiz_deadline_router
    app.include_router(quiz_deadline_router)
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.services.auth_service import require_user

router = APIRouter(prefix="/quizzes")


class SetDeadlineRequest(BaseModel):
    due_date: str = Field(..., description="ISO date or datetime, e.g. 2027-01-10T23:59:00Z")


class QuizDeadlineResponse(BaseModel):
    quiz_id: int
    due_date: str | None
    is_expired: bool


def _is_expired(due_date: str | None) -> bool:
    if not due_date:
        return False
    try:
        dt = datetime.fromisoformat(due_date.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return datetime.now(UTC) > dt
    except ValueError:
        return False


@router.post(
    "/{quiz_id}/deadline",
    response_model=QuizDeadlineResponse,
    dependencies=[Depends(bearer_scheme)],
)
def set_quiz_deadline(
    quiz_id: int,
    payload: SetDeadlineRequest,
    authorization: str | None = Header(default=None),
) -> QuizDeadlineResponse:
    user = require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            cur = conn.execute(
                "UPDATE quizzes SET due_date = ? WHERE id = ? AND teacher_id = ?",
                (payload.due_date.strip(), quiz_id, user.id),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="Quiz not found or not owner")
    return QuizDeadlineResponse(
        quiz_id=quiz_id,
        due_date=payload.due_date.strip(),
        is_expired=_is_expired(payload.due_date.strip()),
    )


@router.get(
    "/{quiz_id}/deadline",
    response_model=QuizDeadlineResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_quiz_deadline(
    quiz_id: int,
    authorization: str | None = Header(default=None),
) -> QuizDeadlineResponse:
    require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            row = conn.execute(
                "SELECT due_date FROM quizzes WHERE id = ?",
                (quiz_id,),
            ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Quiz not found")
    due = row["due_date"]
    return QuizDeadlineResponse(quiz_id=quiz_id, due_date=due, is_expired=_is_expired(due))
