// Paste inside interface CodeApiService { ... } in:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/CodeApiService.kt

    @DELETE("analyze/history/{id}")
    suspend fun deleteHistoryEntry(
        @Path("id") id: Int
    ): Response<ShareActionResponse>
