# Task 03: Wire Existing Top Users Leaderboard to Dashboard

**Supervisor might say:**
- "Show the leaderboard / top users ranked by analyses and optimizations."

`GET /users/top` and `TopUsersScreen.kt` **already exist** in your project! You only need to wire the button.

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `android/DashboardScreen.kt` | `codeReviewer/.../ui/screens/dashboard/DashboardScreen.kt` | Replace entire file (adds `onOpenTopUsers` card) |
| `android/MainApp_snippet.kt` | `codeReviewer/.../ui/screens/MainApp.kt` | Pass `onOpenTopUsers = { currentScreen = Screen.TopUsers }` |

## How to verify offline
1. Run Android app → Dashboard → **Top Users**.
2. Confirm users load from `GET /users/top` sorted by total activity.
