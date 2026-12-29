// Paste inside interface CodeApiService { ... } in:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/CodeApiService.kt

    @PUT("auth/profile")
    suspend fun updateProfile(
        @Body request: UpdateProfileRequest
    ): Response<UpdateProfileResponse>
