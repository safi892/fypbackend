// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/history/ShareHistoryAction.kt
package com.secure.codereviewer.ui.screens.history

import android.widget.Toast
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Share
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import com.secure.codereviewer.ui.screens.share.ShareCodeDialog

/**
 * Reusable Share button + dialog that reuses the app's existing
 * POST /shares endpoint and stores the shared code in code_shares.
 */
@Composable
fun ShareHistoryIconButton(item: HistoryUiItem) {
    val context = LocalContext.current
    var showDialog by remember { mutableStateOf(false) }

    IconButton(onClick = { showDialog = true }) {
        Icon(Icons.Default.Share, contentDescription = "Share saved code")
    }

    if (showDialog) {
        ShareCodeDialog(
            title = item.title,
            code = item.inputCode,
            explanation = item.explanation,
            commentedCode = item.commentedCode,
            onDismiss = { showDialog = false },
            onShared = {
                showDialog = false
                Toast.makeText(context, "Code shared & saved to database!", Toast.LENGTH_SHORT).show()
            }
        )
    }
}
