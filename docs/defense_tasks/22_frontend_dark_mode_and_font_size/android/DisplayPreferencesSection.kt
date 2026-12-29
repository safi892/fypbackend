// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/settings/DisplayPreferencesSection.kt
package com.secure.codereviewer.ui.screens.settings

import android.content.Context
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun DisplayPreferencesSection() {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("display_prefs", Context.MODE_PRIVATE) }
    var fontSizeSp by remember { mutableFloatStateOf(prefs.getFloat("code_font_sp", 14f)) }
    var darkMode by remember { mutableStateOf(prefs.getBoolean("dark_mode", false)) }

    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text("Display Preferences", fontWeight = FontWeight.Bold)

            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("Dark Mode", modifier = Modifier.weight(1f))
                Switch(
                    checked = darkMode,
                    onCheckedChange = {
                        darkMode = it
                        prefs.edit().putBoolean("dark_mode", it).apply()
                    }
                )
            }

            Column {
                Text("Code Font Size: ${fontSizeSp.toInt()} sp")
                Slider(
                    value = fontSizeSp,
                    onValueChange = {
                        fontSizeSp = it
                        prefs.edit().putFloat("code_font_sp", it).apply()
                    },
                    valueRange = 10f..22f,
                    steps = 5
                )
                Text(
                    text = "int main() { return 0; }",
                    fontFamily = FontFamily.Monospace,
                    fontSize = fontSizeSp.sp
                )
            }
        }
    }
}
