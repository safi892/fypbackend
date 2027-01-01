import difflib
from datetime import UTC, datetime

from app.core.database import get_db_connection, get_db_lock
from app.schemas.history import (
    HistoryDiffLine,
    HistoryDiffResponse,
    HistoryEntry,
    HistoryVersionsResponse,
)
from app.services import diff_service


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _row_to_entry(row) -> HistoryEntry:
    keys = set(row.keys())
    return HistoryEntry(
        id=int(row["id"]),
        title=row["title"] if "title" in keys else None,
        parent_id=int(row["parent_id"])
        if "parent_id" in keys and row["parent_id"] is not None
        else None,
        version=int(row["version"]) if "version" in keys and row["version"] is not None else 1,
        input_code=row["input_code"],
        commented_code=row["commented_code"],
        explanation=row["explanation"],
        source=row["source"],
        created_at=row["created_at"],
        optimized_code=row["optimized_code"] if row["optimized_code"] is not None else None,
        optimization_verified=(
            bool(row["optimization_verified"])
            if row["optimization_verified"] is not None
            else None
        ),
        speedup=float(row["speedup"]) if row["speedup"] is not None else None,
        optimization_note=(
            row["optimization_note"] if row["optimization_note"] is not None else None
        ),
    )


def _resolve_version_link(
    connection, user_id: int, title: str | None, parent_id: int | None
) -> tuple[str | None, int | None, int]:
    """Return `(resolved_title, root_parent_id, next_version)` for a new history row.

    If `parent_id` is given and belongs to the user, link to its root entry and
    bump version. Otherwise, if `title` matches an existing entry of the same
    user (case-insensitive), automatically chain it as the next version!
    """
    clean_title = title.strip() if title and title.strip() else None
    root_row = None

    if parent_id is not None:
        ref = connection.execute(
            "SELECT id, parent_id, title FROM analysis_history WHERE id = ? AND user_id = ?",
            (parent_id, user_id),
        ).fetchone()
        if ref is not None:
            root_id = int(ref["parent_id"]) if ref["parent_id"] is not None else int(ref["id"])
            root_row = (root_id, clean_title or ref["title"])
    elif clean_title is not None:
        ref = connection.execute(
            """
            SELECT id, parent_id, title FROM analysis_history
            WHERE user_id = ? AND LOWER(title) = LOWER(?)
            ORDER BY id ASC LIMIT 1
            """,
            (user_id, clean_title),
        ).fetchone()
        if ref is not None:
            root_id = int(ref["parent_id"]) if ref["parent_id"] is not None else int(ref["id"])
            root_row = (root_id, clean_title)

    if root_row is None:
        return clean_title, None, 1

    root_id, resolved_title = root_row
    max_row = connection.execute(
        """
        SELECT COALESCE(MAX(version), 1) AS max_ver
        FROM analysis_history
        WHERE user_id = ? AND (id = ? OR parent_id = ?)
        """,
        (user_id, root_id, root_id),
    ).fetchone()
    next_version = int(max_row["max_ver"]) + 1 if max_row else 2
    return resolved_title, root_id, next_version


def record_history(
    user_id: int,
    input_code: str,
    commented_code: str,
    explanation: str,
    source: str | None,
    optimized_code: str | None = None,
    optimization_verified: bool | None = None,
    speedup: float | None = None,
    optimization_note: str | None = None,
    title: str | None = None,
    parent_id: int | None = None,
) -> int:
    created_at = _utc_now().isoformat()
    verified_int = (
        1 if optimization_verified is True else (0 if optimization_verified is False else None)
    )

    with get_db_lock():
        with get_db_connection() as connection:
            resolved_title, root_id, version = _resolve_version_link(
                connection, user_id, title, parent_id
            )
            cursor = connection.execute(
                """
                INSERT INTO analysis_history
                (user_id, title, parent_id, version, input_code, commented_code, explanation,
                 source, created_at, optimized_code, optimization_verified, speedup, optimization_note)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    resolved_title,
                    root_id,
                    version,
                    input_code,
                    commented_code,
                    explanation,
                    source,
                    created_at,
                    optimized_code,
                    verified_int,
                    speedup,
                    optimization_note,
                ),
            )
            connection.commit()
            return int(cursor.lastrowid) if cursor.lastrowid is not None else 0


def record_optimization(
    user_id: int,
    input_code: str,
    optimized_code: str | None,
    optimization_verified: bool | None,
    speedup: float | None,
    optimization_note: str | None,
    commented_code: str = "",
    explanation: str = "",
    source: str | None = None,
    title: str | None = None,
    parent_id: int | None = None,
) -> int:
    """Persist optimization results against a matching entry or insert a new versioned row."""
    clean_code = input_code.strip()
    verified_int = (
        1 if optimization_verified is True else (0 if optimization_verified is False else None)
    )

    with get_db_lock():
        with get_db_connection() as connection:
            # Update the most recent identical snippet in place if no new parent_id was requested
            row = connection.execute(
                """
                SELECT id, title FROM analysis_history
                WHERE user_id = ? AND (input_code = ? OR TRIM(input_code) = ?)
                ORDER BY id DESC LIMIT 1
                """,
                (user_id, input_code, clean_code),
            ).fetchone()

            if row and parent_id is None:
                entry_id = int(row["id"])
                new_title = (title.strip() if title and title.strip() else None) or row["title"]
                connection.execute(
                    """
                    UPDATE analysis_history
                    SET optimized_code = ?,
                        optimization_verified = ?,
                        speedup = ?,
                        optimization_note = ?,
                        title = ?
                    WHERE id = ?
                    """,
                    (
                        optimized_code,
                        verified_int,
                        speedup,
                        optimization_note,
                        new_title,
                        entry_id,
                    ),
                )
                connection.commit()
                return entry_id

            resolved_title, root_id, version = _resolve_version_link(
                connection, user_id, title, parent_id
            )
            created_at = _utc_now().isoformat()
            cursor = connection.execute(
                """
                INSERT INTO analysis_history
                (user_id, title, parent_id, version, input_code, commented_code, explanation,
                 source, created_at, optimized_code, optimization_verified, speedup, optimization_note)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    resolved_title,
                    root_id,
                    version,
                    input_code,
                    commented_code,
                    explanation,
                    source,
                    created_at,
                    optimized_code,
                    verified_int,
                    speedup,
                    optimization_note,
                ),
            )
            connection.commit()
            return int(cursor.lastrowid) if cursor.lastrowid is not None else 0


