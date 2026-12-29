// Paste inside interface CodeApiService { ... } in:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/CodeApiService.kt

    @GET("analyze/history/search")
    suspend fun searchHistory(
        @Query("q") query: String,
        @Query("limit") limit: Int = 20
    ): Response<HistoryListResponse>
