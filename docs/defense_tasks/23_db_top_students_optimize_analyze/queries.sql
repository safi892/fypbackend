-- 1. Top 10 students by TOTAL usage (analyze + optimize)
SELECT
    id,
    name,
    analyze_count,
    optimize_count,
    (analyze_count + optimize_count) AS total_count
FROM users
ORDER BY total_count DESC, optimize_count DESC
LIMIT 10;

-- 2. Top 10 students who use OPTIMIZE the most
SELECT id, name, optimize_count, analyze_count
FROM users
WHERE optimize_count > 0
ORDER BY optimize_count DESC, analyze_count DESC
LIMIT 10;

-- 3. Top 10 students who use ANALYZE the most
SELECT id, name, analyze_count, optimize_count
FROM users
WHERE analyze_count > 0
ORDER BY analyze_count DESC, optimize_count DESC
LIMIT 10;

-- 4. Count directly from analysis_history table (real rows, not cached counter)
SELECT
    u.id,
    u.name,
    COUNT(h.id) AS total_analyses,
    SUM(CASE WHEN h.optimized_code IS NOT NULL THEN 1 ELSE 0 END) AS total_optimized
FROM users u
LEFT JOIN analysis_history h ON h.user_id = u.id
GROUP BY u.id, u.name
ORDER BY total_analyses DESC, total_optimized DESC
LIMIT 10;

-- 5. Students who NEVER used optimize yet
SELECT id, name, analyze_count, optimize_count
FROM users
WHERE optimize_count = 0
ORDER BY analyze_count DESC;
