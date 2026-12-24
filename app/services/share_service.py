"""Code sharing between users.

Problem solved: a user can hand a snippet to another account without sending it
outside the app. Each share is a row with a copy of the code, so it survives the
sender deleting their history and the recipient never needs access to it.

Deletion is per side: deleting hides the share for you only, and the row is
removed once both sides deleted it. ``ON DELETE CASCADE`` on the user foreign
keys is enforced because ``get_db_connection`` enables ``PRAGMA foreign_keys``.
"""

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException

from app.core.database import get_db_connection, get_db_lock
from app.schemas.auth import AuthUser
from app.schemas.share import (
    CreateShareRequest,
    ReturnShareRequest,
    ShareItem,
    SharePersonCount,
    ShareRecipient,
    ShareStatsResponse,
    ShareUpdateItem,
)

MAX_SHARES_PER_HOUR = 30
MAX_UNREAD_PER_RECIPIENT = 200

_SELECT_ITEM = """
    SELECT s.id, s.sender_id, s.recipient_id, s.title, s.language, s.code, s.note, s.explanation,
           s.commented_code, s.created_at, s.read_at, s.parent_share_id, s.returned_at,
           (SELECT p.title FROM code_shares p WHERE p.id = s.parent_share_id) AS parent_title,
           (SELECT uu.name FROM code_share_updates cu
            JOIN users uu ON uu.id = cu.updated_by
            WHERE cu.share_id = s.id
            ORDER BY cu.id DESC LIMIT 1) AS returned_by_name,
           u.name AS sender_name, r.name AS recipient_name
    FROM code_shares s
    JOIN users u ON u.id = s.sender_id
    JOIN users r ON r.id = s.recipient_id
"""


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _to_item(row) -> ShareItem:
    return ShareItem(
        id=int(row["id"]),
        sender_id=int(row["sender_id"]),
        sender_name=row["sender_name"],
        recipient_id=int(row["recipient_id"]),
        recipient_name=row["recipient_name"],
        title=row["title"],
        language=row["language"],
        code=row["code"],
        note=row["note"],
        explanation=row["explanation"],
        commented_code=row["commented_code"],
        created_at=row["created_at"],
        read_at=row["read_at"],
        parent_share_id=row["parent_share_id"],
        parent_title=row["parent_title"],
        returned_at=row["returned_at"],
        returned_by_name=row["returned_by_name"],
    )


def list_recipients(
    user_id: int, query: str | None = None, limit: int = 50
) -> list[ShareRecipient]:
    """Searchable directory of every other user, newest accounts first.

    Names only: the picker needs an id and a label, not an address. Server-side
    search matters here because a real database has more users than one screen
    can list, so a client-side filter over the first page would hide people.
    """
    sql = "SELECT id, name FROM users WHERE id != ?"
    params: list[object] = [user_id]
    if query and query.strip():
        sql += " AND name LIKE ?"
        params.append(f"%{query.strip()}%")
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    with get_db_lock():
        with get_db_connection() as connection:
            rows = connection.execute(sql, params).fetchall()

    return [ShareRecipient(id=int(row["id"]), name=row["name"]) for row in rows]


def _check_limits(connection, sender_id: int, recipient_id: int) -> None:
    """Enforce the hourly send cap and the recipient's unread inbox cap."""
    cutoff = (_utc_now() - timedelta(hours=1)).isoformat()
    recent = connection.execute(
        "SELECT COUNT(*) AS count FROM code_shares WHERE sender_id = ? AND created_at >= ?",
        (sender_id, cutoff),
    ).fetchone()["count"]
    if int(recent) >= MAX_SHARES_PER_HOUR:
        raise HTTPException(
            status_code=429, detail="Too many shares in the last hour. Try again later."
        )

    unread = connection.execute(
        """
        SELECT COUNT(*) AS count FROM code_shares
        WHERE recipient_id = ? AND read_at IS NULL AND deleted_by_recipient = 0
        """,
        (recipient_id,),
    ).fetchone()["count"]
    if int(unread) >= MAX_UNREAD_PER_RECIPIENT:
        raise HTTPException(status_code=429, detail="Recipient inbox is full")


