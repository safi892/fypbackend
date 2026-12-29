# Task 24: JOIN & GROUP BY Queries (Code Sharing & User Activity)

**Supervisor might say:**
- "Show which users shared the most code with others."
- "Show who received the most shares (and how many are unread)."
- "Show each user's total analyses, shares sent, and shares received."

## How `JOIN` works in 1 sentence
A `JOIN` connects two tables using a matching ID column (e.g., `code_shares.sender_id = users.id`) so you can show the **user's name** instead of just a number ID.

## Files in this folder
- `queries.sql` — Ready-to-run SQL queries
- `run_queries.py` — Run against `app.db` from `fyp_backend/`
