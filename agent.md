# AGENT.md — `fyp_backend` Complete Project Guide

Single-file reference for AI models (including small local models) to understand the entire backend without reading every file.

## 1. What This Project Is

FastAPI backend (`app.main:app`, port `8000`) for a C++ code-review Android app and built-in browser playground (`app/web/`).
- Analyzes C++ code (line-anchored comments, explanation, syntax/defect checks, optional Roman Urdu).
- Optimizes C++ code (compiles and executes candidate vs original to verify equivalence).
- Supports auth/sessions, history, response caching, multi-file duplicate removal, top-users leaderboard, in-place code sharing with edit history, and teacher coding quizzes with automated compile + AST/custom-rule reports.
- Model training lives in a **separate repo** (`/Volumes/Data/fyp8th_clean`). This repo is API, schemas, auth, SQLite, deterministic checks, and serving.

## 2. Two-Process Runtime & Key Config

- **API process:** `uvicorn app.main:app` on port `8000` (override with `PORT`).
- **Model server:** `llama-server` on port `8081` holding the GGUF model. The API calls `/completion` over `urllib` (no Python ML deps needed for the GGUF path).
- **Config file:** `app/core/config.py` (reads `.env`).
  - `MODEL_BACKEND`: `cpp_reviewer_gguf` (aliases `qwen_gguf`, `llm_gguf`) is current; `codet5` is legacy (optional extra). If `llama-server` is down, falls back to CodeT5.
  - `DB_PATH`: SQLite file path (default `app.db`, not in git).
  - `LLAMA_TIMEOUT`: `None` (no timeout).
  - `SESSION_TTL_HOURS`: `0` (non-expiring sessions).
  - `ROMAN_URDU_MODEL_PATH`: overrides `models/roman-model/t5-stage2-c`.
- **C++ compiler:** Optional but recommended. Discovered by `app/core/compiler.py` (`CXX` env var, then `c++`, `g++`, `clang++`, `cl.exe`, `cl`). On Windows, prefer MinGW-w64 `g++` because Tier 1 defect warnings skip MSVC.

## 3. Commands

```bash
uv sync                                  # core deps
uv sync --extra codet5                   # +2 GB: legacy CodeT5 & Roman Urdu T5
./run_model_server.sh --bg               # start llama.cpp on :8081 (--status/--stop)
./runserver.sh                           # start|stop|restart|status|logs API on :8000
curl -s localhost:8000/ready | python3 -m json.tool

.venv/bin/python -m pytest -q -p no:warnings
.venv/bin/python -m pytest tests/test_quiz.py -v
.venv/bin/python -m ruff check app       # ANN annotations required, line len 100
.venv/bin/python -m mypy app             # 6 pre-existing errors (don't treat as regressions)
```

Pre-existing mypy errors: `equivalence.py:143`, `qwen_service.py:134`, `health.py:73,78`, `model_service.py:64,66`.
Tests stub model HTTP calls except `test_analyze_endpoint.py`. Compiler tests skip when no C++ compiler is found.

## 4. Directory & File Map

