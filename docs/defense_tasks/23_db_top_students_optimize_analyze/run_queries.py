"""Run from fyp_backend folder:
    python3 docs/defense_tasks/23_db_top_students_optimize_analyze/run_queries.py
"""

import sqlite3

conn = sqlite3.connect("app.db")
conn.row_factory = sqlite3.Row

print("\n=== TOP 10 STUDENTS (ANALYZE + OPTIMIZE) ===")
rows = conn.execute(
    """
    SELECT id, name, analyze_count, optimize_count,
           (analyze_count + optimize_count) AS total_count
    FROM users
    ORDER BY total_count DESC, optimize_count DESC
    LIMIT 10
    """
).fetchall()
for i, r in enumerate(rows, start=1):
    print(
        f"{i}. {r['name']} (id={r['id']}) | "
        f"analyze={r['analyze_count']} | optimize={r['optimize_count']} | total={r['total_count']}"
    )

print("\n=== REAL COUNTS FROM analysis_history (JOIN + GROUP BY) ===")
rows = conn.execute(
    """
    SELECT
        u.id,
        u.name,
        COUNT(h.id) AS total_analyses,
        SUM(CASE WHEN h.optimized_code IS NOT NULL THEN 1 ELSE 0 END) AS total_optimized
    FROM users u
    LEFT JOIN analysis_history h ON h.user_id = u.id
    GROUP BY u.id, u.name
    ORDER BY total_analyses DESC, total_optimized DESC
    LIMIT 10
    """
).fetchall()
for i, r in enumerate(rows, start=1):
    print(
        f"{i}. {r['name']} | analyses={r['total_analyses']} | optimized={r['total_optimized']}"
    )

conn.close()
