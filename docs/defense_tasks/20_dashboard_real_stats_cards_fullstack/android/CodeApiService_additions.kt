// Paste inside interface CodeApiService { ... } in:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/CodeApiService.kt

    @GET("stats/summary")
    suspend fun getStatsSummary(): Response<StatsSummaryResponse>
