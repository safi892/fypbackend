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

    // --- Notes Endpoints ---
    @POST("notes")
    suspend fun createNote(
        @Body request: CreateNoteRequest
    ): Response<NoteItem>

    @GET("notes")
    suspend fun getNotes(
        @Query("share_id") shareId: Int? = null
    ): Response<NoteListResponse>

    @PUT("notes/{id}")
    suspend fun updateNote(
        @Path("id") id: Int,
        @Body request: UpdateNoteRequest
    ): Response<NoteItem>

    @DELETE("notes/{id}")
    suspend fun deleteNote(
        @Path("id") id: Int
    ): Response<ShareActionResponse>
