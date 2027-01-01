// ============================================================
// FILE: codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/CodeApiService.kt
//
// FIND (keep this existing closing line at the bottom of the interface):
//     @GET("quizzes/{id}/report/{studentId}/history")
//     suspend fun getStudentQuizHistory(
//         @Path("id") id: Int,
//         @Path("studentId") studentId: Int
//     ): Response<QuizSubmissionHistoryResponse>
//
// PASTE THE CODE BELOW RIGHT BEFORE the final `}` of `interface CodeApiService`:
// ============================================================

// Paste inside interface CodeApiService { ... } in:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/CodeApiService.kt

    @GET("shares/{id}/like")
    suspend fun getShareLike(
        @Path("id") id: Int
    ): Response<ShareLikeResponse>

    @POST("shares/{id}/like")
    suspend fun toggleShareLike(
        @Path("id") id: Int
    ): Response<ShareLikeResponse>
