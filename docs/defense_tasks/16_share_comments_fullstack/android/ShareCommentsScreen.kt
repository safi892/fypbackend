// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/share/ShareCommentsScreen.kt
package com.secure.codereviewer.ui.screens.share

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material.icons.filled.Send
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.secure.codereviewer.data.api.CreateShareCommentRequest
import com.secure.codereviewer.data.api.RetrofitClient
import com.secure.codereviewer.data.api.ShareCommentItem
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ShareCommentsScreen(
    shareId: Int,
    shareTitle: String,
    onBack: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var comments by remember { mutableStateOf<List<ShareCommentItem>>(emptyList()) }
    var draft by remember { mutableStateOf("") }
    var isLoading by remember { mutableStateOf(true) }

    fun reload() {
        scope.launch {
            isLoading = true
            try {
                val res = RetrofitClient.api.getShareComments(shareId)
                comments = res.body()?.comments.orEmpty()
            } catch (_: Exception) {
            }
            isLoading = false
        }
    }

    LaunchedEffect(shareId) { reload() }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Comments: $shareTitle", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.Default.ArrowBack, contentDescription = "Back")
                    }
                }
            )
        }
    ) { padding ->
        Column(
            modifier = Modifier.padding(padding).fillMaxSize()
        ) {
            Box(modifier = Modifier.weight(1f).fillMaxWidth()) {
                when {
                    isLoading -> CircularProgressIndicator(Modifier.align(Alignment.Center))
                    comments.isEmpty() -> Text(
                        "No comments yet. Start the discussion below.",
                        modifier = Modifier.align(Alignment.Center).padding(16.dp)
                    )
                    else -> LazyColumn(
                        contentPadding = PaddingValues(16.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        items(comments, key = { it.id }) { c ->
                            Card(modifier = Modifier.fillMaxWidth()) {
                                Column(modifier = Modifier.padding(12.dp)) {
                                    Text(c.authorName, fontWeight = FontWeight.Bold)
                                    Spacer(Modifier.height(4.dp))
                                    Text(c.body, style = MaterialTheme.typography.bodyMedium)
                                    Spacer(Modifier.height(4.dp))
                                    Text(
                                        c.createdAt.take(16).replace("T", " "),
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant
                                    )
                                }
                            }
                        }
                    }
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth().padding(12.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                OutlinedTextField(
                    value = draft,
                    onValueChange = { draft = it },
                    placeholder = { Text("Write a reply...") },
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )
                IconButton(
                    enabled = draft.isNotBlank(),
                    onClick = {
                        val text = draft.trim()
                        scope.launch {
                            try {
                                val res = RetrofitClient.api.addShareComment(
                                    shareId,
                                    CreateShareCommentRequest(text)
                                )
                                if (res.isSuccessful) {
                                    draft = ""
                                    reload()
                                }
                            } catch (_: Exception) {
                            }
                        }
                    }
                ) {
                    Icon(Icons.Default.Send, contentDescription = "Send")
                }
            }
        }
    }
}
