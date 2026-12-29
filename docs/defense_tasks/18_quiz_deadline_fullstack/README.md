# Task 18: Add Deadline (`due_date`) to Coding Quizzes

**Supervisor might say:**
- "Add a deadline/due date to quizzes and show whether a quiz is Open or Closed."

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `backend/database_snippet.py` | `fyp_backend/app/core/database.py` | Paste inside `initialize_database()` |
| `backend/quiz_deadline_router.py` | `fyp_backend/app/routers/quiz_deadline.py` | New file (register in `main.py`) |
| `android/QuizDeadlineBadge.kt` | `codeReviewer/.../ui/screens/quiz/QuizDeadlineBadge.kt` | Drop into quiz list/detail cards |
