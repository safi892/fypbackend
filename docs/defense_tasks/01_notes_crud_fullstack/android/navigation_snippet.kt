// --- 1. Add to MainApp.kt ---
// Import:
import com.secure.codereviewer.ui.screens.notes.NotesScreen

// Inside enum class Screen:
Notes,

// Inside when (currentScreen):
Screen.Notes -> NotesScreen(onBack = { currentScreen = Screen.Dashboard })

// Pass into DashboardScreen(...):
onOpenNotes = { currentScreen = Screen.Notes }

// --- 2. Add to DashboardScreen.kt ---
// Parameter in DashboardScreen(...):
onOpenNotes: () -> Unit = {},

// Inside the Library column:
DashboardLinkCard(
    title = "My Notes",
    subtitle = "Notes saved in the database",
    icon = Icons.Default.Edit,
    iconTint = CppThemePrimary,
    iconBackground = CppThemePrimarySubtle,
    onClick = onOpenNotes
)
