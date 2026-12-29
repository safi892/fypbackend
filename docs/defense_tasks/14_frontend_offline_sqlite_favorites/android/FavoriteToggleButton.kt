// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/components/FavoriteToggleButton.kt
package com.secure.codereviewer.ui.components

import android.widget.Toast
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.outlined.StarBorder
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import com.secure.codereviewer.data.local.FavoritesDbHelper
import com.secure.codereviewer.ui.theme.CppThemeWarning

@Composable
fun FavoriteToggleButton(
    title: String,
    code: String,
    language: String = "cpp"
) {
    val context = LocalContext.current
    val db = remember { FavoritesDbHelper(context) }
    var isFav by remember(code) { mutableStateOf(db.isFavorite(code)) }

    IconButton(onClick = {
        if (isFav) {
            val match = db.getAll().firstOrNull { it.code == code }
            if (match != null) db.delete(match.id)
            isFav = false
            Toast.makeText(context, "Removed from offline favourites", Toast.LENGTH_SHORT).show()
        } else {
            db.insert(title = title, language = language, code = code)
            isFav = true
            Toast.makeText(context, "Saved offline to favourites!", Toast.LENGTH_SHORT).show()
        }
    }) {
        Icon(
            imageVector = if (isFav) Icons.Filled.Star else Icons.Outlined.StarBorder,
            contentDescription = "Toggle favourite",
            tint = if (isFav) CppThemeWarning else MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}
