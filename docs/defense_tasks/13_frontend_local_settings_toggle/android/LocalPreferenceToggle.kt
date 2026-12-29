// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/settings/LocalPreferenceToggle.kt
package com.secure.codereviewer.ui.screens.settings

import android.content.Context
import androidx.compose.foundation.layout.*
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp

@Composable
fun LocalPreferenceToggle(
    prefKey: String,
    title: String,
    subtitle: String,
    defaultValue: Boolean = true
) {
    val context = LocalContext.current
    val prefs = remember {
        context.getSharedPreferences("app_prefs", Context.MODE_PRIVATE)
    }
    var checked by remember { mutableStateOf(prefs.getBoolean(prefKey, defaultValue)) }

    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(modifier = Modifier.weight(1f)) {
            Text(title, fontWeight = FontWeight.Medium)
            Text(
                subtitle,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
        Spacer(Modifier.width(12.dp))
        Switch(
            checked = checked,
            onCheckedChange = { enabled ->
                checked = enabled
                prefs.edit().putBoolean(prefKey, enabled).apply()
            }
        )
    }
}
