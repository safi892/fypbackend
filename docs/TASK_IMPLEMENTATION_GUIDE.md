# Step-by-Step Implementation Guide: Teacher Feedback on Quiz Submissions

> **Task practiced:** Add **Teacher Feedback / Remark** (`teacher_comment` + `reviewed_at`) to Quiz submissions — touching **Database + Backend (Schema, Service, Router) + Tests + Frontend (Android)**.
>
> Every section below contains the **full, complete updated block / class / function** ready to copy-paste and replace.

---

## Overview of Files to Change

| Layer | File | What to Replace / Add |
| --- | --- | --- |
| **1. Database** | `app/core/database.py` | Replace `quiz_submissions` `CREATE TABLE` block (lines **219–240**) |
| **2. Schema** | `app/schemas/quiz.py` | Replace `QuizSubmissionResult` (lines **26–40**), `QuizReportStudentRow` (lines **73–86**), add `TeacherFeedbackRequest` at bottom (after line **121**) |
| **3. Service** | `app/services/quiz_service.py` | Replace imports (lines **13–24**), `_build_submission` (lines **70–86**), `get_quiz_report` (lines **385–488**), add `save_teacher_comment` at bottom (after line **550**) |
| **4. Router** | `app/routers/quiz.py` | Replace the entire file (lines **1–118**) |
| **5. Tests** | `tests/test_quiz.py` | Add `test_teacher_comment_on_submission` at bottom (after line **208**) |
| **6. Frontend** | Android (`codeReviewer`) | Update `QuizModels.kt`, `CodeApiService.kt`, `QuizRepository.kt`, `QuizReportScreen.kt`, `QuizSubmitScreen.kt` |

---

## Step 1 — Database Layer

