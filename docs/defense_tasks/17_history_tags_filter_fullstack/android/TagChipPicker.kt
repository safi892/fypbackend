// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/components/TagChipPicker.kt
package com.secure.codereviewer.ui.components

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

val DEFAULT_CODE_TAGS = listOf("All", "Sorting", "Recursion", "Arrays", "Loops", "Bug Fix")

@Composable
fun TagChipPicker(
    selectedTag: String,
    onTagSelected: (String) -> Unit,
    tags: List<String> = DEFAULT_CODE_TAGS
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .horizontalScroll(rememberScrollState()),
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        tags.forEach { tag ->
            FilterChip(
                selected = selectedTag == tag,
                onClick = { onTagSelected(tag) },
                label = { Text(tag) }
            )
        }
    }
}
