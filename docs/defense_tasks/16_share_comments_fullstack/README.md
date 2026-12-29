# Task 16: Comments / Replies on Shared Code (`share_comments`)

**Supervisor might say:**
- "Allow the sender and recipient of a shared code to post comments/replies on it, stored in the database."

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `backend/database_snippet.py` | `fyp_backend/app/core/database.py` | Paste inside `initialize_database()` |
| `backend/share_comments_router.py` | `fyp_backend/app/routers/share_comments.py` | New file (register in `main.py`) |
| `android/ShareCommentModels.kt` | `codeReviewer/.../data/api/ShareCommentModels.kt` | New file |
| `android/CodeApiService_additions.kt` | `codeReviewer/.../data/api/CodeApiService.kt` | Paste inside `interface CodeApiService` |
| `android/ShareCommentsScreen.kt` | `codeReviewer/.../ui/screens/share/ShareCommentsScreen.kt` | New screen |
