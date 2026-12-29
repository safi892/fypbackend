"""Run from fyp_backend folder:
    python3 docs/defense_tasks/27_db_crud_and_safe_alter/inspect_db.py
"""

import sqlite3

conn = sqlite3.connect("app.db")
tables = [
    r[0]
    for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
]

print("=== TABLES & ROW COUNTS IN app.db ===")
for t in tables:
    count = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    cols = [c[1] for c in conn.execute(f"PRAGMA table_info({t})").fetchall()]
    print(f"- {t} ({count} rows) | columns: {', '.join(cols)}")

conn.close()
