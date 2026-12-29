-- 1. Number of analyses per day (most recent days first)
SELECT
    substr(created_at, 1, 10) AS day,
    COUNT(*) AS total_analyses
FROM analysis_history
GROUP BY day
ORDER BY day DESC
LIMIT 14;

-- 2. Analyses done in the last 7 days
SELECT
    h.id,
    u.name AS user_name,
    substr(h.created_at, 1, 10) AS day,
    h.source
FROM analysis_history h
JOIN users u ON u.id = h.user_id
WHERE substr(h.created_at, 1, 10) >= date('now', '-7 days')
ORDER BY h.id DESC;

-- 3. Most recently registered users
SELECT id, name, email, substr(created_at, 1, 10) AS joined_date
FROM users
ORDER BY id DESC
LIMIT 10;

-- 4. Shares sent per day
SELECT
    substr(created_at, 1, 10) AS day,
    COUNT(*) AS shares_sent
FROM code_shares
GROUP BY day
ORDER BY day DESC
LIMIT 14;
