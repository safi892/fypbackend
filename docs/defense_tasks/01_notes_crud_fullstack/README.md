# Task 01: New Database Table + Full CRUD (`user_notes`)

**Supervisor might say:**
- "Add a Notes / Comments / Feedback / Bookmarks feature saved in the database and displayed on a screen."

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `backend/database_snippet.py` | `fyp_backend/app/core/database.py` | Paste inside `initialize_database()` before `connection.commit()` |
| `backend/note_schema.py` | `fyp_backend/app/schemas/note.py` | Create new file |
| `backend/note_service.py` | `fyp_backend/app/services/note_service.py` | Create new file |
| `backend/note_router.py` | `fyp_backend/app/routers/note.py` | Create new file |
| `backend/main_snippet.py` | `fyp_backend/app/main.py` | Import & call `app.include_router(note_router)` |
| `android/NoteModels.kt` | `codeReviewer/.../data/api/NoteModels.kt` | Create new file |
| `android/CodeApiService_additions.kt` | `codeReviewer/.../data/api/CodeApiService.kt` | Paste inside `interface CodeApiService` |
| `android/NoteRepository.kt` | `codeReviewer/.../data/repository/NoteRepository.kt` | Create new file |
| `android/NotesScreen.kt` | `codeReviewer/.../ui/screens/notes/NotesScreen.kt` | Create new file |
| `android/navigation_snippet.kt` | `MainApp.kt` & `DashboardScreen.kt` | Wire `Screen.Notes` + button |

## How to verify offline
1. Restart FastAPI backend so `initialize_database()` creates `user_notes`.
2. Open `http://localhost:8000/docs` and test `POST /notes`, `GET /notes`, `DELETE /notes/{note_id}`.
3. Run Android app → Dashboard → **My Notes** → tap **+** → add a note → close & reopen screen to confirm DB persistence.
