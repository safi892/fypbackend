// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/repository/NoteRepository.kt
package com.secure.codereviewer.data.repository

import com.secure.codereviewer.data.api.CreateNoteRequest
import com.secure.codereviewer.data.api.NoteItem
import com.secure.codereviewer.data.api.RetrofitClient
import com.secure.codereviewer.data.api.UpdateNoteRequest
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class NoteRepository {
    suspend fun create(title: String, content: String, shareId: Int? = null): Result<NoteItem> =
        withContext(Dispatchers.IO) {
            try {
                val res = RetrofitClient.api.createNote(CreateNoteRequest(title, content, shareId))
                val body = res.body()
                if (res.isSuccessful && body != null) Result.success(body)
                else Result.failure(Exception(res.errorBody()?.string() ?: "Failed to save note"))
            } catch (e: Exception) {
                Result.failure(e)
            }
        }

    suspend fun list(shareId: Int? = null): Result<List<NoteItem>> =
        withContext(Dispatchers.IO) {
            try {
                val res = RetrofitClient.api.getNotes(shareId)
                val body = res.body()
                if (res.isSuccessful && body != null) Result.success(body.items)
                else Result.failure(Exception(res.errorBody()?.string() ?: "Failed to load notes"))
            } catch (e: Exception) {
                Result.failure(e)
            }
        }

    suspend fun update(id: Int, title: String, content: String): Result<NoteItem> =
        withContext(Dispatchers.IO) {
            try {
                val res = RetrofitClient.api.updateNote(id, UpdateNoteRequest(title, content))
                val body = res.body()
                if (res.isSuccessful && body != null) Result.success(body)
                else Result.failure(Exception(res.errorBody()?.string() ?: "Failed to update note"))
            } catch (e: Exception) {
                Result.failure(e)
            }
        }

    suspend fun delete(id: Int): Result<Unit> =
        withContext(Dispatchers.IO) {
            try {
                val res = RetrofitClient.api.deleteNote(id)
                if (res.isSuccessful) Result.success(Unit)
                else Result.failure(Exception("Failed to delete note"))
            } catch (e: Exception) {
                Result.failure(e)
            }
        }
}
