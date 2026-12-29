# FYP Defense Live-Task Cheatsheet (100% Offline Copy-Paste Guide)

> **Project layout:**
> - **Backend (FastAPI + SQLite):** `/Volumes/Data/saffi/fyp_backend` (`app.db`)
> - **Frontend (Android Kotlin + Jetpack Compose + Retrofit):** `/Volumes/Data/saffi/codeReviewer`
> - **Swagger UI (test API offline):** `http://localhost:8000/docs`
> - **Android Emulator Base URL:** `http://10.0.2.2:8000/`

Every snippet below matches your **exact** project classes, imports, DB helpers (`get_db_lock`, `get_db_connection`), auth helper (`require_user`), `RetrofitClient.api`, and Compose theme.

---

## Quick Map: Where Everything Lives

### Backend (`fyp_backend/app/`)
| Layer | File | Purpose |
|---|---|---|
| DB Schema & Migrations | `app/core/database.py` | `CREATE TABLE IF NOT EXISTS ...` + `ALTER TABLE ...` |
| Auth Guard | `app/services/auth_service.py` | `require_user(authorization)` returns current `AuthUser` |
| Request/Response Models | `app/schemas/<feature>.py` | Pydantic `BaseModel` classes |
| DB Queries / Logic | `app/services/<feature>_service.py` | SQLite queries wrapped in `with get_db_lock():` |
| Endpoints | `app/routers/<feature>.py` | FastAPI `APIRouter` routes |
| Wire Router | `app/main.py` | `app.include_router(<feature>_router)` |

### Android Frontend (`codeReviewer/app/src/main/java/com/secure/codereviewer/`)
| Layer | File | Purpose |
|---|---|---|
| Retrofit Models | `data/api/<Feature>Models.kt` | Kotlin `data class` with `@SerializedName` |
| API Endpoints | `data/api/CodeApiService.kt` | `@GET` / `@POST` / `@DELETE` suspend functions |
| Network Calls | `data/repository/<Feature>Repository.kt` | Wraps `RetrofitClient.api` in `Result<T>` |
| Local Offline DB | `data/local/FavoritesDbHelper.kt` | Built-in Android SQLite (`SQLiteOpenHelper`) |
| Screens | `ui/screens/<feature>/<Feature>Screen.kt` | Jetpack Compose UI |
| Navigation | `ui/screens/MainApp.kt` | `enum class Screen` + `when (currentScreen)` |
| Dashboard Links | `ui/screens/dashboard/DashboardScreen.kt` | `DashboardLinkCard(...)` / `ActionCard(...)` / `StatCard(...)` |
| Bottom Tabs | `ui/components/AppBottomNavigation.kt` | Bottom nav bar items |

---

# PART A: FULL-STACK TASKS (Database + Backend + Android UI)

---

## Task 1: Add a Brand-New Feature Stored in DB (Notes / Comments / Feedback / Bookmarks)

**Supervisor might say:**
- *"Let users add a note / comment / feedback on a saved analysis (or share) and save it in the database."*
- *"Add a feature where users can save personal snippets / reports / bug reports to the database and view them in a list."*

> Replace `snippet_note` / `Note` with whatever name your supervisor asks for (e.g., `feedback`, `bookmark`, `comment`).

### Step 1 — Backend Table: `app/core/database.py`
Paste inside `initialize_database()` right before `connection.commit()`:
```python
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS user_notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    share_id INTEGER,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_user_notes_user
                ON user_notes (user_id, created_at)
                """
            )
```

### Step 2 — Backend Schema: `app/schemas/note.py` (new file)
```python
from pydantic import BaseModel, Field


class CreateNoteRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=5000)
    share_id: int | None = Field(default=None)


class NoteItem(BaseModel):
    id: int
    user_id: int
    title: str
    content: str
    share_id: int | None = None
    created_at: str


class NoteListResponse(BaseModel):
    items: list[NoteItem]
    total: int
```

