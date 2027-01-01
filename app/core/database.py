import hashlib
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import DB_PATH

_DB_LOCK = threading.Lock()


def get_db_lock() -> threading.Lock:
    return _DB_LOCK


def get_db_connection() -> sqlite3.Connection:
    path = Path(DB_PATH).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(path, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    # SQLite ignores ON DELETE CASCADE unless enabled per connection.
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    with _DB_LOCK:
        with get_db_connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    analyze_count INTEGER NOT NULL DEFAULT 0,
                    optimize_count INTEGER NOT NULL DEFAULT 0
                    -- phone TEXT
                )
                """
            )
            connection.execute(
                """
                 CREATE TABLE IF NOT EXISTS sessions (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     user_id INTEGER NOT NULL,
                     token TEXT NOT NULL UNIQUE,
                     created_at TEXT NOT NULL,
                     expires_at TEXT NOT NULL,
                     FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                 )
                 """
            )
            connection.execute(
                """
                 CREATE TABLE IF NOT EXISTS analysis_history (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     user_id INTEGER NOT NULL,
                     input_code TEXT NOT NULL,
                     commented_code TEXT NOT NULL,
                     explanation TEXT NOT NULL,
                     source TEXT,
                     created_at TEXT NOT NULL,
                     optimized_code TEXT,
                     optimization_verified INTEGER,
                     speedup REAL,
                     optimization_note TEXT,
                     title TEXT,
                     parent_id INTEGER,
                     version INTEGER NOT NULL DEFAULT 1,
                     FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                 )
                 """
            )
            # Idempotent migration for existing database instances
            cols_cursor = connection.execute("PRAGMA table_info(analysis_history)").fetchall()
            existing_cols = {row["name"] for row in cols_cursor}
            if "optimized_code" not in existing_cols:
                connection.execute("ALTER TABLE analysis_history ADD COLUMN optimized_code TEXT")
            if "optimization_verified" not in existing_cols:
                connection.execute(
                    "ALTER TABLE analysis_history ADD COLUMN optimization_verified INTEGER"
                )
            if "speedup" not in existing_cols:
                connection.execute("ALTER TABLE analysis_history ADD COLUMN speedup REAL")
            if "optimization_note" not in existing_cols:
                connection.execute("ALTER TABLE analysis_history ADD COLUMN optimization_note TEXT")
            if "title" not in existing_cols:
                connection.execute("ALTER TABLE analysis_history ADD COLUMN title TEXT")
            if "parent_id" not in existing_cols:
                connection.execute("ALTER TABLE analysis_history ADD COLUMN parent_id INTEGER")
            if "version" not in existing_cols:
                connection.execute(
                    "ALTER TABLE analysis_history ADD COLUMN version INTEGER NOT NULL DEFAULT 1"
                )
            connection.execute(
                """
                 CREATE INDEX IF NOT EXISTS idx_analysis_history_user_id
                 ON analysis_history (user_id)
                 """
            )
            connection.execute(
                """
                 CREATE INDEX IF NOT EXISTS idx_analysis_history_parent_id
                 ON analysis_history (parent_id)
                 """
            )
            connection.execute(
                """
                 CREATE INDEX IF NOT EXISTS idx_analysis_history_created_at
                 ON analysis_history (created_at)
                 """
            )
            user_cols = {
                row["name"] for row in connection.execute("PRAGMA table_info(users)").fetchall()
            }
            if "analyze_count" not in user_cols:
                connection.execute(
                    "ALTER TABLE users ADD COLUMN analyze_count INTEGER NOT NULL DEFAULT 0"
                )
            if "optimize_count" not in user_cols:
                connection.execute(
                    "ALTER TABLE users ADD COLUMN optimize_count INTEGER NOT NULL DEFAULT 0"
                )
            # if "phone" not in user_cols:
            #     connection.execute("ALTER TABLE users ADD COLUMN phone TEXT")
            connection.execute(
                """
                 CREATE TABLE IF NOT EXISTS code_shares (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     sender_id INTEGER NOT NULL,
                     recipient_id INTEGER NOT NULL,
                     title TEXT NOT NULL,
                     language TEXT NOT NULL DEFAULT 'cpp',
                     code TEXT NOT NULL,
                     note TEXT,
                     explanation TEXT,
                     commented_code TEXT,
                     created_at TEXT NOT NULL,
                     read_at TEXT,
                     deleted_by_sender INTEGER NOT NULL DEFAULT 0,
                     deleted_by_recipient INTEGER NOT NULL DEFAULT 0,
                     parent_share_id INTEGER REFERENCES code_shares (id) ON DELETE SET NULL,
                     returned_at TEXT,
                     FOREIGN KEY (sender_id) REFERENCES users (id) ON DELETE CASCADE,
                     FOREIGN KEY (recipient_id) REFERENCES users (id) ON DELETE CASCADE
                 )
                 """
            )
            # Idempotent migration: shares created before these columns existed
            # simply have no saved analysis, and the reader falls back to code.
            share_cols = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(code_shares)").fetchall()
            }
            if "explanation" not in share_cols:
                connection.execute("ALTER TABLE code_shares ADD COLUMN explanation TEXT")
            if "commented_code" not in share_cols:
                connection.execute("ALTER TABLE code_shares ADD COLUMN commented_code TEXT")
            if "parent_share_id" not in share_cols:
                connection.execute("ALTER TABLE code_shares ADD COLUMN parent_share_id INTEGER")
            if "returned_at" not in share_cols:
                connection.execute("ALTER TABLE code_shares ADD COLUMN returned_at TEXT")
            connection.execute(
                """
                 CREATE INDEX IF NOT EXISTS idx_code_shares_recipient
                 ON code_shares (recipient_id, created_at)
                 """
            )
            connection.execute(
                """
                 CREATE INDEX IF NOT EXISTS idx_code_shares_parent
                 ON code_shares (parent_share_id)
                 """
            )
            connection.execute(
                """
                 CREATE INDEX IF NOT EXISTS idx_code_shares_sender
                 ON code_shares (sender_id, created_at)
                 """
            )
            connection.execute(
                """
                 CREATE TABLE IF NOT EXISTS code_share_updates (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     share_id INTEGER NOT NULL,
                     updated_by INTEGER NOT NULL,
                     code TEXT NOT NULL,
                     note TEXT,
                     created_at TEXT NOT NULL,
                     FOREIGN KEY (share_id) REFERENCES code_shares (id) ON DELETE CASCADE,
                     FOREIGN KEY (updated_by) REFERENCES users (id) ON DELETE CASCADE
                 )
                 """
            )
            connection.execute(
                """
                 CREATE INDEX IF NOT EXISTS idx_code_share_updates_share
                 ON code_share_updates (share_id, id DESC)
                 """
            )
            connection.execute(
                """
                 CREATE TABLE IF NOT EXISTS response_cache (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     endpoint TEXT NOT NULL,
                     code_hash TEXT NOT NULL,
                     response_json TEXT NOT NULL,
                     created_at TEXT NOT NULL,
                     UNIQUE (endpoint, code_hash)
                 )
                 """
            )
            connection.execute(
                """
                 CREATE TABLE IF NOT EXISTS quizzes (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     teacher_id INTEGER NOT NULL,
                     title TEXT NOT NULL,
                     description TEXT NOT NULL,
                     required_rules_json TEXT NOT NULL DEFAULT '[]',
                     allow_resubmit INTEGER NOT NULL DEFAULT 1,
                     created_at TEXT NOT NULL,
                     FOREIGN KEY (teacher_id) REFERENCES users (id) ON DELETE CASCADE
                 )
                 """
            )
            connection.execute(
                """
                 CREATE TABLE IF NOT EXISTS quiz_assignments (
                     quiz_id INTEGER NOT NULL,
                     student_id INTEGER NOT NULL,
                     assigned_at TEXT NOT NULL,
                     PRIMARY KEY (quiz_id, student_id),
                     FOREIGN KEY (quiz_id) REFERENCES quizzes (id) ON DELETE CASCADE,
                     FOREIGN KEY (student_id) REFERENCES users (id) ON DELETE CASCADE
                 )
                 """
            )
            connection.execute(
                """
                 CREATE TABLE IF NOT EXISTS quiz_submissions (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     quiz_id INTEGER NOT NULL,
                     student_id INTEGER NOT NULL,
                     file_name TEXT NOT NULL DEFAULT 'solution.cpp',
                     code TEXT NOT NULL,
                     compiles INTEGER NOT NULL,
                     compile_error TEXT,
                     rules_passed_json TEXT NOT NULL DEFAULT '[]',
                     rules_failed_json TEXT NOT NULL DEFAULT '[]',
                     rule_details_json TEXT NOT NULL DEFAULT '{}',
                     is_passing INTEGER NOT NULL,
                     attempt_count INTEGER NOT NULL DEFAULT 1,
                     submitted_at TEXT NOT NULL,
                     UNIQUE (quiz_id, student_id),
                     FOREIGN KEY (quiz_id) REFERENCES quizzes (id) ON DELETE CASCADE,
                     FOREIGN KEY (student_id) REFERENCES users (id) ON DELETE CASCADE
                 )
                 """
            )
            connection.execute(
                """
                 CREATE INDEX IF NOT EXISTS idx_quiz_assignments_student
                 ON quiz_assignments (student_id)
                 """
            )
            connection.execute(
                """
                 CREATE INDEX IF NOT EXISTS idx_quiz_submissions_quiz
                 ON quiz_submissions (quiz_id)
                 """
            )
            connection.execute(
                """
                 CREATE TABLE IF NOT EXISTS quiz_submission_history (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     quiz_id INTEGER NOT NULL,
                     student_id INTEGER NOT NULL,
                     attempt_number INTEGER NOT NULL,
                     file_name TEXT NOT NULL DEFAULT 'solution.cpp',
                     code TEXT NOT NULL,
                     compiles INTEGER NOT NULL,
                     compile_error TEXT,
                     rules_passed_json TEXT NOT NULL DEFAULT '[]',
                     rules_failed_json TEXT NOT NULL DEFAULT '[]',
                     is_passing INTEGER NOT NULL,
                     submitted_at TEXT NOT NULL,
                     FOREIGN KEY (quiz_id) REFERENCES quizzes (id) ON DELETE CASCADE,
                     FOREIGN KEY (student_id) REFERENCES users (id) ON DELETE CASCADE
                 )
                 """
            )
            connection.execute(
                """
                 CREATE INDEX IF NOT EXISTS idx_quiz_sub_history_lookup
                 ON quiz_submission_history (quiz_id, student_id, attempt_number DESC)
                 """
            )
            # Backfill existing latest submissions so they remain visible after future resubmits.
            connection.execute(
                """
                 INSERT INTO quiz_submission_history
                     (quiz_id, student_id, attempt_number, file_name, code, compiles, compile_error,
                      rules_passed_json, rules_failed_json, is_passing, submitted_at)
                 SELECT qs.quiz_id, qs.student_id, qs.attempt_count, qs.file_name, qs.code,
                        qs.compiles, qs.compile_error, qs.rules_passed_json, qs.rules_failed_json,
                        qs.is_passing, qs.submitted_at
                 FROM quiz_submissions qs
                 WHERE NOT EXISTS (
                     SELECT 1 FROM quiz_submission_history h
                     WHERE h.quiz_id = qs.quiz_id
                       AND h.student_id = qs.student_id
                       AND h.attempt_number = qs.attempt_count
                 )
                 """
            )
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

            connection.commit()



def increment_user_stat(user_id: int, field: str) -> None:
    if field not in ("analyze_count", "optimize_count"):
        return
    with _DB_LOCK:
        with get_db_connection() as connection:
            connection.execute(
                f"UPDATE users SET {field} = {field} + 1 WHERE id = ?",
                (user_id,),
            )
            connection.commit()


def get_top_users(sort_by: str = "total", limit: int = 10) -> list[dict]:
    order_expr = {
        "analyze": "analyze_count DESC, optimize_count DESC",
        "optimize": "optimize_count DESC, analyze_count DESC",
    }.get(sort_by, "(analyze_count + optimize_count) DESC, optimize_count DESC")
    with _DB_LOCK:
        with get_db_connection() as connection:
            rows = connection.execute(
                f"""
                SELECT id, name, analyze_count, optimize_count,
                       (analyze_count + optimize_count) AS total_count
                FROM users
                ORDER BY {order_expr}, id ASC
                LIMIT ?
                """,
                (max(1, min(limit, 100)),),
            ).fetchall()
            return [dict(row) for row in rows]


def _hash_code(code: str) -> str:
    return hashlib.sha256(code.strip().encode("utf-8")).hexdigest()


def get_cached_response(endpoint: str, code: str) -> str | None:
    code_hash = _hash_code(code)
    with _DB_LOCK:
        with get_db_connection() as connection:
            row = connection.execute(
                "SELECT response_json FROM response_cache WHERE endpoint = ? AND code_hash = ?",
                (endpoint, code_hash),
            ).fetchone()
            return row["response_json"] if row else None


def set_cached_response(endpoint: str, code: str, response_json: str) -> None:
    code_hash = _hash_code(code)
    now = datetime.now(timezone.utc).isoformat()
    with _DB_LOCK:
        with get_db_connection() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO response_cache (endpoint, code_hash, response_json, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (endpoint, code_hash, response_json, now),
            )
            connection.commit()
