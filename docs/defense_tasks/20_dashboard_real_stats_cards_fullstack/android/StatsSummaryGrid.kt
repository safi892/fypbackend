// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/dashboard/StatsSummaryGrid.kt
package com.secure.codereviewer.ui.screens.dashboard

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Code
import androidx.compose.material.icons.filled.Inbox
import androidx.compose.material.icons.filled.Send
import androidx.compose.material.icons.filled.Speed
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.secure.codereviewer.data.api.RetrofitClient
import com.secure.codereviewer.data.api.StatsSummaryResponse
import com.secure.codereviewer.ui.components.StatCard

@Composable
fun StatsSummaryGrid() {
    var stats by remember { mutableStateOf<StatsSummaryResponse?>(null) }

    LaunchedEffect(Unit) {
        try {
            val res = RetrofitClient.api.getStatsSummary()
            stats = res.body()
        } catch (_: Exception) {
        }
    }

    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            StatCard(
                title = "Analyses",
                value = (stats?.analyses ?: 0).toString(),
                icon = Icons.Default.Code,
                modifier = Modifier.weight(1f)
            )
            StatCard(
                title = "Optimized",
                value = (stats?.optimizations ?: 0).toString(),
                icon = Icons.Default.Speed,
                modifier = Modifier.weight(1f)
            )
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            StatCard(
                title = "Sent",
                value = (stats?.sharesSent ?: 0).toString(),
                icon = Icons.Default.Send,
                modifier = Modifier.weight(1f)
            )
            StatCard(
                title = "Received",
                value = (stats?.sharesReceived ?: 0).toString(),
                icon = Icons.Default.Inbox,
                modifier = Modifier.weight(1f)
            )
        }
    }
}
