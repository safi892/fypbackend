// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/ProfileModels.kt
package com.secure.codereviewer.data.api

data class UpdateProfileRequest(
    val name: String
)

data class UpdateProfileResponse(
    val id: Int,
    val name: String,
    val email: String,
    val message: String
)
