// ============================================================
// FILE: codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/MainApp.kt
//
// FIND (keep/replace this existing block):
//     val showBottomBar = currentScreen in listOf(
//         Screen.Dashboard,
//         Screen.History,
//         Screen.Editor,
//         Screen.Settings
//     )
//
// REPLACE WITH (adds Screen.Shared):
// ============================================================

// Update showBottomBar inside MainApp.kt so the bottom bar stays visible on the new tab:
val showBottomBar = currentScreen in listOf(
    Screen.Dashboard,
    Screen.History,
    Screen.Shared,
    Screen.Editor,
    Screen.Settings
)
