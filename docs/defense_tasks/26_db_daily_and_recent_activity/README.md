# Task 26: Daily & Recent Activity Queries (Dates in SQLite)

**Supervisor might say:**
- "Show how many analyses were done each day."
- "Show all analyses from the last 7 days."
- "Show the most recently registered users."

## Files in this folder
- `queries.sql` — Ready-to-run SQL queries using `substr(created_at, 1, 10)` and `date('now', '-7 days')`
- `run_queries.py` — Run against `app.db` from `fyp_backend/`
