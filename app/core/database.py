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
                connection.execute(
                    "ALTER TABLE analysis_history ADD COLUMN optimization_note TEXT"
                )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_analysis_history_user_id
                ON analysis_history (user_id)
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_analysis_history_created_at
                ON analysis_history (created_at)
                """
            )
            user_cols = {row["name"] for row in connection.execute("PRAGMA table_info(users)").fetchall()}
            if "analyze_count" not in user_cols:
                connection.execute("ALTER TABLE users ADD COLUMN analyze_count INTEGER NOT NULL DEFAULT 0")
            if "optimize_count" not in user_cols:
                connection.execute("ALTER TABLE users ADD COLUMN optimize_count INTEGER NOT NULL DEFAULT 0")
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