### Step 3 — Backend Service: `app/services/note_service.py` (new file)
```python
from datetime import UTC, datetime

from fastapi import HTTPException

from app.core.database import get_db_connection, get_db_lock
from app.schemas.auth import AuthUser
from app.schemas.note import CreateNoteRequest, NoteItem


def create_note(user: AuthUser, payload: CreateNoteRequest) -> NoteItem:
    now = datetime.now(UTC).isoformat()
    with get_db_lock():
        with get_db_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO user_notes (user_id, title, content, share_id, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user.id, payload.title.strip(), payload.content.strip(), payload.share_id, now),
            )
            conn.commit()
            note_id = int(cursor.lastrowid) if cursor.lastrowid else 0

    return NoteItem(
        id=note_id,
        user_id=user.id,
        title=payload.title.strip(),
        content=payload.content.strip(),
        share_id=payload.share_id,
        created_at=now,
    )


def list_notes(user_id: int, share_id: int | None = None) -> list[NoteItem]:
    with get_db_lock():
        with get_db_connection() as conn:
            if share_id is not None:
                rows = conn.execute(
                    """
                    SELECT id, user_id, title, content, share_id, created_at
                    FROM user_notes
                    WHERE user_id = ? AND share_id = ?
                    ORDER BY id DESC
                    """,
                    (user_id, share_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, user_id, title, content, share_id, created_at
                    FROM user_notes
                    WHERE user_id = ?
                    ORDER BY id DESC
                    """,
                    (user_id,),
                ).fetchall()

    return [
        NoteItem(
            id=int(r["id"]),
            user_id=int(r["user_id"]),
            title=r["title"],
            content=r["content"],
            share_id=r["share_id"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


def delete_note(user_id: int, note_id: int) -> None:
    with get_db_lock():
        with get_db_connection() as conn:
            cur = conn.execute(
                "DELETE FROM user_notes WHERE id = ? AND user_id = ?",
                (note_id, user_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="Note not found")
```

### Step 4 — Backend Router: `app/routers/note.py` (new file)
```python
from fastapi import APIRouter, Depends, Header, Query

from app.core.security import bearer_scheme
from app.schemas.note import CreateNoteRequest, NoteItem, NoteListResponse
from app.services.auth_service import require_user
from app.services.note_service import create_note, delete_note, list_notes

router = APIRouter(prefix="/notes")


@router.post("", response_model=NoteItem, dependencies=[Depends(bearer_scheme)])
def add_note(
    payload: CreateNoteRequest,
    authorization: str | None = Header(default=None),
) -> NoteItem:
    user = require_user(authorization)
    return create_note(user, payload)


@router.get("", response_model=NoteListResponse, dependencies=[Depends(bearer_scheme)])
def get_notes(
    authorization: str | None = Header(default=None),
    share_id: int | None = Query(default=None),
) -> NoteListResponse:
    user = require_user(authorization)
    items = list_notes(user.id, share_id=share_id)
    return NoteListResponse(items=items, total=len(items))


@router.delete("/{note_id}", dependencies=[Depends(bearer_scheme)])
def remove_note(
    note_id: int,
    authorization: str | None = Header(default=None),
) -> dict[str, str]:
    user = require_user(authorization)
    delete_note(user.id, note_id)
    return {"message": "Note deleted"}
```

### Step 5 — Register Router: `app/main.py`
Add import:
```python
from app.routers.note import router as note_router
```
Add at the bottom of `app/main.py`:
```python
app.include_router(note_router)
```

### Step 6 — Android Models: `data/api/NoteModels.kt` (new file)
```kotlin
package com.secure.codereviewer.data.api

import com.google.gson.annotations.SerializedName

data class CreateNoteRequest(
    val title: String,
    val content: String,
    @SerializedName("share_id")
    val shareId: Int? = null
)

data class NoteItem(
    val id: Int,
    @SerializedName("user_id")
    val userId: Int,
    val title: String,
    val content: String,
    @SerializedName("share_id")
    val shareId: Int? = null,
    @SerializedName("created_at")
    val createdAt: String
)

data class NoteListResponse(
    val items: List<NoteItem>,
    val total: Int
)
```

