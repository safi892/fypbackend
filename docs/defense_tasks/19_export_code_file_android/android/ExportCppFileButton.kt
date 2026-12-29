// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/components/ExportCppFileButton.kt
package com.secure.codereviewer.ui.components

import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Download
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalContext

@Composable
fun ExportCppFileButton(
    suggestedFileName: String = "documented_code.cpp",
    codeContent: String
) {
    val context = LocalContext.current
    val launcher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.CreateDocument("text/plain")
    ) { uri ->
        if (uri != null) {
            try {
                context.contentResolver.openOutputStream(uri)?.use { stream ->
                    stream.write(codeContent.toByteArray(Charsets.UTF_8))
                }
                Toast.makeText(context, "Saved $suggestedFileName", Toast.LENGTH_SHORT).show()
            } catch (e: Exception) {
                Toast.makeText(context, "Save failed: ${e.message}", Toast.LENGTH_SHORT).show()
            }
        }
    }

    IconButton(onClick = { launcher.launch(suggestedFileName) }) {
        Icon(Icons.Default.Download, contentDescription = "Export .cpp file")
    }
}
