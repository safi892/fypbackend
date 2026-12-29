// Paste inside interface CodeApiService { ... } in:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/CodeApiService.kt

    @GET("admin/users")
    suspend fun getAllUsers(): Response<AdminUsersResponse>
