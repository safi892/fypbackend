// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/RatingModels.kt
package com.secure.codereviewer.data.api

import com.google.gson.annotations.SerializedName

data class UpdateRatingRequest(
    val rating: Int
)

data class RatingResponse(
    @SerializedName("entry_id")
    val entryId: Int,
    val rating: Int,
    val message: String
)
