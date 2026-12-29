// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/ShareLikeModels.kt
package com.secure.codereviewer.data.api

import com.google.gson.annotations.SerializedName

data class ShareLikeResponse(
    @SerializedName("share_id")
    val shareId: Int,
    val liked: Boolean,
    val likes: Int
)
