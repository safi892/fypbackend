// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/components/RatingRow.kt
package com.secure.codereviewer.ui.components

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.unit.dp
import com.secure.codereviewer.ui.theme.CppThemeWarning

@Composable
fun RatingRow(
    currentRating: Int,
    onRate: (Int) -> Unit
) {
    Row(horizontalArrangement = Arrangement.spacedBy(2.dp)) {
        for (star in 1..5) {
            IconButton(onClick = { onRate(star) }) {
                Icon(
                    imageVector = Icons.Default.Star,
                    contentDescription = "Rate $star stars",
                    tint = if (star <= currentRating) CppThemeWarning
                    else MaterialTheme.colorScheme.outline
                )
            }
        }
    }
}
