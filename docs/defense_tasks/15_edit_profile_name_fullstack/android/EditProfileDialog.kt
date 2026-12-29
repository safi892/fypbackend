// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/settings/EditProfileDialog.kt
package com.secure.codereviewer.ui.screens.settings

import android.widget.Toast
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import com.secure.codereviewer.data.api.RetrofitClient
import com.secure.codereviewer.data.api.UpdateProfileRequest
import kotlinx.coroutines.launch

@Composable
fun EditProfileDialog(
    currentName: String,
    onDismiss: () -> Unit,
    onUpdated: (String) -> Unit
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var name by remember { mutableStateOf(currentName) }
    var isSaving by remember { mutableStateOf(false) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Edit Display Name") },
        text = {
            OutlinedTextField(
                value = name,
                onValueChange = { name = it },
                label = { Text("Name") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )
        },
        confirmButton = {
            TextButton(
                enabled = name.isNotBlank() && !isSaving,
                onClick = {
                    scope.launch {
                        isSaving = true
                        try {
                            val res = RetrofitClient.api.updateProfile(
                                UpdateProfileRequest(name.trim())
                            )
                            val body = res.body()
                            if (res.isSuccessful && body != null) {
                                Toast.makeText(context, "Name updated!", Toast.LENGTH_SHORT).show()
                                onUpdated(body.name)
                            } else {
                                Toast.makeText(context, "Update failed", Toast.LENGTH_SHORT).show()
                            }
                        } catch (e: Exception) {
                            Toast.makeText(context, e.message ?: "Error", Toast.LENGTH_SHORT).show()
                        }
                        isSaving = false
                    }
                }
            ) { Text("Save") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("Cancel") }
        }
    )
}
