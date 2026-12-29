// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/ShareCommentModels.kt
package com.secure.codereviewer.data.api

import com.google.gson.annotations.SerializedName

data class CreateShareCommentRequest(
    val body: String
)

data class ShareCommentItem(
    val id: Int,
    @SerializedName("share_id")
    val shareId: Int,
    @SerializedName("user_id")
    val userId: Int,
    @SerializedName("author_name")
    val authorName: String,
    val body: String,
    @SerializedName("created_at")
    val createdAt: String
)

data class ShareCommentListResponse(
    @SerializedName("share_id")
    val shareId: Int,
    val comments: List<ShareCommentItem>
)
