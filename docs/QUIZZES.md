# Coding Quizzes

Teacher-assigned C++ quizzes with **automated compile + AST rule checks** and
**per-student reports**. Backend: `app/routers/quiz.py` (HTTP),
`app/services/quiz_service.py` (rules & SQL),
`app/services/quiz_rule_checker.py` (deterministic AST checks),
`app/schemas/quiz.py` (models), `app/core/database.py` (tables).
Android: `docs/features/08-quizzes.md` in `/Volumes/Data/saffi/codeReviewer`.

---

## 1. What it does

- A **teacher** creates a quiz (title, description, required rules, allow-resubmit toggle,
  a student list) and assigns it to students.
- The quiz appears under **Assigned** for each student (and under **Created** for the teacher).
- A **student** submits one C++ file per quiz (SAF file picker). The backend:
  1. asks `defect_checks.from_compiler` to compile-check the source with the configured local C++ compiler,
  2. checks every required rule with the Tree-sitter AST rule checker (no LLM and no execution of the compiled student program),
  3. upserts the current submission for that (quiz, student) and appends a snapshot to
     `quiz_submission_history` for each accepted attempt,
  4. computes duplication matches when the teacher requests the report, comparing the
     latest submissions with `deduplication_service.deduplicate_files` and AST alpha-renaming.
- The **teacher** opens a report for a created quiz: counts (assigned/submitted/pending/
  compiled/passing/duplicate) plus one card per student with their latest code, rule results,
  duplicate matches, and submission timestamp. A separate history endpoint returns every
  recorded attempt for a student, newest first.
- All four screens load their own data (`LaunchedEffect` + repository). There is no
  shared ViewModel. `MainApp` flows only `quizId` (`activeQuizId`) — no ViewModel — so it
  is lost on rotation.

## 2. API