**File:** [app/core/database.py](file:///Volumes/Data/saffi/fyp_backend/app/core/database.py)  
**Replace:** Lines **219–240** with the complete block below:

```python
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS quiz_submissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    quiz_id INTEGER NOT NULL,
                    student_id INTEGER NOT NULL,
                    file_name TEXT NOT NULL DEFAULT 'solution.cpp',
                    code TEXT NOT NULL,
                    compiles INTEGER NOT NULL,
                    compile_error TEXT,
                    rules_passed_json TEXT NOT NULL DEFAULT '[]',
                    rules_failed_json TEXT NOT NULL DEFAULT '[]',
                    rule_details_json TEXT NOT NULL DEFAULT '{}',
                    is_passing INTEGER NOT NULL,
                    attempt_count INTEGER NOT NULL DEFAULT 1,
                    submitted_at TEXT NOT NULL,
                    teacher_comment TEXT,
                    reviewed_at TEXT,
                    UNIQUE (quiz_id, student_id),
                    FOREIGN KEY (quiz_id) REFERENCES quizzes (id) ON DELETE CASCADE,
                    FOREIGN KEY (student_id) REFERENCES users (id) ON DELETE CASCADE
                )
                """
            )
            # Idempotent migration for existing app.db files
            quiz_sub_cols = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(quiz_submissions)").fetchall()
            }
            if "teacher_comment" not in quiz_sub_cols:
                connection.execute("ALTER TABLE quiz_submissions ADD COLUMN teacher_comment TEXT")
            if "reviewed_at" not in quiz_sub_cols:
                connection.execute("ALTER TABLE quiz_submissions ADD COLUMN reviewed_at TEXT")
```

---

## Step 2 — Request / Response Schemas

**File:** [app/schemas/quiz.py](file:///Volumes/Data/saffi/fyp_backend/app/schemas/quiz.py)

### 2A. Replace `QuizSubmissionResult` (lines **26–40**)

```python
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
    teacher_comment: str | None = None
    reviewed_at: str | None = None
```

### 2B. Replace `QuizReportStudentRow` (lines **73–86**)

```python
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
    teacher_comment: str | None = None
    reviewed_at: str | None = None
```

### 2C. Add `TeacherFeedbackRequest` at the bottom (after line **121**)

```python


class TeacherFeedbackRequest(BaseModel):
    comment: str = Field(..., min_length=1, max_length=2_000)

    @field_validator("comment")
    @classmethod
    def comment_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("comment must not be blank")
        return stripped
```

---

## Step 3 — Service Layer (Business Logic & SQL)

**File:** [app/services/quiz_service.py](file:///Volumes/Data/saffi/fyp_backend/app/services/quiz_service.py)

### 3A. Replace the `app.schemas.quiz` import block (lines **13–24**)

```python
from app.schemas.quiz import (
    CreateQuizRequest,
    QuizDetailResponse,
    QuizPendingStudent,
    QuizReportResponse,
    QuizReportStudentRow,
    QuizSubmissionAttempt,
    QuizSubmissionHistoryResponse,
    QuizSubmissionResult,
    QuizSummary,
    SubmitQuizRequest,
    TeacherFeedbackRequest,
)
```

### 3B. Replace `_build_submission` (lines **70–86**)

```python
def _build_submission(row) -> QuizSubmissionResult:
    return QuizSubmissionResult(
        id=int(row["id"]),
        quiz_id=int(row["quiz_id"]),
        student_id=int(row["student_id"]),
        student_name=row["student_name"] if "student_name" in row.keys() else "",
        file_name=row["file_name"],
        code=row["code"],
        compiles=bool(row["compiles"]),
        compile_error=row["compile_error"],
        rules_passed=_parse_json_list(row["rules_passed_json"]),
        rules_failed=_parse_json_list(row["rules_failed_json"]),
        rule_details=_parse_json_dict(row["rule_details_json"]),
        is_passing=bool(row["is_passing"]),
        attempt_count=int(row["attempt_count"] or 1),
        submitted_at=row["submitted_at"],
        teacher_comment=row["teacher_comment"] if "teacher_comment" in row.keys() else None,
        reviewed_at=row["reviewed_at"] if "reviewed_at" in row.keys() else None,
    )
```

### 3C. Replace `get_quiz_report` (lines **385–488**)

```python
def get_quiz_report(teacher_id: int, quiz_id: int) -> QuizReportResponse:
    with get_db_lock():
        with get_db_connection() as connection:
            quiz_row = connection.execute(
                "SELECT id, title, required_rules_json FROM quizzes WHERE id = ? AND teacher_id = ?",
                (quiz_id, teacher_id),
            ).fetchone()
            if quiz_row is None:
                raise HTTPException(status_code=404, detail="Quiz not found")

            assigned_rows = connection.execute(
                """
                SELECT u.id, u.name
                FROM quiz_assignments qa
                JOIN users u ON u.id = qa.student_id
                WHERE qa.quiz_id = ?
                ORDER BY u.name ASC
                """,
                (quiz_id,),
            ).fetchall()

            sub_rows = connection.execute(
                """
                SELECT qs.*, u.name AS student_name
                FROM quiz_submissions qs
                JOIN users u ON u.id = qs.student_id
                WHERE qs.quiz_id = ?
                ORDER BY qs.submitted_at DESC
                """,
                (quiz_id,),
            ).fetchall()

    dup_map = _find_duplicate_matches(sub_rows)
    submitted_ids = {int(r["student_id"]) for r in sub_rows}
    pending = [
        QuizPendingStudent(id=int(r["id"]), name=r["name"])
        for r in assigned_rows
        if int(r["id"]) not in submitted_ids
    ]

    report_rows: list[QuizReportStudentRow] = []
    compiled_count = 0
    compile_error_count = 0
    rules_passed_count = 0
    passing_count = 0
    duplicate_count = 0

    for row in sub_rows:
        sid = int(row["student_id"])
        compiles = bool(row["compiles"])
        rules_passed = _parse_json_list(row["rules_passed_json"])
        rules_failed = _parse_json_list(row["rules_failed_json"])
        rule_details = _parse_json_dict(row["rule_details_json"])
        is_passing = bool(row["is_passing"])
        dups = dup_map.get(sid, [])

        if compiles:
            compiled_count += 1
        else:
            compile_error_count += 1
        if len(rules_failed) == 0:
            rules_passed_count += 1
        if is_passing:
            passing_count += 1
        if dups:
            duplicate_count += 1

        report_rows.append(
            QuizReportStudentRow(
                student_id=sid,
                student_name=row["student_name"],
                file_name=row["file_name"],
                code=row["code"],
                compiles=compiles,
                compile_error=row["compile_error"],
                rules_passed=rules_passed,
                rules_failed=rules_failed,
                rule_details=rule_details,
                is_passing=is_passing,
                attempt_count=int(row["attempt_count"] or 1),
                submitted_at=row["submitted_at"],
                duplicate_matches=dups,
                teacher_comment=row["teacher_comment"],
                reviewed_at=row["reviewed_at"],
            )
        )

    return QuizReportResponse(
        quiz_id=int(quiz_row["id"]),
        title=quiz_row["title"],
        required_rules=_parse_json_list(quiz_row["required_rules_json"]),
        assigned_count=len(assigned_rows),
        submitted_count=len(report_rows),
        pending_count=len(pending),
        compiled_count=compiled_count,
        compile_error_count=compile_error_count,
        rules_passed_count=rules_passed_count,
        passing_count=passing_count,
        duplicate_count=duplicate_count,
        submissions=report_rows,
        pending_students=pending,
    )
```

### 3D. Add `save_teacher_comment` at the bottom (after line **550**)

```python


def save_teacher_comment(
    teacher_id: int,
    quiz_id: int,
    student_id: int,
    payload: TeacherFeedbackRequest,
) -> QuizSubmissionResult:
    """Save or update a teacher's written feedback on a student's latest submission."""
    now = _utc_now()
    with get_db_lock():
        with get_db_connection() as connection:
            quiz_row = connection.execute(
                "SELECT id FROM quizzes WHERE id = ? AND teacher_id = ?",
                (quiz_id, teacher_id),
            ).fetchone()
            if quiz_row is None:
                raise HTTPException(status_code=404, detail="Quiz not found")

            sub_row = connection.execute(
                "SELECT id FROM quiz_submissions WHERE quiz_id = ? AND student_id = ?",
                (quiz_id, student_id),
            ).fetchone()
            if sub_row is None:
                raise HTTPException(status_code=404, detail="Submission not found")

            connection.execute(
                """
                UPDATE quiz_submissions
                SET teacher_comment = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (payload.comment, now, int(sub_row["id"])),
            )
            connection.commit()

            updated = connection.execute(
                """
                SELECT qs.*, u.name AS student_name
                FROM quiz_submissions qs
                JOIN users u ON u.id = qs.student_id
                WHERE qs.id = ?
                """,
                (int(sub_row["id"]),),
            ).fetchone()

    return _build_submission(updated)
```

---

## Step 4 — Router Layer (Complete Updated File)

**File:** [app/routers/quiz.py](file:///Volumes/Data/saffi/fyp_backend/app/routers/quiz.py)  
**Replace the entire file (lines 1–118)** with:

```python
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
    TeacherFeedbackRequest,
)
from app.services.auth_service import require_user
from app.services.quiz_service import (
    create_quiz,
    get_quiz_detail,
    get_quiz_report,
    get_student_submission_history,
    list_assigned_quizzes,
    list_created_quizzes,
    save_teacher_comment,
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


@router.patch(
    "/{quiz_id}/report/{student_id}/comment",
    response_model=QuizSubmissionResult,
    dependencies=[Depends(bearer_scheme)],
)
def patch_teacher_comment(
    quiz_id: int,
    student_id: int,
    payload: TeacherFeedbackRequest,
    authorization: str | None = Header(default=None),
) -> QuizSubmissionResult:
    user = require_user(authorization)
    return save_teacher_comment(user.id, quiz_id, student_id, payload)
```

---

## Step 5 — Automated Tests

**File:** [tests/test_quiz.py](file:///Volumes/Data/saffi/fyp_backend/tests/test_quiz.py)  
**Add at the bottom (after line 208):**

```python


def test_teacher_comment_on_submission(client: TestClient) -> None:
    teacher_h, _ = _register(client, "FeedbackProf")
    alice_h, alice_id = _register(client, "FeedbackAlice")
    other_h, _ = _register(client, "FeedbackOther")

    quiz_id = client.post(
        "/quizzes",
        headers=teacher_h,
        json={
            "title": "Feedback Quiz",
            "description": "Write main().",
            "required_rules": [],
            "student_ids": [alice_id],
            "allow_resubmit": True,
        },
    ).json()["id"]

    # Missing submission -> 404
    assert client.patch(
        f"/quizzes/{quiz_id}/report/{alice_id}/comment",
        headers=teacher_h,
        json={"comment": "No file yet"},
    ).status_code == 404

    # Student submits
    assert client.post(
        f"/quizzes/{quiz_id}/submit",
        headers=alice_h,
        json={"code": "int main() { return 0; }"},
    ).status_code == 200

    # Student / other user cannot post teacher feedback -> 404
    assert client.patch(
        f"/quizzes/{quiz_id}/report/{alice_id}/comment",
        headers=alice_h,
        json={"comment": "Self approval"},
    ).status_code == 404
    assert client.patch(
        f"/quizzes/{quiz_id}/report/{alice_id}/comment",
        headers=other_h,
        json={"comment": "Hijack"},
    ).status_code == 404

    # Blank comment -> 422
    assert client.patch(
        f"/quizzes/{quiz_id}/report/{alice_id}/comment",
        headers=teacher_h,
        json={"comment": "   "},
    ).status_code == 422

    # Teacher saves feedback -> 200
    saved = client.patch(
        f"/quizzes/{quiz_id}/report/{alice_id}/comment",
        headers=teacher_h,
        json={"comment": "Clean solution, add edge case checks."},
    )
    assert saved.status_code == 200, saved.text
    assert saved.json()["teacher_comment"] == "Clean solution, add edge case checks."
    assert saved.json()["reviewed_at"] is not None

    # Student sees feedback on GET /quizzes/{id}
    detail = client.get(f"/quizzes/{quiz_id}", headers=alice_h).json()
    assert detail["my_submission"]["teacher_comment"] == "Clean solution, add edge case checks."

    # Teacher sees feedback on GET /quizzes/{id}/report
    report = client.get(f"/quizzes/{quiz_id}/report", headers=teacher_h).json()
    assert report["submissions"][0]["teacher_comment"] == "Clean solution, add edge case checks."
```

---

## Step 6 — Frontend Layer (Android App: `/Volumes/Data/saffi/codeReviewer`)

### 6A. `data/api/QuizModels.kt` — add request model and 2 fields to both response models

```kotlin
data class TeacherFeedbackRequest(
    val comment: String
)

// Add these two fields inside BOTH QuizSubmissionResult and QuizReportStudentRow:
    @SerializedName("teacher_comment") val teacherComment: String? = null,
    @SerializedName("reviewed_at") val reviewedAt: String? = null
```

### 6B. `data/api/CodeApiService.kt` — add Retrofit endpoint

```kotlin
@PATCH("quizzes/{quizId}/report/{studentId}/comment")
suspend fun postTeacherComment(
    @Path("quizId") quizId: Int,
    @Path("studentId") studentId: Int,
    @Body body: TeacherFeedbackRequest
): QuizSubmissionResult
```

### 6C. `data/repository/QuizRepository.kt` — add repository method

```kotlin
suspend fun saveTeacherComment(
    quizId: Int,
    studentId: Int,
    comment: String
): Result<QuizSubmissionResult> = runCatching {
    api.postTeacherComment(
        quizId = quizId,
        studentId = studentId,
        body = TeacherFeedbackRequest(comment = comment.trim())
    )
}
```

### 6D. `ui/screens/quiz/QuizReportScreen.kt` — add feedback box inside each student card (teacher side)

```kotlin
var commentText by remember(row.studentId, row.teacherComment) {
    mutableStateOf(row.teacherComment.orEmpty())
}
var saving by remember { mutableStateOf(false) }

OutlinedTextField(
    value = commentText,
    onValueChange = { commentText = it },
    label = { Text("Teacher feedback") },
    modifier = Modifier.fillMaxWidth()
)
Spacer(Modifier.height(8.dp))
Button(
    onClick = {
        scope.launch {
            saving = true
            repository.saveTeacherComment(quizId, row.studentId, commentText)
                .onSuccess { onReload() }
            saving = false
        }
    },
    enabled = !saving && commentText.isNotBlank()
) {
    Text(if (saving) "Saving..." else "Save Feedback")
}
```

### 6E. `ui/screens/quiz/QuizSubmitScreen.kt` — display feedback card (student side)

```kotlin
mySubmission?.teacherComment?.takeIf { it.isNotBlank() }?.let { feedback ->
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(modifier = Modifier.padding(16.dp)) {
            Text(text = "Teacher Feedback", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(4.dp))
            Text(text = feedback, style = MaterialTheme.typography.bodyMedium)
            mySubmission.reviewedAt?.let { ts ->
                Spacer(Modifier.height(4.dp))
                Text(text = "Reviewed: $ts", style = MaterialTheme.typography.bodySmall)
            }
        }
    }
}
```

---

## Step 7 — Verify Everything Offline (No Internet, No Model Server)

```bash
# 1. Run all quiz tests
.venv/bin/python -m pytest tests/test_quiz.py -q

# 2. Check code style & type annotations
.venv/bin/python -m ruff check app

# 3. Verify the SQLite schema upgraded properly
uv run python -c "from app.core.database import initialize_database; initialize_database()"
sqlite3 app.db ".schema quiz_submissions"

# 4. Run the API offline and test in Swagger UI (http://localhost:8000/docs)
uv run uvicorn app.main:app --port 8000 --reload
```
