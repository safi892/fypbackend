"""``/quizzes`` endpoints — teacher coding quizzes, submissions, and reports."""

from fastapi import APIRouter, Depends, Header

from app.core.security import bearer_scheme
from app.schemas.quiz import (
    CreateQuizRequest,
    QuizDetailResponse,
    QuizListResponse,
    QuizReportResponse,
    QuizSubmissionHistoryResponse,
    QuizSubmissionResult,
    QuizSummary,
    SubmitQuizRequest,
)
from app.services.auth_service import require_user
from app.services.quiz_service import (
    create_quiz,
    get_quiz_detail,
    get_quiz_report,
    get_student_submission_history,
    list_assigned_quizzes,
    list_created_quizzes,
    submit_solution,
)

router = APIRouter(prefix="/quizzes")


@router.post(
    "",
    response_model=QuizSummary,
    dependencies=[Depends(bearer_scheme)],
)
def post_quiz(
    payload: CreateQuizRequest,
    authorization: str | None = Header(default=None),
) -> QuizSummary:
    user = require_user(authorization)
    return create_quiz(user, payload)


@router.get(
    "/created",
    response_model=QuizListResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_created_quizzes(
    authorization: str | None = Header(default=None),
) -> QuizListResponse:
    user = require_user(authorization)
    return QuizListResponse(items=list_created_quizzes(user.id))


@router.get(
    "/assigned",
    response_model=QuizListResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_assigned_quizzes(
    authorization: str | None = Header(default=None),
) -> QuizListResponse:
    user = require_user(authorization)
    return QuizListResponse(items=list_assigned_quizzes(user.id))


@router.get(
    "/{quiz_id}",
    response_model=QuizDetailResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_quiz(
    quiz_id: int,
    authorization: str | None = Header(default=None),
) -> QuizDetailResponse:
    user = require_user(authorization)
    return get_quiz_detail(user.id, quiz_id)


@router.post(
    "/{quiz_id}/submit",
    response_model=QuizSubmissionResult,
    dependencies=[Depends(bearer_scheme)],
)
def post_quiz_submission(
    quiz_id: int,
    payload: SubmitQuizRequest,
    authorization: str | None = Header(default=None),
) -> QuizSubmissionResult:
    user = require_user(authorization)
    return submit_solution(user, quiz_id, payload)


@router.get(
    "/{quiz_id}/report",
    response_model=QuizReportResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_report(
    quiz_id: int,
    authorization: str | None = Header(default=None),
) -> QuizReportResponse:
    user = require_user(authorization)
    return get_quiz_report(user.id, quiz_id)


@router.get(
    "/{quiz_id}/report/{student_id}/history",
    response_model=QuizSubmissionHistoryResponse,
    dependencies=[Depends(bearer_scheme)],
)
def get_student_history(
    quiz_id: int,
    student_id: int,
    authorization: str | None = Header(default=None),
) -> QuizSubmissionHistoryResponse:
    user = require_user(authorization)
    return get_student_submission_history(user.id, quiz_id, student_id)
