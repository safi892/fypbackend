# Task 17: Tag & Filter Analysis History (Category Labels in DB)

**Supervisor might say:**
- "Let users label/categorize each saved analysis (e.g. Sorting, Recursion, Bug, Arrays) and filter by tag."

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `backend/database_snippet.py` | `fyp_backend/app/core/database.py` | Paste inside `initialize_database()` |
| `backend/history_tags_router.py` | `fyp_backend/app/routers/history_tags.py` | New file (register in `main.py`) |
| `android/TagChipPicker.kt` | `codeReviewer/.../ui/components/TagChipPicker.kt` | Reusable tag selector |
| `android/CodeApiService_additions.kt` | `codeReviewer/.../data/api/CodeApiService.kt` | Paste inside `interface CodeApiService` |