### Step 7 — Android API Interface: `data/api/CodeApiService.kt`
Paste inside `interface CodeApiService { ... }`:
```kotlin
    // --- Notes Endpoints ---
    @POST("notes")
    suspend fun createNote(
        @Body request: CreateNoteRequest
    ): Response<NoteItem>

    @GET("notes")
    suspend fun getNotes(
        @Query("share_id") shareId: Int? = null
    ): Response<NoteListResponse>

    @DELETE("notes/{id}")
    suspend fun deleteNote(
        @Path("id") id: Int
    ): Response<ShareActionResponse>
```

### Step 8 — Android Repository: `data/repository/NoteRepository.kt` (new file)
```kotlin
package com.secure.codereviewer.data.repository

import com.secure.codereviewer.data.api.CreateNoteRequest
import com.secure.codereviewer.data.api.NoteItem
import com.secure.codereviewer.data.api.RetrofitClient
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
```

### Step 9 — Android Screen: `ui/screens/notes/NotesScreen.kt` (new file)
```kotlin
package com.secure.codereviewer.ui.screens.notes

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.secure.codereviewer.data.api.NoteItem
import com.secure.codereviewer.data.repository.NoteRepository
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun NotesScreen(onBack: () -> Unit) {
    val repo = remember { NoteRepository() }
    val scope = rememberCoroutineScope()

    var notes by remember { mutableStateOf<List<NoteItem>>(emptyList()) }
    var isLoading by remember { mutableStateOf(true) }
    var errorText by remember { mutableStateOf<String?>(null) }
    var showAddDialog by remember { mutableStateOf(false) }

    fun reload() {
        scope.launch {
            isLoading = true
            errorText = null
            repo.list()
                .onSuccess { notes = it }
                .onFailure { errorText = it.message }
            isLoading = false
        }
    }

    LaunchedEffect(Unit) { reload() }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("My Notes", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.Default.ArrowBack, contentDescription = "Back")
                    }
                }
            )
        },
        floatingActionButton = {
            FloatingActionButton(onClick = { showAddDialog = true }) {
                Icon(Icons.Default.Add, contentDescription = "Add Note")
            }
        }
    ) { padding ->
        Box(modifier = Modifier.padding(padding).fillMaxSize()) {
            when {
                isLoading -> CircularProgressIndicator(Modifier.align(Alignment.Center))
                errorText != null -> Text(
                    text = errorText ?: "Error",
                    color = MaterialTheme.colorScheme.error,
                    modifier = Modifier.align(Alignment.Center).padding(16.dp)
                )
                notes.isEmpty() -> Text(
                    text = "No notes saved yet. Tap + to add one.",
                    modifier = Modifier.align(Alignment.Center).padding(16.dp)
                )
                else -> LazyColumn(
                    contentPadding = PaddingValues(16.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    items(notes, key = { it.id }) { item ->
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Row(
                                modifier = Modifier.padding(16.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    Text(item.title, fontWeight = FontWeight.Bold)
                                    Spacer(Modifier.height(4.dp))
                                    Text(item.content, style = MaterialTheme.typography.bodyMedium)
                                    Spacer(Modifier.height(4.dp))
                                    Text(
                                        item.createdAt.take(10),
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant
                                    )
                                }
                                IconButton(onClick = {
                                    scope.launch {
                                        repo.delete(item.id).onSuccess { reload() }
                                    }
                                }) {
                                    Icon(Icons.Default.Delete, contentDescription = "Delete")
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (showAddDialog) {
        var title by remember { mutableStateOf("") }
        var content by remember { mutableStateOf("") }
        AlertDialog(
            onDismissRequest = { showAddDialog = false },
            title = { Text("Add Note") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = title,
                        onValueChange = { title = it },
                        label = { Text("Title") },
                        singleLine = true
                    )
                    OutlinedTextField(
                        value = content,
                        onValueChange = { content = it },
                        label = { Text("Content") },
                        minLines = 3
                    )
                }
            },
            confirmButton = {
                TextButton(
                    enabled = title.isNotBlank() && content.isNotBlank(),
                    onClick = {
                        scope.launch {
                            repo.create(title, content).onSuccess {
                                showAddDialog = false
                                reload()
                            }
                        }
                    }
                ) { Text("Save") }
            },
            dismissButton = {
                TextButton(onClick = { showAddDialog = false }) { Text("Cancel") }
            }
        )
    }
}
```