```text
app/
├── main.py                  # FastAPI app, CORS (*), mounts /static -> app/web/, GET /, GET /health, startup DB init, includes all 5 routers
├── core/
│   ├── config.py            # Environment settings (.env)
│   ├── compiler.py          # Portable C++17 compiler discovery & command builders (GNU/Clang/MSVC)
│   ├── database.py          # SQLite connection, _DB_LOCK, initialize_database(), idempotent migrations, cache/stats helpers
│   └── security.py          # Password hashing (salt+hash), bearer_scheme
├── routers/                 # HTTP layer only: parse request, call require_user(), delegate to services
│   ├── analyze.py           # /defects, /validate-code, /analyze, /optimize, /analyze/history, /deduplicate, /users/top
│   ├── auth.py              # /auth/*
│   ├── health.py            # /ready
│   ├── quiz.py              # /quizzes/*
│   └── share.py             # /shares/*
├── schemas/                 # Pydantic v2 request/response models (one file per domain)
│   ├── analyze.py           # Analyze/Optimize/Defects/Validation schemas
│   ├── auth.py              # Register/Login/AuthResponse/User
│   ├── history.py           # History list/detail schemas
│   ├── quiz.py              # Quiz create/submit/report/history schemas
│   └── share.py             # Share create/return/list/stats/history schemas
├── services/                # Business logic (single-purpose per file)
│   ├── analyzer.py          # Tree-sitter static C++ analyzer (functions, loops, recursion, complexity facts)
│   ├── auth_service.py      # Register, login, logout, require_user(authorization: str | None) -> AuthUser
│   ├── change_explanation.py# Explains optimization diff lines using defect_checks reasons
│   ├── comment_service.py   # Orchestrates line comments; bypasses repair when verified=True
│   ├── cpp_review_service.py# Prompts & calls llama-server for GGUF review and optimization
│   ├── deduplication_service.py # Multi-file Tree-sitter AST Type-2 clone detection & removal (brace-block fallback)
│   ├── diff_service.py      # Line diffs between old/new code
│   ├── documentation_service.py # Structured per-function docblocks
│   ├── explanation_service.py   # Purpose/Input/Output/Algorithm summary (strips complexity publicly)
│   ├── function_extractor.py    # Extracts C++ function ranges for per-function breakdown
│   ├── history_service.py   # Saves/lists user analysis_history
│   ├── model_service.py     # Engine switch (MODEL_BACKEND): GGUF vs legacy CodeT5
│   ├── optimization_service.py  # Coordinates optimization candidates & equivalence results
│   ├── quiz_rule_checker.py # Deterministic Tree-sitter AST + custom include:/exclude: rule checker
│   ├── quiz_service.py      # Quiz CRUD, submit (compile + rules), history recording, teacher report + duplicate check
│   ├── qwen_service.py      # Low-level HTTP client for llama-server /completion
│   ├── review_service.py    # Computes needs_review & review_reasons
│   ├── share_service.py     # Send/inbox/sent/read/in-place return/update history/soft-delete shares
│   └── translation_service.py   # Roman Urdu T5 translator (masks code placeholders, falls back to English/frames)
├── model_processing/        # Deterministic code/text machinery (no HTTP/DB)
│   ├── anchors.py           # Relocates model comments by quoted text (line #s unreliable), rejects bad comments
│   ├── autofix.py           # Small deterministic C++ fixes
│   ├── code_formatting.py   # Formatting helpers
│   ├── comment_rules.py     # Rule-based fallback comments
│   ├── comment_validation.py# AST checks refuting false iteration/recursion/identifier claims
│   ├── defect_checks.py     # Tier 1 compiler (-Wall -Wextra), Tier 2 cppcheck, Tier 3 AST, Tier 4 run timeout
│   ├── equivalence.py       # Compiles & runs original vs optimized C++ on generated inputs
│   ├── explanation_rules.py # Rule-based fallback explanations
│   ├── frames.py            # Legacy Roman Urdu frame translator
│   ├── function_comments.py # Attaches docblocks to functions
│   ├── masking.py           # Masks/restores code tokens during translation
│   ├── repair.py            # Repairs malformed model output
│   ├── statement_comments.py# Statement-level comment helpers
│   └── syntax_check.py      # Compiler syntax gate (skips cleanly if no compiler)
├── parsers/
│   ├── cpp_parser.py        # Tree-sitter C++ wrapper (parse, iter_descendants, node_text)
│   └── cpp_chunking.py      # Splits long files into line-range chunks before model calls
├── utils/text.py            # Shared string helpers
└── web/                     # Browser testing UI served at GET / (index.html, app.js, style.css)
```

