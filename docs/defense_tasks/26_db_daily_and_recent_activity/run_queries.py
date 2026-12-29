"""Run from fyp_backend folder:
    python3 docs/defense_tasks/26_db_daily_and_recent_activity/run_queries.py
"""

import sqlite3

conn = sqlite3.connect("app.db")
conn.row_factory = sqlite3.Row

print("\n=== ANALYSES PER DAY ===")
for r in conn.execute(
    """
    SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS total
    FROM analysis_history
    GROUP BY day
    ORDER BY day DESC
    LIMIT 14
    """
).fetchall():
    print(f"{r['day']}: {r['total']} analyses")

print("\n=== RECENTLY REGISTERED USERS ===")
for r in conn.execute(
    """
    SELECT id, name, email, substr(created_at, 1, 10) AS joined
    FROM users
    ORDER BY id DESC
    LIMIT 10
    """
).fetchall():
    print(f"#{r['id']} {r['name']} ({r['email']}) - joined {r['joined']}")

conn.close()