### Step 10 — Wire Navigation: `MainApp.kt` & `DashboardScreen.kt`
In `MainApp.kt`:
1. Add `Notes,` to `enum class Screen { ... }`.
2. Add import: `import com.secure.codereviewer.ui.screens.notes.NotesScreen`
3. In `when (currentScreen)`:
```kotlin
Screen.Notes -> NotesScreen(onBack = { currentScreen = Screen.Dashboard })
```
4. Pass callback into `DashboardScreen(...)`:
```kotlin
onOpenNotes = { currentScreen = Screen.Notes }
```
In `DashboardScreen.kt`:
1. Add parameter `onOpenNotes: () -> Unit = {}`
2. Inside the `Library` column:
```kotlin
DashboardLinkCard(
    title = "My Notes",
    subtitle = "Notes saved in the database",
    icon = Icons.Default.Edit,
    iconTint = CppThemePrimary,
    iconBackground = CppThemePrimarySubtle,
    onClick = onOpenNotes
)
```

---

## Task 2: Replace Hardcoded Dashboard Count (`"1,284"`) with Real DB Count

**Supervisor might say:**
- *"That number 1,284 on the Dashboard is fake. Show the real count from the database."*

**No backend change needed!** `GET /analyze/history` already returns `total`!

### Where to paste: `DashboardScreen.kt`
1. Add imports at top:
```kotlin
import androidx.compose.runtime.*
import com.secure.codereviewer.data.repository.CodeRepository
```
2. Inside `DashboardScreen(...)` right before `Scaffold(`:
```kotlin
    val codeRepository = remember { CodeRepository() }
    var analysisCount by remember { mutableStateOf("...") }
    LaunchedEffect(Unit) {
        codeRepository.getHistory(limit = 1, offset = 0)
            .onSuccess { analysisCount = it.total.toString() }
            .onFailure { analysisCount = "0" }
    }
```
3. Replace `"1,284"` inside `StatCard(...)` with `analysisCount`:
```kotlin
StatCard(
    title = "Analyses",
    value = analysisCount,
    icon = Icons.Default.Code,
    modifier = Modifier.weight(1f)
)
```

---

## Task 3: Wire the Existing Top Users Leaderboard Screen to Dashboard

**Supervisor might say:**
- *"Show the most active users / leaderboard in the app."*

**Already built in both backend (`GET /users/top`) and Android (`TopUsersScreen.kt`)!** You only need to add a button!

### Where to paste: `MainApp.kt`
Inside `Screen.Dashboard -> DashboardScreen(...)`:
```kotlin
onOpenTopUsers = { currentScreen = Screen.TopUsers }
```
### Where to paste: `DashboardScreen.kt`
1. Add parameter `onOpenTopUsers: () -> Unit = {}`.
2. Add inside the `Library` column:
```kotlin
DashboardLinkCard(
    title = "Top Users",
    subtitle = "Most active C++ reviewers",
    icon = Icons.Default.Star,
    iconTint = CppThemeWarning,
    iconBackground = CppThemeWarningSubtle,
    onClick = onOpenTopUsers
)
```

---

## Task 4: Add a New Column to an Existing Table (e.g., `rating` or `tag` on `code_shares` or `analysis_history`)

**Supervisor might say:**
- *"Add a rating (1–5) / status / tag field to history or shared code and store it in the database."*

### Step 1 — Safe SQLite Migration: `app/core/database.py`
Paste inside `initialize_database()` (safe even if `app.db` already has data!):
```python
            history_cols = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(analysis_history)").fetchall()
            }
            if "rating" not in history_cols:
                connection.execute(
                    "ALTER TABLE analysis_history ADD COLUMN rating INTEGER"
                )
```