## 5. API Endpoints

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/` | No | Browser playground (`app/web/index.html`) |
| `GET` | `/health` | No | Cheap liveness probe (`{"status": "ok"}`) |
| `GET` | `/ready` | No | Checks DB, model server, compiler |
| `POST` | `/auth/register` | No | Create user (requires `name`, `email`, `password`, `confirm_password`) |
| `POST` | `/auth/login` | No | Login, returns bearer `token` + `user` |
| `GET` | `/auth/me` | Bearer | Current user info |
| `POST` | `/auth/logout` | Bearer | Delete session token |
| `POST` | `/analyze` | Optional | Comment, explain, document C++ code. Public response filtered to `input_code`, `commented_code`, `explanation`, `needs_review`, `review_reasons`, `functions`. Uses SHA-256 `response_cache`. Increments `analyze_count` when logged in. |
| `POST` | `/optimize` | Optional | Rewrite + compile/run verify faster C++. Uses SHA-256 `response_cache`. Increments `optimize_count` when logged in. |
| `POST` | `/defects` | No | Run deterministic defect tiers (1 compiler, 2 cppcheck, 3 AST, 4 timeout) |
| `POST` | `/validate-code` | No | Quick code validity/compile check |
| `GET` | `/analyze/history` | Bearer | Paginated user history |
| `GET` | `/analyze/history/{entry_id}` | Bearer | Single history entry |
| `POST` | `/deduplicate` | No | Multi-file Tree-sitter AST Type-2 duplicate detection & removal |
| `GET` | `/users/top` | No | Leaderboard (`?sort_by=total\|optimize\|analyze&limit=10`) |
| `POST` | `/shares` | Bearer | Send code snippet to `recipient_id` (optional `title`) |
| `GET` | `/shares/recipients` | Bearer | List other users (optional `?q=name`) |
| `GET` | `/shares/stats` | Bearer | Distinct sender/recipient & share counts |
| `GET` | `/shares/inbox` | Bearer | Shares received by caller (paginated) |
| `GET` | `/shares/sent` | Bearer | Shares sent by caller (paginated) |
| `POST` | `/shares/{share_id}/read` | Bearer | Recipient marks share as read |
| `POST` | `/shares/{share_id}/return` | Bearer | Update share **in place** + append to `code_share_updates` (both sender & recipient allowed) |
| `GET` | `/shares/{share_id}/history` | Bearer | Edit history for a share (sender or recipient only) |
| `DELETE` | `/shares/{share_id}` | Bearer | Soft-delete caller's side; hard-deletes row when both sides delete |
| `POST` | `/quizzes` | Bearer | Teacher creates quiz with `required_rules`, `student_ids`, `allow_resubmit` |
| `GET` | `/quizzes/created` | Bearer | Quizzes created by caller |
| `GET` | `/quizzes/assigned` | Bearer | Quizzes assigned to caller |
| `GET` | `/quizzes/{quiz_id}` | Bearer | Quiz detail + caller's latest submission |
| `POST` | `/quizzes/{quiz_id}/submit` | Bearer | Submit C++ solution (compile check + rule check; returns 409 if `!allow_resubmit` & already submitted) |
| `GET` | `/quizzes/{quiz_id}/report` | Bearer | Teacher report: counts, passing/errors, pending students, cross-student duplicate matches |
| `GET` | `/quizzes/{quiz_id}/report/{student_id}/history` | Bearer | Teacher views all submission attempts for a student (newest first) |

## 6. SQLite Schema (`app/core/database.py`)

All tables are created in `initialize_database()` with `_DB_LOCK` and idempotent `ALTER TABLE` checks.

- `users`: `id, name, email (UNIQUE), password_salt, password_hash, created_at, analyze_count, optimize_count`
- `sessions`: `id, user_id, token (UNIQUE), created_at, expires_at`
- `analysis_history`: `id, user_id, input_code, commented_code, explanation, source, created_at, optimized_code, optimization_verified, speedup, optimization_note`
- `code_shares`: `id, sender_id, recipient_id, title, language, code, note, explanation, commented_code, created_at, read_at, deleted_by_sender, deleted_by_recipient, parent_share_id, returned_at`
- `code_share_updates`: `id, share_id, updated_by, code, note, created_at`
- `response_cache`: `id, endpoint, code_hash, response_json, created_at` — `UNIQUE(endpoint, code_hash)`
- `quizzes`: `id, teacher_id, title, description, required_rules_json, allow_resubmit, created_at`
- `quiz_assignments`: `quiz_id, student_id, assigned_at` — `PRIMARY KEY(quiz_id, student_id)`
- `quiz_submissions`: `id, quiz_id, student_id, file_name, code, compiles, compile_error, rules_passed_json, rules_failed_json, rule_details_json, is_passing, attempt_count, submitted_at` — `UNIQUE(quiz_id, student_id)`
- `quiz_submission_history`: `id, quiz_id, student_id, attempt_number, file_name, code, compiles, compile_error, rules_passed_json, rules_failed_json, is_passing, submitted_at`

## 7. Core Workflows & Invariants

- **`/analyze` pipeline:**
  `static_analyze` → `model_service.run_model` (chunked GGUF via `llama-server` or legacy CodeT5) → anchor relocation & AST validation → `comment_service` / `explanation_service` / `review_service` / `documentation_service` → syntax gate (skipped if anchored) → `diff_service` (if `old_code`) → `translation_service` (if `roman_urdu`) → `record_history`.
- **Anchoring invariant (`anchors.py`):** The model returns `{line, code, comment}` records, never rewritten source. Line numbers are unreliable (~25–43%), quotes are reliable (~100%). Comments are relocated by quoted line, bogus/refuted comments are dropped (`comment_validation.py`), and `commented_code` is always the user's verbatim lines plus `// comment`.
- **`/optimize` fail-closed invariant:** `verified: true` only when execution equivalence passes against original. If the compiler is absent or equivalence cannot be proven, `verified: false` (check `changed` and `note`).
- **Quiz rules (`quiz_rule_checker.py`):**
  - 9 built-in AST/regex rules: `recursion`, `no_loops`, `linked_list`, `bst`, `array`, `vector`, `stack`, `queue`, `map`.
  - `_RULE_ALIASES` maps common spellings (e.g. `"arrays"` → `"array"`, `"linked list"` → `"linked_list"`, `"binary search tree"` → `"bst"`).
  - Custom rules: `include:<term>` (or plain term) requires `<term>` outside comments; `exclude:<term>` forbids `<term>` outside comments. Whole-word case-insensitive regex for `\w+` terms.
