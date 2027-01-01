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

data class SetTagRequest(val tag: String)

    @POST("analyze/history/{id}/tag")
    suspend fun setHistoryTag(
        @Path("id") id: Int,
        @Body request: SetTagRequest
    ): Response<ShareActionResponse>

    @GET("analyze/history/by-tag")
    suspend fun getHistoryByTag(
        @Query("tag") tag: String
    ): Response<HistoryListResponse>
