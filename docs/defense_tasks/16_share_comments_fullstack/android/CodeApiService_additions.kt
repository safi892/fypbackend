// Paste inside interface CodeApiService { ... } in:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/CodeApiService.kt

    @GET("shares/{id}/comments")
    suspend fun getShareComments(
        @Path("id") shareId: Int
    ): Response<ShareCommentListResponse>

    @POST("shares/{id}/comments")
    suspend fun addShareComment(
        @Path("id") shareId: Int,
        @Body request: CreateShareCommentRequest
    ): Response<ShareCommentItem>
