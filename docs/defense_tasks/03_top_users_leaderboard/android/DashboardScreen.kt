package com.secure.codereviewer.ui.screens.dashboard

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Code
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.EmojiEvents
import androidx.compose.material.icons.filled.Quiz
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.secure.codereviewer.AppConfig
import com.secure.codereviewer.ui.components.*
import com.secure.codereviewer.ui.theme.CppThemePrimary
import com.secure.codereviewer.ui.theme.CppThemePrimarySubtle
import com.secure.codereviewer.ui.theme.CppThemeWarning
import com.secure.codereviewer.ui.theme.CppThemeWarningSubtle

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DashboardScreen(
    onNewAnalysis: () -> Unit,
    onOpenEditor: () -> Unit,
    onOpenFavorites: () -> Unit,
    onOpenShared: () -> Unit,
    onOpenSentShares: () -> Unit,
    onOpenQuizzes: () -> Unit = {},
    onOpenTopUsers: () -> Unit = {}
) {
    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(
                title = {
                    Text(
                        "C++ Code Reviewer",
                        style = MaterialTheme.typography.headlineSmall,
                        fontWeight = FontWeight.ExtraBold,
                        color = MaterialTheme.colorScheme.primary
                    )
                },
            )
        },
        containerColor = MaterialTheme.colorScheme.background
    ) { padding ->
        Column(
            modifier = Modifier
                .padding(padding)
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 24.dp),
            verticalArrangement = Arrangement.spacedBy(28.dp)
        ) {
            Spacer(modifier = Modifier.height(8.dp))
            WelcomeCard()

            Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
                SectionTitle("Overview")
                Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                    StatCard(
                        title = "Analyses",
                        value = "1,284",
                        icon = Icons.Default.Code,
                        modifier = Modifier.weight(1f)
                    )
                }
            }

            Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
                SectionTitle("Actions")
                Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                    ActionCard(
                        title = "Analyze",
                        icon = Icons.Default.Add,
                        onClick = onNewAnalysis,
                        modifier = Modifier.weight(1f),
                        gradientColors = listOf(Color(0xFF4A6CF7), Color(0xFF6C89FF))
                    )
                    ActionCard(
                        title = "Editor",
                        icon = Icons.Default.Edit,
                        onClick = onOpenEditor,
                        modifier = Modifier.weight(1f),
                        gradientColors = listOf(Color(0xFF1F2933), Color(0xFF52606D))
                    )
                }
            }

            if (AppConfig.SHOW_FAVORITES || AppConfig.SHOW_SHARES) {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    SectionTitle("Library")
                    if (AppConfig.SHOW_FAVORITES) {
                        DashboardLinkCard(
                            title = "Favourites",
                            subtitle = "Code you saved for later",
                            icon = Icons.Default.Star,
                            iconTint = CppThemeWarning,
                            iconBackground = CppThemeWarningSubtle,
                            onClick = onOpenFavorites
                        )
                    }
                    if (AppConfig.SHOW_SHARES) {
                        DashboardLinkCard(
                            title = "Shared with me",
                            subtitle = "Code other users sent you",
                            icon = Icons.Default.Share,
                            iconTint = CppThemePrimary,
                            iconBackground = CppThemePrimarySubtle,
                            onClick = onOpenShared
                        )
                        DashboardLinkCard(
                            title = "Shared by me",
                            subtitle = "Code you sent to other users",
                            icon = Icons.Default.Share,
                            iconTint = CppThemePrimary,
                            iconBackground = CppThemePrimarySubtle,
                            onClick = onOpenSentShares
                        )
                    }
                    DashboardLinkCard(
                        title = "Coding Quizzes",
                        subtitle = "Post questions, submit C++ & view reports",
                        icon = Icons.Default.Quiz,
                        iconTint = CppThemePrimary,
                        iconBackground = CppThemePrimarySubtle,
                        onClick = onOpenQuizzes
                    )
                    DashboardLinkCard(
                        title = "Top Users",
                        subtitle = "Most active C++ reviewers",
                        icon = Icons.Default.EmojiEvents,
                        iconTint = CppThemeWarning,
                        iconBackground = CppThemeWarningSubtle,
                        onClick = onOpenTopUsers
                    )
                }
            }

            Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
                SectionTitle("Recent Session")
                RecentActivityCard(onClick = onOpenEditor)
            }

            Spacer(modifier = Modifier.height(32.dp))
        }
    }
}
