# Task 04: Add Rating Column (1–5 Stars) to `analysis_history`

**Supervisor might say:**
- "Add a star rating (1–5) to saved analysis results and store it in the database."

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `backend/database_snippet.py` | `fyp_backend/app/core/database.py` | Paste inside `initialize_database()` |
| `backend/rating_router.py` | `fyp_backend/app/routers/rating.py` | New file (register in `main.py`) |
| `android/RatingModels.kt` | `codeReviewer/.../data/api/RatingModels.kt` | New file |
| `android/RatingRow.kt` | `codeReviewer/.../ui/components/RatingRow.kt` | New reusable component |
| `android/CodeApiService_additions.kt` | `codeReviewer/.../data/api/CodeApiService.kt` | Paste inside `interface CodeApiService` |

## How to verify offline
1. Restart backend so `ALTER TABLE analysis_history ADD COLUMN rating INTEGER` runs.
2. Call `POST /analyze/history/{id}/rating` with `{"rating": 5}` in `/docs`.
3. Place `RatingRow(...)` inside `HistoryScreen` or `DocumentationScreen`.
