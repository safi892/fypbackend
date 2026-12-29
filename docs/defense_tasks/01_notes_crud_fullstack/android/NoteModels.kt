// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/NoteModels.kt
package com.secure.codereviewer.data.api

import com.google.gson.annotations.SerializedName

data class CreateNoteRequest(
    val title: String,
    val content: String,
    @SerializedName("share_id")
    val shareId: Int? = null
)

data class UpdateNoteRequest(
    val title: String,
    val content: String
)

data class NoteItem(
    val id: Int,
    @SerializedName("user_id")
    val userId: Int,
    val title: String,
    val content: String,
    @SerializedName("share_id")
    val shareId: Int? = null,
    @SerializedName("created_at")
    val createdAt: String
)

data class NoteListResponse(
    val items: List<NoteItem>,
    val total: Int
)
