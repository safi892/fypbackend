// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/share/ShareLikeButton.kt
package com.secure.codereviewer.ui.screens.share

import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.width
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ThumbUp
import androidx.compose.material.icons.outlined.ThumbUp
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.secure.codereviewer.data.api.RetrofitClient
import kotlinx.coroutines.launch

@Composable
fun ShareLikeButton(shareId: Int) {
    val scope = rememberCoroutineScope()
    var liked by remember(shareId) { mutableStateOf(false) }
    var likeCount by remember(shareId) { mutableIntStateOf(0) }

    LaunchedEffect(shareId) {
        try {
            val res = RetrofitClient.api.getShareLike(shareId)
            res.body()?.let {
                liked = it.liked
                likeCount = it.likes
            }
        } catch (_: Exception) {
        }
    }

    Row(verticalAlignment = Alignment.CenterVertically) {
        IconButton(onClick = {
            scope.launch {
                try {
                    val res = RetrofitClient.api.toggleShareLike(shareId)
                    res.body()?.let {
                        liked = it.liked
                        likeCount = it.likes
                    }
                } catch (_: Exception) {
                }
            }
        }) {
            Icon(
                imageVector = if (liked) Icons.Filled.ThumbUp else Icons.Outlined.ThumbUp,
                contentDescription = "Like share",
                tint = if (liked) MaterialTheme.colorScheme.primary
                else MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
        Spacer(Modifier.width(2.dp))
        Text(text = likeCount.toString(), style = MaterialTheme.typography.labelMedium)
    }
}