### Step 2 — Add Endpoint to Update It: `app/routers/analyze.py`
```python
from pydantic import BaseModel, Field
from app.core.database import get_db_connection, get_db_lock


class UpdateRatingRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)


@router.post("/analyze/history/{entry_id}/rating", dependencies=[Depends(bearer_scheme)])
def rate_history_entry(
    entry_id: int,
    payload: UpdateRatingRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, int | str]:
    user = require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            cur = conn.execute(
                "UPDATE analysis_history SET rating = ? WHERE id = ? AND user_id = ?",
                (payload.rating, entry_id, user.id),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="History entry not found")
    return {"message": "Rating saved", "rating": payload.rating}
```

### Step 3 — Android Retrofit Call: `data/api/CodeApiService.kt`
```kotlin
data class UpdateRatingRequest(val rating: Int)

@POST("analyze/history/{id}/rating")
suspend fun rateHistoryEntry(
    @Path("id") id: Int,
    @Body request: UpdateRatingRequest
): Response<ShareActionResponse>
```

### Step 4 — Compose 5-Star Rating Row (paste inside any Card/Screen)
```kotlin
@Composable
fun RatingRow(currentRating: Int, onRate: (Int) -> Unit) {
    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        for (star in 1..5) {
            IconButton(onClick = { onRate(star) }) {
                Icon(
                    imageVector = Icons.Default.Star,
                    contentDescription = "Rate $star",
                    tint = if (star <= currentRating) CppThemeWarning
                    else MaterialTheme.colorScheme.outline
                )
            }
        }
    }
}
```

---

## Task 5: Delete a Saved History Entry (Backend + UI with Confirmation Dialog)

**Supervisor might say:**
- *"Allow users to delete an item from their Analysis History and remove it from the database."*

### Step 1 — Backend Endpoint: `app/routers/analyze.py`
```python
@router.delete("/analyze/history/{entry_id}", dependencies=[Depends(bearer_scheme)])
def delete_history_entry(
    entry_id: int,
    authorization: str | None = Header(default=None),
) -> dict[str, str]:
    user = require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            cur = conn.execute(
                "DELETE FROM analysis_history WHERE id = ? AND user_id = ?",
                (entry_id, user.id),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="History entry not found")
    return {"message": "Deleted"}
```

### Step 2 — Android API: `data/api/CodeApiService.kt`
```kotlin
    @DELETE("analyze/history/{id}")
    suspend fun deleteHistoryEntry(
        @Path("id") id: Int
    ): Response<ShareActionResponse>
```

### Step 3 — Android Confirmation Dialog (paste inside `HistoryScreen.kt`)
```kotlin
var pendingDeleteId by remember { mutableStateOf<Int?>(null) }

// On the card, add a trash icon button:
IconButton(onClick = { pendingDeleteId = item.id }) {
    Icon(Icons.Default.Delete, contentDescription = "Delete")
}

// At the bottom of HistoryScreen:
pendingDeleteId?.let { idToDelete ->
    AlertDialog(
        onDismissRequest = { pendingDeleteId = null },
        title = { Text("Delete analysis?") },
        text = { Text("This will permanently remove it from the database.") },
        confirmButton = {
            TextButton(onClick = {
                scope.launch {
                    val res = RetrofitClient.api.deleteHistoryEntry(idToDelete)
                    if (res.isSuccessful) viewModel.refresh()
                    pendingDeleteId = null
                }
            }) { Text("Delete") }
        },
        dismissButton = {
            TextButton(onClick = { pendingDeleteId = null }) { Text("Cancel") }
        }
    )
}
```

---

## Task 6: Search Saved History from the Database (`GET /analyze/history?q=...`)

**Supervisor might say:**
- *"Add a search bar that searches saved records in the database."*

### Backend Query Change: `app/services/history_service.py`
Replace the `SELECT` inside `list_history(...)` when you pass `query: str | None = None`:
```python
def search_history(user_id: int, query: str) -> list[HistoryEntry]:
    pattern = f"%{query.strip()}%"
    with get_db_lock():
        with get_db_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, input_code, commented_code, explanation, source, created_at,
                       optimized_code, optimization_verified, speedup, optimization_note
                FROM analysis_history
                WHERE user_id = ?
                  AND (input_code LIKE ? OR explanation LIKE ? OR commented_code LIKE ?)
                ORDER BY id DESC
                LIMIT 50
                """,
                (user_id, pattern, pattern, pattern),
            ).fetchall()
    return [
        HistoryEntry(
            id=int(r["id"]),
            input_code=r["input_code"],
            commented_code=r["commented_code"],
            explanation=r["explanation"],
            source=r["source"],
            created_at=r["created_at"],
            optimized_code=r["optimized_code"],
            optimization_verified=bool(r["optimization_verified"]) if r["optimization_verified"] is not None else None,
            speedup=float(r["speedup"]) if r["speedup"] is not None else None,
            optimization_note=r["optimization_note"],
        )
        for r in rows
    ]
```

