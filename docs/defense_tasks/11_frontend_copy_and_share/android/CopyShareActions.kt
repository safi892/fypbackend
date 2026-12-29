// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/components/CopyShareActions.kt
package com.secure.codereviewer.ui.components

import android.content.Intent
import android.widget.Toast
import androidx.compose.foundation.layout.Row
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.Share
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.AnnotatedString

@Composable
fun CopyShareActions(
    textToShare: String,
    shareTitle: String = "Share C++ Code"
) {
    val context = LocalContext.current
    val clipboard = LocalClipboardManager.current

    Row {
        IconButton(onClick = {
            clipboard.setText(AnnotatedString(textToShare))
            Toast.makeText(context, "Copied to clipboard", Toast.LENGTH_SHORT).show()
        }) {
            Icon(Icons.Default.ContentCopy, contentDescription = "Copy code")
        }
        IconButton(onClick = {
            val sendIntent = Intent().apply {
                action = Intent.ACTION_SEND
                putExtra(Intent.EXTRA_TEXT, textToShare)
                type = "text/plain"
            }
            context.startActivity(Intent.createChooser(sendIntent, shareTitle))
        }) {
            Icon(Icons.Default.Share, contentDescription = "Share code")
        }
    }
}