- **Database pattern:** `app/core/database.py` defines `_DB_LOCK` internally and exports `get_db_lock() -> threading.Lock` and `get_db_connection() -> sqlite3.Connection`. External routers/services should use `with get_db_lock():` (not `with _DB_LOCK:`), always call `conn.commit()` after writes, and run compiler/HTTP calls **outside** the lock.
- **Idempotent SQLite migrations:** When reading `PRAGMA table_info(<table>)`, the column name is **`row[1]`** (index `0` is `cid`, not the name):
  ```python
  cols = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
  if "my_col" not in cols:
      conn.execute("ALTER TABLE users ADD COLUMN my_col TEXT")
  ```

## 8. How to Add a New Feature Safely

Follow this exact order (matches `quiz` and `share` domains):

1. **Schema (`app/schemas/<feature>.py`):** Define Pydantic v2 request/response models with field constraints (`min_length`, `max_length`, `ge`, `le`).
2. **Database (`app/core/database.py`):** Add `CREATE TABLE IF NOT EXISTS ...` inside `initialize_database()` (plus any `CREATE INDEX IF NOT EXISTS`). If altering an existing table, check `PRAGMA table_info(table)` using `row[1]` (index `0` is `cid`) before `ALTER TABLE` so existing DBs migrate safely.
3. **Service (`app/services/<feature>_service.py`):** Put all DB queries and business logic here. Use `with get_db_lock():` around writes, `with get_db_connection() as conn:` for connections, and always call `conn.commit()` after writes. Do slow work (LLM/compiler) outside the lock. Wrap optional side-effects (like stat increments) in `try/except` so they don't break core endpoints.
4. **Router (`app/routers/<feature>.py`):** Create `router = APIRouter(prefix="/<feature>")`. For protected routes, add `dependencies=[Depends(bearer_scheme)]` and call `user = require_user(authorization)` **inside** the endpoint body (never inside `Depends(...)`). `require_user` returns `AuthUser`, so access `user.id` (not `user["id"]`). Always verify ownership before returning or mutating a row; return `404` for unauthorized access to another user's resource.
5. **Register (`app/main.py`):** Import and call `app.include_router(<feature>_router)`.
6. **Test (`tests/test_<feature>.py`):** Follow `tests/test_quiz.py`: use a `tmp_path` SQLite DB fixture (`monkeypatch` both `config.DB_PATH` and `database.DB_PATH`), call `database.initialize_database()`, register test users with `confirm_password`, and test happy path + permission/404/409 edge cases.
7. **Verify:** Run `.venv/bin/python -m pytest tests/test_<feature>.py -v` and `.venv/bin/python -m ruff check app`.

