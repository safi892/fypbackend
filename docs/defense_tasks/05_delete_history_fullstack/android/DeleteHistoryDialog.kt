// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/history/DeleteHistoryDialog.kt
package com.secure.codereviewer.ui.screens.history

import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.rememberCoroutineScope
import com.secure.codereviewer.data.api.RetrofitClient
import kotlinx.coroutines.launch

@Composable
fun DeleteHistoryDialog(
    entryId: Int,
    onDismiss: () -> Unit,
    onDeleted: () -> Unit
) {
    val scope = rememberCoroutineScope()

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Delete analysis?") },
        text = { Text("This will permanently remove this record from the database.") },
        confirmButton = {
            TextButton(onClick = {
                scope.launch {
                    val res = try {
                        RetrofitClient.api.deleteHistoryEntry(entryId)
                    } catch (_: Exception) {
                        null
                    }
                    if (res != null && res.isSuccessful) {
                        onDeleted()
                    }
                    onDismiss()
                }
            }) { Text("Delete") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("Cancel") }
        }
    )
}
