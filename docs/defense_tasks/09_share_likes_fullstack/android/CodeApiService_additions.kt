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