Router: `app/routers/quiz.py`, prefix `/quizzes`, mounted in `app/main.py`. All routes
require `Authorization: Bearer <token>`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/quizzes` | Create a quiz and assign it to students |
| `GET` | `/quizzes/created` | Quizzes the caller created |
| `GET` | `/quizzes/assigned` | Quizzes assigned to the caller |
| `GET` | `/quizzes/{id}` | Quiz detail + the caller's submission |
| `POST` | `/quizzes/{id}/submit` | Submit C++ solution |
| `GET` | `/quizzes/{id}/report` | Teacher report with each student's latest submission |
| `GET` | `/quizzes/{id}/report/{student_id}/history` | Teacher-only history of that student's attempts |

### `POST /quizzes`

```json
{
  "title": "Linked list review",
  "description": "Implement a linked list with the required rules",
  "required_rules": ["linked_list", "recursion"],
  "student_ids": [1459, 1141],
  "allow_resubmit": true
}
```

- `title` 1–200 chars; `description` 1–5000 chars
- `required_rules`: max 20 entries from the closed rule set below; unknown rules are
  rejected at check time (each returns as a failed rule with `Unsupported rule`)
- `student_ids`: 1–500; the teacher's own id and unknown user IDs are filtered out. If no
  other existing users remain, creation returns 400 when the list contained only the teacher
  (or no IDs after filtering), and 404 when all supplied IDs are unknown.
- `allow_resubmit`: default `true`

Errors: 400 no eligible student remains after filtering; 404 none of the supplied student IDs
exist; 401 unauthenticated; 422 request schema errors. An empty `required_rules` list is
allowed.

### `GET /quizzes/created` / `GET /quizzes/assigned`

Return `{ "items": [QuizSummary, ...] }`. `created` always has `my_submitted=false`,
`my_attempt_count=0`. `assigned` includes `my_submitted`, `my_is_passing` and
`my_attempt_count` for the current caller. Ordering: `id DESC`.

### `GET /quizzes/{id}`

Teacher and assigned students can read a quiz; everyone else gets 404. Returns
`{ "quiz": QuizSummary, "my_submission": QuizSubmissionResult | null }`.

### `POST /quizzes/{id}/submit`

```json
{ "file_name": "solution.cpp", "code": "..." }
```

`code` must be non-blank (whitespace-only → 422). The submission is evaluated with
`defect_checks.from_compiler` and `quiz_rule_checker.check_rules`. The current result is
stored **one row per (quiz, student)** — resubmitting updates that row in place
(`attempt_count` increments and `submitted_at` is refreshed) and also appends the attempt
to `quiz_submission_history`. `is_passing = compiles && all required rules passed`.
Duplicate matches are not computed during submission; they are calculated when the teacher
requests the report, against each student's current/latest submission.

| Status | When |
| --- | --- |
| 404 | quiz not found / not assigned to caller |
| 409 | caller already has a submission and `allow_resubmit = false` |
| 422 | blank or oversized code, or a schema-invalid `file_name` (empty/over 200 chars); whitespace-only names are normalized to `solution.cpp` |
| 401 | unauthenticated |

### `GET /quizzes/{id}/report`

Teacher only (`teacher_id` match, else 404). The report uses each student's current/latest
submission; it computes duplicate matches across those latest submissions when requested.
`duplicate_count` counts submitted students with at least one match (a matching pair can count
both students). Response:

```json
{
  "quiz_id": 1,
  "title": "Linked list review",
  "required_rules": ["linked_list", "recursion"],
  "assigned_count": 3,
  "submitted_count": 2,
  "pending_count": 1,
  "compiled_count": 2,
  "compile_error_count": 0,
  "rules_passed_count": 1,
  "passing_count": 1,
  "duplicate_count": 2,
  "submissions": [
    {
      "student_id": 1, "student_name": "Alice", "file_name": "solution.cpp",
      "code": "...", "compiles": true, "compile_error": null,
      "rules_passed": ["linked_list"], "rules_failed": ["recursion"],
      "rule_details": {"linked_list": "...", "recursion": "..."},
      "is_passing": false, "attempt_count": 2, "submitted_at": "...",
      "duplicate_matches": ["Bob"]
    },
    {
      "student_id": 2, "student_name": "Bob", "file_name": "solution.cpp",
      "code": "...", "compiles": true, "compile_error": null,
      "rules_passed": ["linked_list", "recursion"], "rules_failed": [],
      "rule_details": {"linked_list": "...", "recursion": "..."},
      "is_passing": true, "attempt_count": 1, "submitted_at": "...",
      "duplicate_matches": ["Alice"]
    }
  ],
  "pending_students": [ { "id": 3, "name": "Carol" } ]
}
```

### `GET /quizzes/{id}/report/{student_id}/history`

Teacher-only: the caller must have created the quiz; otherwise the endpoint returns 404.
Attempts are ordered newest first. The history table is used when it has rows; for a legacy
submission without history rows, the current submission row is returned as a fallback.

```json
{
  "quiz_id": 1,
  "student_id": 42,
  "student_name": "Alice",
  "attempts": [
    {
      "attempt_number": 2,
      "file_name": "solution-v2.cpp",
      "code": "int main() { return 0; }",
      "compiles": true,
      "compile_error": null,
      "rules_passed": ["recursion"],
      "rules_failed": [],
      "is_passing": true,
      "submitted_at": "2026-12-27T12:00:00+00:00"
    }
  ]
}
```

Rules are checked **deterministically, never by the model**. The compiler is invoked with
syntax-only checking; the compiled student program is not run. This is still not a security
sandbox: source is passed to the compiler process in the API's environment.

## 3. Rules (`quiz_rule_checker.py`)

`SUPPORTED_RULES` (closed set, matched case-insensitively):

| Rule | Check |
| --- | --- |
| `recursion` | a function that calls itself (recursively) is present |
| `no_loops` | no `for`/`while`/`do` loops |
| `linked_list` | self-referential node struct (pointer count ≥ 1) or STL `list`/`forward_list` |
| `bst` | node struct with ≥ 2 self-referential pointers AND an ordering comparison (`<`, `>`, `<=`, `>=`) |
| `array` | C-style array declarator or `std::array` |
| `vector` | `std::vector` |
| `stack` | `std::stack` |
| `queue` | `std::queue`, `std::priority_queue` or `std::deque` |
| `map` | `std::map` or `std::unordered_map` |

Unknown rules are reported as failed with reason `Unsupported rule '<rule>'`.

## 4. Database

Tables (created in `initialize_database`):

| Table | Keys | Notes |
| --- | --- | --- |
| `quizzes` | `id`, `teacher_id` | CASCADE note; `required_rules_json` is a JSON array |
| `quiz_assignments` | `(quiz_id, student_id)` composite PK | CASCADE on both sides |
| `quiz_submissions` | `id`, `UNIQUE(quiz_id, student_id)` | Current/latest result; `attempt_count` tracks total accepted submissions |
| `quiz_submission_history` | `id` | Append-only snapshots of attempts, ordered by `attempt_number`; CASCADE to quiz and student |

Indexes: `idx_quiz_assignments_student (student_id)`, `idx_quiz_submissions_quiz (quiz_id)`,
`idx_quiz_sub_history_lookup (quiz_id, student_id, attempt_number DESC)`. The history table
is append-only through the current API (there is no edit/delete route for attempts).

## 5. Files

| Concern | Backend | Android |
| --- | --- | --- |
| HTTP routes | `app/routers/quiz.py` | `data/api/CodeApiService.kt` |
| Business rules & SQL | `app/services/quiz_service.py` | — |
| AST rule checks | `app/services/quiz_rule_checker.py` | — |
| Request/response models | `app/schemas/quiz.py` | `data/api/QuizModels.kt` |
| Tables & migration | `app/core/database.py` | — |
| Client calls | — | `data/repository/QuizRepository.kt` |
| UI | — | `ui/screens/quiz/{QuizListScreen,CreateQuizScreen,QuizSubmitScreen,QuizReportScreen}.kt` |
| Entry point | — | Dashboard "Coding Quizzes" card → `Screen.Quizzes` |
| Tests | `tests/test_quiz.py` | — |

## 6. Tests

`tests/test_quiz.py` covers quiz creation/assignment, the submit flow (passing,
failing, resubmit), the report, submission-attempt history, and auth boundaries. Run from the backend repo:

```bash
.venv/bin/python -m pytest tests/test_quiz.py -q
```

Known limits:

- **Compiler missing is currently unsafe for grading:** `defect_checks.from_compiler` returns an empty report when no compiler is found, and `quiz_service.submit_solution` currently interprets `compile_error is None` as `compiles = true`. Install a compiler before using quiz compile grades; the code should be changed to represent “compiler unavailable” separately and fail closed.
- **One current submission per (quiz, student)** — the latest wins in `quiz_submissions`;
  each accepted attempt is also kept in `quiz_submission_history` and exposed through the
  teacher-only history route. The history endpoint falls back to the current row for older
  submissions created before history tracking existed.
- **No compiler sandbox**: the source is compile-checked in the API environment, but the
  resulting student executable is not run by quiz submission evaluation.
- **Duplication is report-time, best-effort analysis** of latest submissions, not a blocking
  check on submission.
- Teacher self-assignment is silently filtered (teacher is never a student).
- Duplicate detection is best-effort (AST alpha-renaming across submissions in the
  same quiz), not a plagiarism score.
