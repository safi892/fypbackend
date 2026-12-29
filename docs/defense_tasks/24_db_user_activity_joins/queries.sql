-- 1. Top users who SENT the most code shares
SELECT
    u.id,
    u.name,
    COUNT(s.id) AS shares_sent
FROM users u
JOIN code_shares s ON s.sender_id = u.id
WHERE s.deleted_by_sender = 0
GROUP BY u.id, u.name
ORDER BY shares_sent DESC
LIMIT 10;

-- 2. Users who RECEIVED the most shares (plus unread count)
SELECT
    u.id,
    u.name,
    COUNT(s.id) AS shares_received,
    SUM(CASE WHEN s.read_at IS NULL THEN 1 ELSE 0 END) AS unread_count
FROM users u
JOIN code_shares s ON s.recipient_id = u.id
WHERE s.deleted_by_recipient = 0
GROUP BY u.id, u.name
ORDER BY shares_received DESC
LIMIT 10;

-- 3. Full list of shares showing BOTH sender name and recipient name
SELECT
    s.id,
    s.title,
    sender.name AS sender_name,
    recipient.name AS recipient_name,
    s.created_at
FROM code_shares s
JOIN users sender ON sender.id = s.sender_id
JOIN users recipient ON recipient.id = s.recipient_id
ORDER BY s.id DESC
LIMIT 20;

-- 4. Shares that were updated/returned the most times
SELECT
    s.id,
    s.title,
    COUNT(u.id) AS update_count
FROM code_shares s
LEFT JOIN code_share_updates u ON u.share_id = s.id
GROUP BY s.id, s.title
ORDER BY update_count DESC
LIMIT 10;
