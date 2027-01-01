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

    @POST("analyze/history/{id}/rating")
    suspend fun rateHistoryEntry(
        @Path("id") id: Int,
        @Body request: UpdateRatingRequest
    ): Response<RatingResponse>

    @GET("analyze/history/{id}/rating")
    suspend fun getHistoryRating(
        @Path("id") id: Int
    ): Response<RatingResponse>