def create_share(sender: AuthUser, payload: CreateShareRequest) -> ShareItem:
    """Store a copy of ``payload.code`` in the recipient's inbox.

    :raises HTTPException: 404 for an unknown recipient, 400 for a self-share,
        429 when the sender is over the hourly limit or the inbox is full.
    """
    note = payload.note.strip() if payload.note and payload.note.strip() else None
    created_at = _utc_now().isoformat()

    with get_db_lock():
        with get_db_connection() as connection:
            recipient = connection.execute(
                "SELECT id, name FROM users WHERE id = ?", (payload.recipient_id,)
            ).fetchone()
            if recipient is None:
                raise HTTPException(status_code=404, detail="User not found")

            recipient_id = int(recipient["id"])
            if recipient_id == sender.id:
                raise HTTPException(status_code=400, detail="You cannot share code with yourself")

            _check_limits(connection, sender.id, recipient_id)

            cursor = connection.execute(
                """
                INSERT INTO code_shares
                (sender_id, recipient_id, title, language, code, note, explanation,
                 commented_code, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sender.id,
                    recipient_id,
                    payload.title.strip(),
                    payload.language,
                    payload.code,
                    note,
                    payload.explanation,
                    payload.commented_code,
                    created_at,
                ),
            )
            share_id = int(cursor.lastrowid) if cursor.lastrowid is not None else 0
            connection.commit()

    return ShareItem(
        id=share_id,
        sender_id=sender.id,
        sender_name=sender.name,
        recipient_id=recipient_id,
        recipient_name=recipient["name"],
        title=payload.title.strip(),
        language=payload.language,
        code=payload.code,
        note=note,
        explanation=payload.explanation,
        commented_code=payload.commented_code,
        created_at=created_at,
        read_at=None,
    )


def return_share(user: AuthUser, share_id: int, payload: ReturnShareRequest) -> ShareItem:
    """Update an existing share in place and record the change in update history.

    Both the original sender and the recipient can update the share as long as
    they have not deleted their copy. ``sender_id``, ``recipient_id``, ``title``,
    and ``read_at`` are preserved so both sides keep seeing the same share item.

    :raises HTTPException: 404 if the caller is not a participant (or deleted
        their copy), 429 when the hourly limit is exceeded.
    """
    note = payload.note.strip() if payload.note and payload.note.strip() else None
    updated_at = _utc_now().isoformat()

    with get_db_lock():
        with get_db_connection() as connection:
            existing = connection.execute(
                _SELECT_ITEM
                + """
                WHERE s.id = ?
                  AND (
                    (s.sender_id = ? AND s.deleted_by_sender = 0)
                    OR (s.recipient_id = ? AND s.deleted_by_recipient = 0)
                  )
                """,
                (share_id, user.id, user.id),
            ).fetchone()
            if existing is None:
                raise HTTPException(status_code=404, detail="Share not found")

            cutoff = (_utc_now() - timedelta(hours=1)).isoformat()
            recent = connection.execute(
                "SELECT COUNT(*) AS count FROM code_share_updates WHERE updated_by = ? AND created_at >= ?",
                (user.id, cutoff),
            ).fetchone()["count"]
            if int(recent) >= MAX_SHARES_PER_HOUR:
                raise HTTPException(
                    status_code=429, detail="Too many updates in the last hour. Try again later."
                )

            connection.execute(
                """
                UPDATE code_shares
                SET code = ?,
                    note = ?,
                    explanation = ?,
                    commented_code = ?,
                    returned_at = ?
                WHERE id = ?
                """,
                (
                    payload.code,
                    note,
                    payload.explanation,
                    payload.commented_code,
                    updated_at,
                    share_id,
                ),
            )
            connection.execute(
                """
                INSERT INTO code_share_updates (share_id, updated_by, code, note, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (share_id, user.id, payload.code, note, updated_at),
            )
            connection.commit()

            row = connection.execute(
                _SELECT_ITEM + " WHERE s.id = ?", (share_id,)
            ).fetchone()

    return _to_item(row)


def list_share_updates(user_id: int, share_id: int) -> list[ShareUpdateItem]:
    """Return update history for a share (newest first) for its participants."""
    with get_db_lock():
        with get_db_connection() as connection:
            share = connection.execute(
                """
                SELECT id FROM code_shares
                WHERE id = ?
                  AND (
                    (sender_id = ? AND deleted_by_sender = 0)
                    OR (recipient_id = ? AND deleted_by_recipient = 0)
                  )
                """,
                (share_id, user_id, user_id),
            ).fetchone()
            if share is None:
                raise HTTPException(status_code=404, detail="Share not found")

            rows = connection.execute(
                """
                SELECT cu.id, cu.share_id, cu.updated_by, u.name AS updated_by_name,
                       cu.code, cu.note, cu.created_at
                FROM code_share_updates cu
                JOIN users u ON u.id = cu.updated_by
                WHERE cu.share_id = ?
                ORDER BY cu.id DESC
                """,
                (share_id,),
            ).fetchall()

    return [
        ShareUpdateItem(
            id=int(row["id"]),
            share_id=int(row["share_id"]),
            updated_by=int(row["updated_by"]),
            updated_by_name=row["updated_by_name"],
            code=row["code"],
            note=row["note"],
            created_at=row["created_at"],
        )
        for row in rows
    ]


def list_inbox(user_id: int, limit: int, offset: int) -> tuple[list[ShareItem], int]:
    with get_db_lock():
        with get_db_connection() as connection:
            total = connection.execute(
                """
                SELECT COUNT(*) AS count FROM code_shares
                WHERE recipient_id = ? AND deleted_by_recipient = 0
                """,
                (user_id,),
            ).fetchone()["count"]
            rows = connection.execute(
                _SELECT_ITEM
                + """
                WHERE s.recipient_id = ? AND s.deleted_by_recipient = 0
                ORDER BY s.id DESC
                LIMIT ? OFFSET ?
                """,
                (user_id, limit, offset),
            ).fetchall()

    return [_to_item(row) for row in rows], int(total)


def list_sent(user_id: int, limit: int, offset: int) -> tuple[list[ShareItem], int]:
    with get_db_lock():
        with get_db_connection() as connection:
            total = connection.execute(
                """
                SELECT COUNT(*) AS count FROM code_shares
                WHERE sender_id = ? AND deleted_by_sender = 0
                """,
                (user_id,),
            ).fetchone()["count"]
            rows = connection.execute(
                _SELECT_ITEM
                + """
                WHERE s.sender_id = ? AND s.deleted_by_sender = 0
                ORDER BY s.id DESC
                LIMIT ? OFFSET ?
                """,
                (user_id, limit, offset),
            ).fetchall()

    return [_to_item(row) for row in rows], int(total)


def _people_counts(
    connection, user_id: int, *, received: bool
) -> list[SharePersonCount]:
    """Per-counterparty share counts for one direction.

    received=True groups by sender (people who shared with me); False groups by
    recipient (people I shared with). One function so both lists always differ
    only by direction, never by counting logic.
    """
    if received:
        counterparty, where = "s.sender_id", "s.recipient_id = ? AND s.deleted_by_recipient = 0"
    else:
        counterparty, where = "s.recipient_id", "s.sender_id = ? AND s.deleted_by_sender = 0"
    rows = connection.execute(
        f"""
        SELECT {counterparty} AS user_id, u.name AS name, COUNT(*) AS share_count,
               SUM(s.read_at IS NULL) AS unread_count,
               SUM(s.read_at IS NOT NULL) AS read_count
        FROM code_shares s JOIN users u ON u.id = {counterparty}
        WHERE {where}
        GROUP BY {counterparty}, u.name
        ORDER BY share_count DESC, MAX(s.created_at) DESC
        LIMIT 100
        """,
        (user_id,),
    ).fetchall()
    return [
        SharePersonCount(
            user_id=int(r["user_id"]),
            name=r["name"],
            share_count=int(r["share_count"]),
            unread_count=int(r["unread_count"]),
            read_count=int(r["read_count"]),
        )
        for r in rows
    ]


def share_stats(user_id: int) -> ShareStatsResponse:
    """Distinct-counterparty counts for both directions, computed by the API.

    The client only displays these numbers; it never derives them from a page.
    Deleted-on-my-side rows do not count, matching the inbox/sent lists.
    """
    with get_db_lock():
        with get_db_connection() as connection:
            row = connection.execute(
                """
                SELECT
                  (SELECT COUNT(DISTINCT sender_id) FROM code_shares
                    WHERE recipient_id = ? AND deleted_by_recipient = 0) AS received_from_users,
                  (SELECT COUNT(*) FROM code_shares
                    WHERE recipient_id = ? AND deleted_by_recipient = 0) AS received_total,
                  (SELECT COUNT(*) FROM code_shares
                    WHERE recipient_id = ? AND deleted_by_recipient = 0 AND read_at IS NULL) AS unread_received,
                  (SELECT COUNT(DISTINCT recipient_id) FROM code_shares
                    WHERE sender_id = ? AND deleted_by_sender = 0) AS sent_to_users,
                  (SELECT COUNT(*) FROM code_shares
                    WHERE sender_id = ? AND deleted_by_sender = 0) AS sent_total
                """,
                (user_id, user_id, user_id, user_id, user_id),
            ).fetchone()

            received_from = _people_counts(connection, user_id, received=True)
            sent_to = _people_counts(connection, user_id, received=False)

    return ShareStatsResponse(
        received_from_users=int(row["received_from_users"]),
        received_total=int(row["received_total"]),
        unread_received=int(row["unread_received"]),
        sent_to_users=int(row["sent_to_users"]),
        sent_total=int(row["sent_total"]),
        received_from=received_from,
        sent_to=sent_to,
    )


def mark_read(user_id: int, share_id: int) -> ShareItem:
    """Mark a share as read. Recipient only; the sender gets 404."""
    with get_db_lock():
        with get_db_connection() as connection:
            row = connection.execute(
                _SELECT_ITEM
                + """
                WHERE s.id = ? AND s.recipient_id = ? AND s.deleted_by_recipient = 0
                """,
                (share_id, user_id),
            ).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Share not found")

            if row["read_at"] is None:
                read_at = _utc_now().isoformat()
                connection.execute(
                    "UPDATE code_shares SET read_at = ? WHERE id = ?", (read_at, share_id)
                )
                connection.commit()
                row = dict(row)
                row["read_at"] = read_at

    return _to_item(row)


def delete_share(user_id: int, share_id: int) -> None:
    """Hide the share for this side; hard-delete once both sides removed it."""
    with get_db_lock():
        with get_db_connection() as connection:
            row = connection.execute(
                """
                SELECT sender_id, recipient_id, deleted_by_sender, deleted_by_recipient
                FROM code_shares WHERE id = ?
                """,
                (share_id,),
            ).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Share not found")

            is_sender = int(row["sender_id"]) == user_id
            is_recipient = int(row["recipient_id"]) == user_id
            if not is_sender and not is_recipient:
                raise HTTPException(status_code=404, detail="Share not found")

            deleted_by_sender = 1 if is_sender else int(row["deleted_by_sender"])
            deleted_by_recipient = 1 if is_recipient else int(row["deleted_by_recipient"])

            if deleted_by_sender and deleted_by_recipient:
                connection.execute("DELETE FROM code_shares WHERE id = ?", (share_id,))
            else:
                connection.execute(
                    """
                    UPDATE code_shares
                    SET deleted_by_sender = ?, deleted_by_recipient = ?
                    WHERE id = ?
                    """,
                    (deleted_by_sender, deleted_by_recipient, share_id),
                )
            connection.commit()