---

## Task 7: Add a New Field to User Registration (e.g., `roll_number` / `phone` / `role`)

**Supervisor might say:**
- *"Add a Student Roll Number (or Phone Number / Role) field to Signup and save it in the users table."*

### Step 1 — `app/core/database.py` (inside `initialize_database()`)
```python
            if "roll_number" not in user_cols:
                connection.execute("ALTER TABLE users ADD COLUMN roll_number TEXT")
```
### Step 2 — `app/schemas/auth.py`
Add to `RegisterRequest` and `AuthUser`:
```python
    roll_number: str | None = Field(default=None, max_length=50)
```
### Step 3 — `app/services/auth_service.py`
- In `register_user(...)`: add `roll_number` to the `INSERT INTO users (..., roll_number)` query and pass `payload.roll_number`.
- In `AuthUser(...)` constructor responses: pass `roll_number=row["roll_number"]`.
### Step 4 — Android `data/api/AuthModels.kt`
Add to `RegisterRequest` and `AuthUser`:
```kotlin
    @SerializedName("roll_number")
    val rollNumber: String? = null
```
### Step 5 — Android `ui/screens/welcome/SignupScreen.kt`
Add state:
```kotlin
var rollNumber by remember { mutableStateOf("") }
```
Add text field right below the Email field:
```kotlin
OutlinedTextField(
    value = rollNumber,
    onValueChange = { rollNumber = it },
    label = { Text("Roll Number") },
    singleLine = true,
    modifier = Modifier.fillMaxWidth()
)
```
Pass `rollNumber` into the `authRepository.register(...)` call.

---

## Task 8: Add a "Share This Saved Code" Button on History / Any Existing Item

**Supervisor might say:**
- *"Let the user share a saved code directly from History (or Documentation) to another user."*

**Reuse the existing `ShareCodeDialog`!** (Already built and stores in `code_shares` table!)

### Where to paste: Inside any Compose screen (e.g. `HistoryScreen.kt` or `FavoritesScreen.kt`)
```kotlin
import com.secure.codereviewer.ui.screens.share.ShareCodeDialog

var shareTarget by remember { mutableStateOf<HistoryUiItem?>(null) }

// On each row/card:
IconButton(onClick = { shareTarget = item }) {
    Icon(Icons.Default.Share, contentDescription = "Share code")
}

// Bottom of the screen composable:
shareTarget?.let { item ->
    ShareCodeDialog(
        title = item.title,
        code = item.inputCode,
        explanation = item.explanation,
        commentedCode = item.commentedCode,
        onDismiss = { shareTarget = null },
        onShared = {
            shareTarget = null
            // Optional Toast: "Code shared successfully!"
        }
    )
}
```
> Note: `ShareCodeDialog` calls `POST /shares` (saves in `code_shares` table with `explanation` and `commented_code`).

---

## Task 9: User-to-User Like / Upvote / Reaction on Shared Code (Stored in DB)

**Supervisor might say:**
- *"Allow a user to like/upvote a shared code snippet and save the like count in the database."*

