"""Request/response schemas for teacher coding quizzes and automated reports."""

from pydantic import BaseModel, Field, field_validator


class CreateQuizRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=5_000)
    required_rules: list[str] = Field(default_factory=list, max_length=20)
    student_ids: list[int] = Field(..., min_length=1, max_length=500)
    allow_resubmit: bool = Field(default=True)


class SubmitQuizRequest(BaseModel):
    file_name: str = Field(default="solution.cpp", min_length=1, max_length=200)
    code: str = Field(..., min_length=1, max_length=200_000)

    @field_validator("code")
    @classmethod
    def code_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("code must not be blank")
        return value


class QuizSubmissionResult(BaseModel):
    id: int
    quiz_id: int
    student_id: int
    student_name: str = ""
    file_name: str
    code: str
    compiles: bool
    compile_error: str | None = None
    rules_passed: list[str] = Field(default_factory=list)
    rules_failed: list[str] = Field(default_factory=list)
    rule_details: dict[str, str] = Field(default_factory=dict)
    is_passing: bool
    attempt_count: int = 1
    submitted_at: str


class QuizSummary(BaseModel):
    id: int
    teacher_id: int
    teacher_name: str
    title: str
    description: str
    required_rules: list[str] = Field(default_factory=list)
    allow_resubmit: bool = True
    created_at: str
    assigned_count: int = 0
    submitted_count: int = 0
    my_submitted: bool = False
    my_is_passing: bool | None = None
    my_attempt_count: int = 0


class QuizListResponse(BaseModel):
    items: list[QuizSummary] = Field(default_factory=list)


class QuizDetailResponse(BaseModel):
    quiz: QuizSummary
    my_submission: QuizSubmissionResult | None = None


class QuizPendingStudent(BaseModel):
    id: int
    name: str


class QuizReportStudentRow(BaseModel):
    student_id: int
    student_name: str
    file_name: str
    code: str
    compiles: bool
    compile_error: str | None = None
    rules_passed: list[str] = Field(default_factory=list)
    rules_failed: list[str] = Field(default_factory=list)
    rule_details: dict[str, str] = Field(default_factory=dict)
    is_passing: bool
    attempt_count: int
    submitted_at: str
    duplicate_matches: list[str] = Field(default_factory=list)


class QuizReportResponse(BaseModel):
    quiz_id: int
    title: str
    required_rules: list[str] = Field(default_factory=list)
    assigned_count: int = 0
    submitted_count: int = 0
    pending_count: int = 0
    compiled_count: int = 0
    compile_error_count: int = 0
    rules_passed_count: int = 0
    passing_count: int = 0
    duplicate_count: int = 0
    submissions: list[QuizReportStudentRow] = Field(default_factory=list)
    pending_students: list[QuizPendingStudent] = Field(default_factory=list)


class QuizSubmissionAttempt(BaseModel):
    attempt_number: int
    file_name: str
    code: str
    compiles: bool
    compile_error: str | None = None
    rules_passed: list[str] = Field(default_factory=list)
    rules_failed: list[str] = Field(default_factory=list)
    is_passing: bool
    submitted_at: str


class QuizSubmissionHistoryResponse(BaseModel):
    quiz_id: int
    student_id: int
    student_name: str = ""
    attempts: list[QuizSubmissionAttempt] = Field(default_factory=list)
