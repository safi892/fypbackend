-- 1. SELECT (read rows)
SELECT id, name, email, analyze_count, optimize_count
FROM users
WHERE analyze_count >= 1
ORDER BY analyze_count DESC
LIMIT 10;

-- 2. INSERT (add a new row)
INSERT INTO analysis_history
    (user_id, input_code, commented_code, explanation, source, created_at)
VALUES
    (1, 'int add(int a,int b){return a+b;}', '// adds a and b', 'Adds two ints', 'manual', datetime('now'));

-- 3. UPDATE (change an existing row — ALWAYS include WHERE!)
UPDATE users
SET name = 'Updated Name'
WHERE id = 1;

-- 4. DELETE (remove a row — ALWAYS include WHERE!)
DELETE FROM analysis_history
WHERE id = 999999;

-- 5. ALTER TABLE (add a new column to an existing table without deleting data)
ALTER TABLE users ADD COLUMN roll_number TEXT;

-- 6. CHECK what tables & columns exist in SQLite
SELECT name FROM sqlite_master WHERE type = 'table';
PRAGMA table_info(users);