### Step 1 — `app/core/database.py`
```python
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS share_likes (
                    share_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (share_id, user_id),
                    FOREIGN KEY (share_id) REFERENCES code_shares (id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                )
                """
            )
```
### Step 2 — `app/routers/share.py`
```python
from datetime import UTC, datetime
from app.core.database import get_db_connection, get_db_lock


@router.post("/{share_id}/like", dependencies=[Depends(bearer_scheme)])
def toggle_share_like(
    share_id: int,
    authorization: str | None = Header(default=None),
) -> dict[str, int | bool]:
    user = require_user(authorization)
    now = datetime.now(UTC).isoformat()
    with get_db_lock():
        with get_db_connection() as conn:
            existing = conn.execute(
                "SELECT 1 FROM share_likes WHERE share_id = ? AND user_id = ?",
                (share_id, user.id),
            ).fetchone()
            if existing:
                conn.execute(
                    "DELETE FROM share_likes WHERE share_id = ? AND user_id = ?",
                    (share_id, user.id),
                )
                liked = False
            else:
                conn.execute(
                    "INSERT INTO share_likes (share_id, user_id, created_at) VALUES (?, ?, ?)",
                    (share_id, user.id, now),
                )
                liked = True
            conn.commit()
            count_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM share_likes WHERE share_id = ?",
                (share_id,),
            ).fetchone()
            count = int(count_row["cnt"]) if count_row else 0
    return {"share_id": share_id, "liked": liked, "likes": count}
```
### Step 3 — Android `data/api/CodeApiService.kt`
```kotlin
data class ShareLikeResponse(
    @SerializedName("share_id") val shareId: Int,
    val liked: Boolean,
    val likes: Int
)

@POST("shares/{id}/like")
suspend fun toggleShareLike(
    @Path("id") id: Int
): Response<ShareLikeResponse>
```

---

# PART B: FRONTEND-ONLY TASKS (Android Jetpack Compose)

---

## Task 10: Client-Side Search Bar & Filter Chips on Any List

**Supervisor might say:**
- *"Add a search box to filter the list as the user types."*

Paste inside any screen that has a `val items: List<MyItem>`:
```kotlin
var searchQuery by remember { mutableStateOf("") }
val filteredItems = remember(items, searchQuery) {
    if (searchQuery.isBlank()) items
    else items.filter {
        it.title.contains(searchQuery, ignoreCase = true)
    }
}

OutlinedTextField(
    value = searchQuery,
    onValueChange = { searchQuery = it },
    label = { Text("Search...") },
    leadingIcon = { Icon(Icons.Default.Search, contentDescription = null) },
    trailingIcon = {
        if (searchQuery.isNotEmpty()) {
            IconButton(onClick = { searchQuery = "" }) {
                Icon(Icons.Default.Close, contentDescription = "Clear")
            }
        }
    },
    singleLine = true,
    modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)
)
```
Then pass `filteredItems` instead of `items` to `LazyColumn { items(filteredItems) { ... } }`.

---

## Task 11: Filter Chips (e.g., All / Optimized / Unread)

```kotlin
var selectedFilter by remember { mutableStateOf("All") }
val filters = listOf("All", "Optimized", "Plain")

Row(
    horizontalArrangement = Arrangement.spacedBy(8.dp),
    modifier = Modifier.padding(horizontal = 16.dp)
) {
    filters.forEach { label ->
        FilterChip(
            selected = selectedFilter == label,
            onClick = { selectedFilter = label },
            label = { Text(label) }
        )
    }
}
```

---

## Task 12: Copy Code to Clipboard + Android Native Share Sheet

```kotlin
import android.content.Intent
import android.widget.Toast
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.AnnotatedString

val context = LocalContext.current
val clipboard = LocalClipboardManager.current

// Copy button
IconButton(onClick = {
    clipboard.setText(AnnotatedString(codeText))
    Toast.makeText(context, "Copied to clipboard", Toast.LENGTH_SHORT).show()
}) {
    Icon(Icons.Default.ContentCopy, contentDescription = "Copy")
}

// OS Share Sheet button (WhatsApp, Email, Notes, etc.)
IconButton(onClick = {
    val sendIntent = Intent().apply {
        action = Intent.ACTION_SEND
        putExtra(Intent.EXTRA_TEXT, codeText)
        type = "text/plain"
    }
    context.startActivity(Intent.createChooser(sendIntent, "Share Code"))
}) {
    Icon(Icons.Default.Share, contentDescription = "Share")
}
```

---

## Task 13: Add a New Bottom Navigation Tab

