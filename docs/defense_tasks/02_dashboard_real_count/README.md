# Task 02: Replace Hardcoded Dashboard Count (`"1,284"`) with Real DB Count

**Supervisor might say:**
- "The number 1,284 on the Dashboard is hardcoded. Show the real analysis count from the database."

**No backend changes needed!** `GET /analyze/history?limit=1&offset=0` already returns `total`.

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `android/DashboardScreen.kt` | `codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/dashboard/DashboardScreen.kt` | Replace entire file |

## How to verify offline
1. Log in to the Android app.
2. Open Dashboard — the **Analyses** card shows the real count from SQLite `analysis_history`.
3. Analyze a new C++ file and return to Dashboard — the count increases by 1.
