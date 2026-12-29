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