### File 1: `ui/components/AppBottomNavigation.kt`
Add one `Triple(...)` line to `val items = listOf(...)`:
```kotlin
Triple(Screen.Shared, "Shared", Icons.Default.Share),
```
### File 2: `ui/screens/MainApp.kt`
Add `Screen.Shared` to `val showBottomBar = currentScreen in listOf(...)`:
```kotlin
    val showBottomBar = currentScreen in listOf(
        Screen.Dashboard,
        Screen.History,
        Screen.Shared,
        Screen.Editor,
        Screen.Settings
    )
```

---

## Task 14: Add a Toggle / Preference Saved Locally (No Backend Needed)

Paste inside `SettingsScreen.kt`:
```kotlin
val context = LocalContext.current
val prefs = remember { context.getSharedPreferences("app_prefs", android.content.Context.MODE_PRIVATE) }
var autoCommentEnabled by remember { mutableStateOf(prefs.getBoolean("auto_comment", true)) }

SettingsToggleItem(
    icon = Icons.Default.Code,
    title = "Auto-add docstrings",
    subtitle = "Remembered locally on device",
    checked = autoCommentEnabled,
    onCheckedChange = { enabled ->
        autoCommentEnabled = enabled
        prefs.edit().putBoolean("auto_comment", enabled).apply()
    }
)
```

---

## Task 15: Offline SQLite Snippet / Bookmark Table (Android Only)

Already built in `data/local/FavoritesDbHelper.kt`! Reuse it directly in ANY screen:
```kotlin
val context = LocalContext.current
val db = remember { FavoritesDbHelper(context) }

// Save offline
db.insert(title = "solution.cpp", language = "cpp", code = codeText)

// Read all offline
val savedList = db.getAll()

// Check if already saved
val starred = db.isFavorite(codeText)

// Delete
db.delete(id)
```

---

## Task 16: Simple Empty State / Loading / Error Card Helper

```kotlin
when {
    isLoading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        CircularProgressIndicator()
    }
    errorMessage != null -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Text(errorMessage!!, color = MaterialTheme.colorScheme.error)
            Spacer(Modifier.height(8.dp))
            Button(onClick = { /* retry */ }) { Text("Retry") }
        }
    }
    items.isEmpty() -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        Text("Nothing here yet.", color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}
```

---

# PART C: OFFLINE COMMANDS & DEBUGGING CHECKLIST

## Start Backend Server
```bash
# macOS / Linux
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Windows (CMD in fyp_backend folder)
run.bat
```

## Inspect SQLite Database (`app.db`) Quickly (No GUI Tool Needed)
```bash
python3 -c "import sqlite3; c=sqlite3.connect('app.db'); print([r[0] for r in c.execute(\"SELECT name FROM sqlite_master WHERE type='table'\")])"
```
Print last 5 rows of any table (e.g. `code_shares`):
```bash
python3 -c "import sqlite3; c=sqlite3.connect('app.db'); [print(r) for r in c.execute('SELECT * FROM code_shares ORDER BY id DESC LIMIT 5')]"
```

## Test Authenticated Endpoint via `curl`
```bash
# 1. Login and copy the token
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"yourpassword"}'

# 2. Call any protected endpoint
curl http://localhost:8000/notes \
  -H "Authorization: Bearer PASTE_TOKEN_HERE"
```

## Common Errors & Instant Fixes
| Symptom | Fix |
|---|---|
| `404 Not Found` on new backend route | Forgot `app.include_router(your_router)` in `app/main.py` or server didn't reload. |
| `sqlite3.OperationalError: no such column` | Restart FastAPI server so `initialize_database()` runs your `ALTER TABLE` migration. |
| `401 Unauthorized` on Android | User isn't logged in, or token expired. Log out and log back in. |
| Android gets `null` for a Kotlin field | JSON is `snake_case` (`created_at`). Add `@SerializedName("created_at")` in `*Models.kt`. |
| New screen doesn't open | Forgot to add it to `enum class Screen` or `when (currentScreen)` in `MainApp.kt`. |
| Backend works on PC browser but not phone | Use `--host 0.0.0.0`, and set emulator URL to `http://10.0.2.2:8000/` (or phone to PC's Wi-Fi/hotspot IP). |
