# Task 20: Live 4-Card Stats Summary on Dashboard (`GET /stats/summary`)

**Supervisor might say:**
- "Show real statistics for the logged-in user (Analyses, Optimizations, Shared Sent, Shared Received)."

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `backend/stats_router.py` | `fyp_backend/app/routers/stats.py` | New file (register in `main.py`) |
| `android/StatsModels.kt` | `codeReviewer/.../data/api/StatsModels.kt` | New file |
| `android/CodeApiService_additions.kt` | `codeReviewer/.../data/api/CodeApiService.kt` | Paste inside `interface CodeApiService` |
| `android/StatsSummaryGrid.kt` | `codeReviewer/.../ui/screens/dashboard/StatsSummaryGrid.kt` | Drop into `DashboardScreen.kt` |
