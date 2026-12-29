# Task 23: Top Students Who Use Analyze & Optimize (SQL + Python + API)

**Supervisor might say:**
- "Show the top 10 students who use Analyze and Optimize the most."
- "Write a SQL query to rank users by optimize_count / analyze_count / total."
- "Show only students who have done at least 1 optimization."

## Files in this folder
| File | What it is |
|---|---|
| `queries.sql` | Plain SQL queries you can explain or run directly in SQLite |
| `run_queries.py` | Double-click / run `python3 run_queries.py` from `fyp_backend/` to print results live from `app.db` |
| `backend/top_students_router.py` | Full FastAPI endpoint (`GET /db/top-students`) |

## Plain-English SQL Breakdown
- `SELECT id, name, analyze_count, optimize_count` → which columns to show
- `(analyze_count + optimize_count) AS total` → adds the two columns together into a new column called `total`
- `FROM users` → which table to read from
- `WHERE optimize_count > 0` → filter out users who never optimized
- `ORDER BY total DESC` → biggest number first (`DESC` = descending, `ASC` = ascending)
- `LIMIT 10` → only return the top 10 rows
