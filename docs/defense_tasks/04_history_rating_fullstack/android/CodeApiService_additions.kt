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
