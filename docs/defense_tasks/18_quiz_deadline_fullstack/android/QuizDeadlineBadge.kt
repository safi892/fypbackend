// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/quiz/QuizDeadlineBadge.kt
package com.secure.codereviewer.ui.screens.quiz

import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp

@Composable
fun QuizDeadlineBadge(dueDate: String?, isExpired: Boolean) {
    if (dueDate.isNullOrBlank()) return

    val bg = if (isExpired) {
        MaterialTheme.colorScheme.errorContainer
    } else {
        MaterialTheme.colorScheme.primaryContainer
    }
    val fg = if (isExpired) {
        MaterialTheme.colorScheme.onErrorContainer
    } else {
        MaterialTheme.colorScheme.onPrimaryContainer
    }
    val label = if (isExpired) "Closed · ${dueDate.take(10)}" else "Due ${dueDate.take(10)}"

    Surface(color = bg, shape = RoundedCornerShape(8.dp)) {
        Text(
            text = label,
            color = fg,
            style = MaterialTheme.typography.labelSmall,
            fontWeight = FontWeight.SemiBold,
            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
        )
    }
}
