"""Copy this file to: fyp_backend/app/services/note_service.py"""

from datetime import UTC, datetime

from fastapi import HTTPException

from app.core.database import get_db_connection, get_db_lock
from app.schemas.auth import AuthUser
from app.schemas.note import CreateNoteRequest, NoteItem, UpdateNoteRequest


def create_note(user: AuthUser, payload: CreateNoteRequest) -> NoteItem:
    now = datetime.now(UTC).isoformat()
    title = payload.title.strip()
    content = payload.content.strip()
    with get_db_lock():
        with get_db_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO user_notes (user_id, title, content, share_id, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user.id, title, content, payload.share_id, now),
            )
            conn.commit()
            note_id = int(cursor.lastrowid) if cursor.lastrowid else 0

    return NoteItem(
        id=note_id,
        user_id=user.id,
        title=title,
        content=content,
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


def update_note(user_id: int, note_id: int, payload: UpdateNoteRequest) -> NoteItem:
    title = payload.title.strip()
    content = payload.content.strip()
    with get_db_lock():
        with get_db_connection() as conn:
            cur = conn.execute(
                """
                UPDATE user_notes
                SET title = ?, content = ?
                WHERE id = ? AND user_id = ?
                """,
                (title, content, note_id, user_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="Note not found")
            row = conn.execute(
                """
                SELECT id, user_id, title, content, share_id, created_at
                FROM user_notes
                WHERE id = ? AND user_id = ?
                """,
                (note_id, user_id),
            ).fetchone()

    return NoteItem(
        id=int(row["id"]),
        user_id=int(row["user_id"]),
        title=row["title"],
        content=row["content"],
        share_id=row["share_id"],
        created_at=row["created_at"],
    )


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
