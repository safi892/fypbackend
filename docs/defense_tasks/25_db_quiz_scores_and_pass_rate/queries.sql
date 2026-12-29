-- 1. Summary per quiz: assigned, submitted, passed, failed
SELECT
    q.id,
    q.title,
    COUNT(DISTINCT qa.student_id) AS assigned_count,
    COUNT(DISTINCT qs.student_id) AS submitted_count,
    SUM(CASE WHEN qs.is_passing = 1 THEN 1 ELSE 0 END) AS passed_count,
    SUM(CASE WHEN qs.is_passing = 0 THEN 1 ELSE 0 END) AS failed_count
FROM quizzes q
LEFT JOIN quiz_assignments qa ON qa.quiz_id = q.id
LEFT JOIN quiz_submissions qs ON qs.quiz_id = q.id AND qs.student_id = qa.student_id
GROUP BY q.id, q.title
ORDER BY q.id DESC;

-- 2. Top students by number of quizzes PASSED
SELECT
    u.id,
    u.name,
    COUNT(qs.id) AS quizzes_passed,
    SUM(qs.attempt_count) AS total_attempts
FROM users u
JOIN quiz_submissions qs ON qs.student_id = u.id
WHERE qs.is_passing = 1
GROUP BY u.id, u.name
ORDER BY quizzes_passed DESC, total_attempts ASC
LIMIT 10;

-- 3. Students who were ASSIGNED a quiz but HAVE NOT submitted yet
SELECT
    q.title AS quiz_title,
    u.id AS student_id,
    u.name AS student_name
FROM quiz_assignments qa
JOIN quizzes q ON q.id = qa.quiz_id
JOIN users u ON u.id = qa.student_id
LEFT JOIN quiz_submissions qs
    ON qs.quiz_id = qa.quiz_id AND qs.student_id = qa.student_id
WHERE qs.id IS NULL
ORDER BY q.id DESC, u.name ASC;