_SELECT_COLS = """
    id, title, parent_id, version, input_code, commented_code, explanation, source, created_at,
    optimized_code, optimization_verified, speedup, optimization_note
"""


def get_history_entry(user_id: int, entry_id: int) -> HistoryEntry | None:
    """Return a single history entry by ID belonging to user_id, or None."""
    with get_db_lock():
        with get_db_connection() as connection:
            row = connection.execute(
                f"SELECT {_SELECT_COLS} FROM analysis_history WHERE user_id = ? AND id = ?",
                (user_id, entry_id),
            ).fetchone()
    return _row_to_entry(row) if row else None


def list_history(user_id: int, limit: int, offset: int) -> tuple[list[HistoryEntry], int]:
    with get_db_lock():
        with get_db_connection() as connection:
            total_row = connection.execute(
                "SELECT COUNT(*) AS total FROM analysis_history WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            total = int(total_row["total"]) if total_row else 0

            rows = connection.execute(
                f"""
                SELECT {_SELECT_COLS}
                FROM analysis_history
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                (user_id, limit, offset),
            ).fetchall()

    return [_row_to_entry(r) for r in rows], total


def list_history_versions(user_id: int, entry_id: int) -> HistoryVersionsResponse | None:
    """Return all versions belonging to the same history chain, newest first."""
    with get_db_lock():
        with get_db_connection() as connection:
            target = connection.execute(
                "SELECT id, parent_id, title FROM analysis_history WHERE user_id = ? AND id = ?",
                (user_id, entry_id),
            ).fetchone()
            if target is None:
                return None

            root_id = (
                int(target["parent_id"]) if target["parent_id"] is not None else int(target["id"])
            )
            rows = connection.execute(
                f"""
                SELECT {_SELECT_COLS}
                FROM analysis_history
                WHERE user_id = ? AND (id = ? OR parent_id = ?)
                ORDER BY version DESC, id DESC
                """,
                (user_id, root_id, root_id),
            ).fetchall()

    versions = [_row_to_entry(r) for r in rows]
    title = versions[0].title if versions else target["title"]
    return HistoryVersionsResponse(root_id=root_id, title=title, versions=versions)


def diff_history_entries(
    user_id: int, old_id: int, new_id: int
) -> HistoryDiffResponse | None:
    """Compare two history entries using diff_service (AST functions) + unified line diff."""
    old_entry = get_history_entry(user_id, old_id)
    new_entry = get_history_entry(user_id, new_id)
    if old_entry is None or new_entry is None:
        return None

    change = diff_service.compare(old_entry.input_code, new_entry.input_code)
    diff_lines: list[HistoryDiffLine] = []
    for raw in difflib.unified_diff(
        old_entry.input_code.splitlines(),
        new_entry.input_code.splitlines(),
        lineterm="",
    ):
        if raw.startswith(("---", "+++", "@@")):
            continue
        if raw.startswith("+"):
            diff_lines.append(HistoryDiffLine(kind="added", text=raw[1:]))
        elif raw.startswith("-"):
            diff_lines.append(HistoryDiffLine(kind="removed", text=raw[1:]))
        elif raw.startswith(" "):
            diff_lines.append(HistoryDiffLine(kind="context", text=raw[1:]))

    return HistoryDiffResponse(
        old_id=old_entry.id,
        new_id=new_entry.id,
        old_version=old_entry.version,
        new_version=new_entry.version,
        title=new_entry.title or old_entry.title,
        added_functions=change.added_functions,
        removed_functions=change.removed_functions,
        modified_functions=change.modified_functions,
        complexity_delta=change.complexity_delta,
        complexity_increased=change.complexity_increased,
        lines=diff_lines,
    )
