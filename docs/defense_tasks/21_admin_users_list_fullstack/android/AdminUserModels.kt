// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/AdminUserModels.kt
package com.secure.codereviewer.data.api

import com.google.gson.annotations.SerializedName

data class AdminUserItem(
    val id: Int,
    val name: String,
    val email: String,
    @SerializedName("analyze_count")
    val analyzeCount: Int,
    @SerializedName("optimize_count")
    val optimizeCount: Int,
    @SerializedName("created_at")
    val createdAt: String
)

data class AdminUsersResponse(
    val users: List<AdminUserItem>,
    val total: Int
)
