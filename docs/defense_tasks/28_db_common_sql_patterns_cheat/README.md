# Task 28: Plain-English SQL Cheat Translator (Emergency Defense Sheet)

Keep this open if you freeze on a database question!

| If Supervisor Says... | SQL Word to Use | Ready Example on Your `app.db` |
|---|---|---|
| *"How many total users / analyses?"* | `COUNT(*)` | `SELECT COUNT(*) FROM users;` |
| *"Show highest / top 5..."* | `ORDER BY ... DESC LIMIT 5` | `SELECT name, optimize_count FROM users ORDER BY optimize_count DESC LIMIT 5;` |
| *"Show only where..."* | `WHERE` | `SELECT * FROM analysis_history WHERE optimization_verified = 1;` |
| *"Show average speedup"* | `AVG(...)` | `SELECT AVG(speedup) FROM analysis_history WHERE speedup IS NOT NULL;` |
| *"Show max / min speedup"* | `MAX(...)` / `MIN(...)` | `SELECT MAX(speedup), MIN(speedup) FROM analysis_history;` |
| *"Count per user / per day"* | `GROUP BY` | `SELECT user_id, COUNT(*) FROM analysis_history GROUP BY user_id;` |
| *"Show user's name instead of user_id"* | `JOIN` | `SELECT u.name, h.explanation FROM analysis_history h JOIN users u ON u.id = h.user_id;` |
| *"Show users with NO records"* | `LEFT JOIN ... WHERE ... IS NULL` | `SELECT u.name FROM users u LEFT JOIN analysis_history h ON h.user_id = u.id WHERE h.id IS NULL;` |
| *"Search by keyword"* | `LIKE '%word%'` | `SELECT id, explanation FROM analysis_history WHERE input_code LIKE '%for%';` |
| *"Remove duplicates from list"* | `DISTINCT` | `SELECT DISTINCT source FROM analysis_history;` |
| *"Groups with more than 3 rows"* | `HAVING COUNT(*) > 3` | `SELECT user_id, COUNT(*) AS c FROM analysis_history GROUP BY user_id HAVING c > 3;` |
| *"Add a new column"* | `ALTER TABLE ... ADD COLUMN` | `ALTER TABLE users ADD COLUMN phone TEXT;` |
| *"Never forget this in Python SQLite"* | `conn.commit()` | Without `commit()`, `INSERT`/`UPDATE`/`DELETE` are NOT saved! |

## How to run ANY single SQL query from Terminal (No DB app needed)
```bash
python3 -c "import sqlite3; c=sqlite3.connect('app.db'); print(c.execute('SELECT COUNT(*) FROM users').fetchall())"
```

## Golden Rule for `UPDATE` and `DELETE`
**Always write `WHERE id = ?`** — otherwise SQLite updates or deletes **every single row** in the table!
