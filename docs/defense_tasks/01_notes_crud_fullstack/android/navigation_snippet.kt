// ============================================================
// FILE 1: MainApp.kt
// Path: codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/MainApp.kt
// ============================================================

// 1A. Top of file, with the other imports:
import com.secure.codereviewer.ui.screens.notes.NotesScreen

// 1B. Inside `enum class Screen { ... }` (add comma to previous item):
    PrivacyPolicy,
    Notes

// 1C. Inside `when (currentScreen) { ... }`:
                Screen.Notes -> NotesScreen(onBack = { currentScreen = Screen.Dashboard })

// 1D. Inside `Screen.Dashboard -> DashboardScreen(...)` (add comma to previous line):
                Screen.Dashboard -> DashboardScreen(
                    onNewAnalysis = { currentScreen = Screen.CodeInput },
                    onOpenEditor = { currentScreen = Screen.Editor },
                    onOpenFavorites = { currentScreen = Screen.Favorites },
                    onOpenShared = { currentScreen = Screen.Shared },
                    onOpenSentShares = { currentScreen = Screen.SentShares },
                    onOpenQuizzes = { currentScreen = Screen.Quizzes },
                    onOpenTopUsers = { currentScreen = Screen.TopUsers },
                    onOpenNotes = { currentScreen = Screen.Notes }
                )


// ============================================================
// FILE 2: DashboardScreen.kt
// Path: codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/dashboard/DashboardScreen.kt
// ============================================================

// 2A. Parameter list of `fun DashboardScreen(...)` (ONLY the type, NOT `= { currentScreen = ... }`):
    onOpenTopUsers: () -> Unit = {},
    onOpenNotes: () -> Unit = {}

// 2B. Inside the `Library` Column (after Coding Quizzes card):
                    DashboardLinkCard(
                        title = "My Notes",
                        subtitle = "Notes saved in the database",
                        icon = Icons.Default.Edit,
                        iconTint = CppThemePrimary,
                        iconBackground = CppThemePrimarySubtle,
                        onClick = onOpenNotes
                    )
