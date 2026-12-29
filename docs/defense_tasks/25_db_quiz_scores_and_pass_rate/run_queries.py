"""Run from fyp_backend folder:
    python3 docs/defense_tasks/25_db_quiz_scores_and_pass_rate/run_queries.py
"""

import sqlite3

conn = sqlite3.connect("app.db")
conn.row_factory = sqlite3.Row

print("\n=== QUIZ SUMMARY (ASSIGNED / SUBMITTED / PASSED / FAILED) ===")
for r in conn.execute(
    """
    SELECT q.id, q.title,
           COUNT(DISTINCT qa.student_id) AS assigned_count,
           COUNT(DISTINCT qs.student_id) AS submitted_count,
           SUM(CASE WHEN qs.is_passing = 1 THEN 1 ELSE 0 END) AS passed_count,
           SUM(CASE WHEN qs.is_passing = 0 THEN 1 ELSE 0 END) AS failed_count
    FROM quizzes q
    LEFT JOIN quiz_assignments qa ON qa.quiz_id = q.id
    LEFT JOIN quiz_submissions qs ON qs.quiz_id = q.id AND qs.student_id = qa.student_id
    GROUP BY q.id, q.title
    ORDER BY q.id DESC
    """
).fetchall():
    print(
        f"Quiz #{r['id']} '{r['title']}' | assigned={r['assigned_count']} "
        f"| submitted={r['submitted_count']} | passed={r['passed_count']} | failed={r['failed_count']}"
    )

print("\n=== TOP STUDENTS BY QUIZZES PASSED ===")
for r in conn.execute(
    """
    SELECT u.name, COUNT(qs.id) AS passed, SUM(qs.attempt_count) AS attempts
    FROM users u
    JOIN quiz_submissions qs ON qs.student_id = u.id
    WHERE qs.is_passing = 1
    GROUP BY u.id, u.name
    ORDER BY passed DESC, attempts ASC
    LIMIT 10
    """
).fetchall():
    print(f"{r['name']}: passed={r['passed']} (attempts={r['attempts']})")

conn.close()
