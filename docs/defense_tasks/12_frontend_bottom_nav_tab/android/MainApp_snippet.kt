// Update showBottomBar inside MainApp.kt so the bottom bar stays visible on the new tab:
val showBottomBar = currentScreen in listOf(
    Screen.Dashboard,
    Screen.History,
    Screen.Shared,
    Screen.Editor,
    Screen.Settings
)
