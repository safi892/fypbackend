# Task 09: Like / Upvote Shared Code (User-to-User Interaction in DB)

**Supervisor might say:**
- "Allow users to like/upvote a shared code snippet and persist the count in the database."

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `backend/database_snippet.py` | `fyp_backend/app/core/database.py` | Paste inside `initialize_database()` |
| `backend/share_likes_router.py` | `fyp_backend/app/routers/share_likes.py` | New file (register in `main.py`) |
| `android/ShareLikeModels.kt` | `codeReviewer/.../data/api/ShareLikeModels.kt` | New file |
| `android/CodeApiService_additions.kt` | `codeReviewer/.../data/api/CodeApiService.kt` | Paste inside `interface CodeApiService` |
| `android/ShareLikeButton.kt` | `codeReviewer/.../ui/screens/share/ShareLikeButton.kt` | New reusable composable |
