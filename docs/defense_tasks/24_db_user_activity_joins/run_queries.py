"""Run from fyp_backend folder:
    python3 docs/defense_tasks/24_db_user_activity_joins/run_queries.py
"""

import sqlite3

conn = sqlite3.connect("app.db")
conn.row_factory = sqlite3.Row

print("\n=== TOP SENDERS ===")
for r in conn.execute(
    """
    SELECT u.name, COUNT(s.id) AS shares_sent
    FROM users u
    JOIN code_shares s ON s.sender_id = u.id
    WHERE s.deleted_by_sender = 0
    GROUP BY u.id, u.name
    ORDER BY shares_sent DESC
    LIMIT 10
    """
).fetchall():
    print(f"{r['name']}: sent {r['shares_sent']}")

print("\n=== TOP RECEIVERS ===")
for r in conn.execute(
    """
    SELECT u.name, COUNT(s.id) AS shares_received,
           SUM(CASE WHEN s.read_at IS NULL THEN 1 ELSE 0 END) AS unread_count
    FROM users u
    JOIN code_shares s ON s.recipient_id = u.id
    WHERE s.deleted_by_recipient = 0
    GROUP BY u.id, u.name
    ORDER BY shares_received DESC
    LIMIT 10
    """
).fetchall():
    print(f"{r['name']}: received {r['shares_received']} (unread: {r['unread_count']})")

conn.close()