### Canonical Protected Endpoint Template

```python
from fastapi import APIRouter, Depends, Header, HTTPException

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.services.auth_service import require_user

router = APIRouter()


@router.delete(
    "/analyze/history/{entry_id}",
    dependencies=[Depends(bearer_scheme)],
)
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
    return {"message": "History entry deleted"}
```

### Common Mistakes (Do NOT do)

- Do NOT put `Depends(require_user(authorization))` in the function signature.
- Do NOT index `user["id"]`; use `user.id` (`AuthUser`).
- Do NOT forget `Header` (`fastapi`), `bearer_scheme` (`app.core.security`), or `get_db_lock` (`app.core.database`).
- Do NOT invent `sqlite3.connect("...")`; always use `get_db_connection()`.
- Do NOT forget `conn.commit()` after `INSERT`/`UPDATE`/`DELETE`.
- Do NOT use `row[0]` for `PRAGMA table_info(...)` column names; use `row[1]`.
- Always return explicit generic types (e.g., `-> dict[str, str]`, not `-> dict`) to pass `ruff` ANN rules.

### Common Feature Ideas & Where to Hook Them
- **Edit a quiz after posting:** Add `UpdateQuizRequest` in `app/schemas/quiz.py`, `update_quiz()` in `app/services/quiz_service.py` (update row + re-run `quiz_rule_checker.check_rules()` on existing `quiz_submissions`), and `PATCH /quizzes/{quiz_id}` in `app/routers/quiz.py`.
- **Add a new built-in quiz rule:** Add the rule name to `SUPPORTED_RULES` and an `elif rule == "..."` branch in `app/services/quiz_rule_checker.py` using `cpp_parser`, then add a test in `tests/test_quiz.py`.
- **Add a user stat / leaderboard metric:** Add column + idempotent migration on `users` in `database.py`, increment via `increment_user_stat()`, and expose in `GET /users/top`.
- **Add a new deterministic defect check:** Add it to `app/model_processing/defect_checks.py` (Tier 3 AST is portable and compiler-independent).

## 9. Rules — Do Not Break

- Keep `/analyze` public response filtered to `input_code`, `commented_code`, `explanation`, `needs_review`, `review_reasons`, `functions` unless client apps are updated in lockstep.
- Keep `/health` (cheap) and `/ready` (deep) separate.
- Keep `torch` / `transformers` optional (`--extra codet5`), imported lazily inside functions that need them.
- Keep files chunked before sending to llama-server, and repair anchors inside chunk coordinates before shifting.
- Do not commit `models/`, `.env`, `app.db`, or `logs/`.
- Docstring style: explain *what problem* and *why this design* over the obvious alternative.
