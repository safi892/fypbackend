"""Quiz creation, assignment, automated evaluation, and teacher reporting."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from fastapi import HTTPException

from app.core.database import get_db_connection, get_db_lock
from app.model_processing import defect_checks
from app.schemas.auth import AuthUser
from app.schemas.quiz import (
    CreateQuizRequest,
    QuizDetailResponse,
    QuizPendingStudent,
    QuizReportResponse,
    QuizReportStudentRow,
    QuizSubmissionAttempt,
    QuizSubmissionHistoryResponse,
    QuizSubmissionResult,
    QuizSummary,
    SubmitQuizRequest,
)
from app.services import deduplication_service, quiz_rule_checker


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _parse_json_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        val = json.loads(raw)
        return [str(x) for x in val] if isinstance(val, list) else []
    except json.JSONDecodeError:
        return []


def _parse_json_dict(raw: str | None) -> dict[str, str]:
    if not raw:
        return {}
    try:
        val = json.loads(raw)
        return {str(k): str(v) for k, v in val.items()} if isinstance(val, dict) else {}
    except json.JSONDecodeError:
        return {}


def _build_summary(row) -> QuizSummary:
    return QuizSummary(
        id=int(row["id"]),
        teacher_id=int(row["teacher_id"]),
        teacher_name=row["teacher_name"],
        title=row["title"],
        description=row["description"],
        required_rules=_parse_json_list(row["required_rules_json"]),
        allow_resubmit=bool(row["allow_resubmit"]),
        created_at=row["created_at"],
        assigned_count=int(row["assigned_count"] or 0),
        submitted_count=int(row["submitted_count"] or 0),
        my_submitted=bool(row["my_submitted"]),
        my_is_passing=None if row["my_is_passing"] is None else bool(row["my_is_passing"]),
        my_attempt_count=int(row["my_attempt_count"] or 0),
    )


def _build_submission(row) -> QuizSubmissionResult:
    return QuizSubmissionResult(
        id=int(row["id"]),
        quiz_id=int(row["quiz_id"]),
        student_id=int(row["student_id"]),
        student_name=row["student_name"] if "student_name" in row.keys() else "",
        file_name=row["file_name"],
        code=row["code"],
        compiles=bool(row["compiles"]),
        compile_error=row["compile_error"],
        rules_passed=_parse_json_list(row["rules_passed_json"]),
        rules_failed=_parse_json_list(row["rules_failed_json"]),
        rule_details=_parse_json_dict(row["rule_details_json"]),
        is_passing=bool(row["is_passing"]),
        attempt_count=int(row["attempt_count"] or 1),
        submitted_at=row["submitted_at"],
    )


def create_quiz(teacher: AuthUser, payload: CreateQuizRequest) -> QuizSummary:
    rules = list(dict.fromkeys(r.strip().lower() for r in payload.required_rules if r.strip()))
    student_ids = list(dict.fromkeys(sid for sid in payload.student_ids if sid != teacher.id))
    if not student_ids:
        raise HTTPException(
            status_code=400, detail="Select at least one other user to assign the quiz"
        )

    now = _utc_now()
    with get_db_lock():
        with get_db_connection() as connection:
            placeholders = ",".join("?" for _ in student_ids)
            valid_rows = connection.execute(
                f"SELECT id FROM users WHERE id IN ({placeholders})", student_ids
            ).fetchall()
            valid_ids = [int(r["id"]) for r in valid_rows]
            if not valid_ids:
                raise HTTPException(status_code=404, detail="No valid students found")

            cursor = connection.execute(
                """
                INSERT INTO quizzes
                (teacher_id, title, description, required_rules_json, allow_resubmit, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    teacher.id,
                    payload.title.strip(),
                    payload.description.strip(),
                    json.dumps(rules),
                    1 if payload.allow_resubmit else 0,
                    now,
                ),
            )
            quiz_id = int(cursor.lastrowid) if cursor.lastrowid is not None else 0

            connection.executemany(
                "INSERT OR IGNORE INTO quiz_assignments (quiz_id, student_id, assigned_at) VALUES (?, ?, ?)",
                [(quiz_id, sid, now) for sid in valid_ids],
            )
            connection.commit()

            row = connection.execute(
                """
                SELECT q.*, u.name AS teacher_name,
                       (SELECT COUNT(*) FROM quiz_assignments qa WHERE qa.quiz_id = q.id) AS assigned_count,
                       (SELECT COUNT(*) FROM quiz_submissions qs WHERE qs.quiz_id = q.id) AS submitted_count,
                       0 AS my_submitted,
                       NULL AS my_is_passing,
                       0 AS my_attempt_count
                FROM quizzes q
                JOIN users u ON u.id = q.teacher_id
                WHERE q.id = ?
                """,
                (quiz_id,),
            ).fetchone()

    return _build_summary(row)


def list_created_quizzes(teacher_id: int) -> list[QuizSummary]:
    with get_db_lock():
        with get_db_connection() as connection:
            rows = connection.execute(
                """
                SELECT q.*, u.name AS teacher_name,
                       (SELECT COUNT(*) FROM quiz_assignments qa WHERE qa.quiz_id = q.id) AS assigned_count,
                       (SELECT COUNT(*) FROM quiz_submissions qs WHERE qs.quiz_id = q.id) AS submitted_count,
                       0 AS my_submitted,
                       NULL AS my_is_passing,
                       0 AS my_attempt_count
                FROM quizzes q
                JOIN users u ON u.id = q.teacher_id
                WHERE q.teacher_id = ?
                ORDER BY q.id DESC
                """,
                (teacher_id,),
            ).fetchall()
    return [_build_summary(r) for r in rows]


def list_assigned_quizzes(student_id: int) -> list[QuizSummary]:
    with get_db_lock():
        with get_db_connection() as connection:
            rows = connection.execute(
                """
                SELECT q.*, u.name AS teacher_name,
                       (SELECT COUNT(*) FROM quiz_assignments qa2 WHERE qa2.quiz_id = q.id) AS assigned_count,
                       (SELECT COUNT(*) FROM quiz_submissions qs2 WHERE qs2.quiz_id = q.id) AS submitted_count,
                       CASE WHEN qs.id IS NOT NULL THEN 1 ELSE 0 END AS my_submitted,
                       qs.is_passing AS my_is_passing,
                       COALESCE(qs.attempt_count, 0) AS my_attempt_count
                FROM quiz_assignments qa
                JOIN quizzes q ON q.id = qa.quiz_id
                JOIN users u ON u.id = q.teacher_id
                LEFT JOIN quiz_submissions qs ON qs.quiz_id = q.id AND qs.student_id = qa.student_id
                WHERE qa.student_id = ?
                ORDER BY q.id DESC
                """,
                (student_id,),
            ).fetchall()
    return [_build_summary(r) for r in rows]


def get_quiz_detail(user_id: int, quiz_id: int) -> QuizDetailResponse:
    with get_db_lock():
        with get_db_connection() as connection:
            row = connection.execute(
                """
                SELECT q.*, u.name AS teacher_name,
                       (SELECT COUNT(*) FROM quiz_assignments qa2 WHERE qa2.quiz_id = q.id) AS assigned_count,
                       (SELECT COUNT(*) FROM quiz_submissions qs2 WHERE qs2.quiz_id = q.id) AS submitted_count,
                       CASE WHEN qs.id IS NOT NULL THEN 1 ELSE 0 END AS my_submitted,
                       qs.is_passing AS my_is_passing,
                       COALESCE(qs.attempt_count, 0) AS my_attempt_count
                FROM quizzes q
                JOIN users u ON u.id = q.teacher_id
                LEFT JOIN quiz_submissions qs ON qs.quiz_id = q.id AND qs.student_id = ?
                WHERE q.id = ?
                  AND (
                    q.teacher_id = ?
                    OR EXISTS (
                        SELECT 1 FROM quiz_assignments qa
                        WHERE qa.quiz_id = q.id AND qa.student_id = ?
                    )
                  )
                """,
                (user_id, quiz_id, user_id, user_id),
            ).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Quiz not found")

            sub_row = connection.execute(
                """
                SELECT qs.*, u.name AS student_name
                FROM quiz_submissions qs
                JOIN users u ON u.id = qs.student_id
                WHERE qs.quiz_id = ? AND qs.student_id = ?
                """,
                (quiz_id, user_id),
            ).fetchone()

    return QuizDetailResponse(
        quiz=_build_summary(row),
        my_submission=_build_submission(sub_row) if sub_row else None,
    )


def submit_solution(
    student: AuthUser, quiz_id: int, payload: SubmitQuizRequest
) -> QuizSubmissionResult:
    with get_db_lock():
        with get_db_connection() as connection:
            quiz_row = connection.execute(
                """
                SELECT q.id, q.required_rules_json, q.allow_resubmit
                FROM quizzes q
                JOIN quiz_assignments qa ON qa.quiz_id = q.id
                WHERE q.id = ? AND qa.student_id = ?
                """,
                (quiz_id, student.id),
            ).fetchone()
            if quiz_row is None:
                raise HTTPException(status_code=404, detail="Quiz not found or not assigned to you")

            prev = connection.execute(
                "SELECT id, attempt_count FROM quiz_submissions WHERE quiz_id = ? AND student_id = ?",
                (quiz_id, student.id),
            ).fetchone()
            if prev is not None and not bool(quiz_row["allow_resubmit"]):
                raise HTTPException(
                    status_code=409,
                    detail="Resubmission is not allowed for this quiz",
                )

            required_rules = _parse_json_list(quiz_row["required_rules_json"])

    # Run compiler and AST rule checks outside the DB lock.
    compile_report = defect_checks.from_compiler(payload.code)
    compiles = compile_report.compile_error is None
    rules_passed, rules_failed, rule_details = quiz_rule_checker.check_rules(
        payload.code, required_rules
    )
    is_passing = compiles and len(rules_failed) == 0
    now = _utc_now()
    file_name = payload.file_name.strip() or "solution.cpp"

    with get_db_lock():
        with get_db_connection() as connection:
            prev = connection.execute(
                "SELECT id, attempt_count FROM quiz_submissions WHERE quiz_id = ? AND student_id = ?",
                (quiz_id, student.id),
            ).fetchone()
            if prev is not None:
                attempt_count = int(prev["attempt_count"] or 1) + 1
                connection.execute(
                    """
                    UPDATE quiz_submissions
                    SET file_name = ?, code = ?, compiles = ?, compile_error = ?,
                        rules_passed_json = ?, rules_failed_json = ?, rule_details_json = ?,
                        is_passing = ?, attempt_count = ?, submitted_at = ?
                    WHERE id = ?
                    """,
                    (
                        file_name,
                        payload.code,
                        1 if compiles else 0,
                        compile_report.compile_error,
                        json.dumps(rules_passed),
                        json.dumps(rules_failed),
                        json.dumps(rule_details),
                        1 if is_passing else 0,
                        attempt_count,
                        now,
                        int(prev["id"]),
                    ),
                )
            else:
                attempt_count = 1
                connection.execute(
                    """
                    INSERT INTO quiz_submissions
                    (quiz_id, student_id, file_name, code, compiles, compile_error,
                     rules_passed_json, rules_failed_json, rule_details_json,
                     is_passing, attempt_count, submitted_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        quiz_id,
                        student.id,
                        file_name,
                        payload.code,
                        1 if compiles else 0,
                        compile_report.compile_error,
                        json.dumps(rules_passed),
                        json.dumps(rules_failed),
                        json.dumps(rule_details),
                        1 if is_passing else 0,
                        attempt_count,
                        now,
                    ),
                )
            connection.execute(
                """
                INSERT INTO quiz_submission_history
                (quiz_id, student_id, attempt_number, file_name, code, compiles, compile_error,
                 rules_passed_json, rules_failed_json, is_passing, submitted_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    quiz_id,
                    student.id,
                    attempt_count,
                    file_name,
                    payload.code,
                    1 if compiles else 0,
                    compile_report.compile_error,
                    json.dumps(rules_passed),
                    json.dumps(rules_failed),
                    1 if is_passing else 0,
                    now,
                ),
            )
            connection.commit()

            sub_row = connection.execute(
                """
                SELECT qs.*, u.name AS student_name
                FROM quiz_submissions qs
                JOIN users u ON u.id = qs.student_id
                WHERE qs.quiz_id = ? AND qs.student_id = ?
                """,
                (quiz_id, student.id),
            ).fetchone()

    return _build_submission(sub_row)


def _find_duplicate_matches(sub_rows: list) -> dict[int, list[str]]:
    """Reuse AST deduplication to flag students who submitted matching logic."""
    if len(sub_rows) < 2:
        return {}
    virtual_files = [
        {"name": f"{row['student_id']}::{row['student_name']}", "content": row["code"]}
        for row in sub_rows
    ]
    dedup = deduplication_service.deduplicate_files(virtual_files)
    matches: dict[int, set[str]] = {}
    for dup in dedup.get("duplicates", []):
        file_tag = str(dup.get("file", ""))
        orig_tag = str(dup.get("duplicate_of_file", ""))
        if "::" not in file_tag or "::" not in orig_tag:
            continue
        f_id_str, f_name = file_tag.split("::", 1)
        o_id_str, o_name = orig_tag.split("::", 1)
        if f_id_str == o_id_str:
            continue
        f_id, o_id = int(f_id_str), int(o_id_str)
        matches.setdefault(f_id, set()).add(o_name)
        matches.setdefault(o_id, set()).add(f_name)
    return {sid: sorted(names) for sid, names in matches.items()}


def get_quiz_report(teacher_id: int, quiz_id: int) -> QuizReportResponse:
    with get_db_lock():
        with get_db_connection() as connection:
            quiz_row = connection.execute(
                "SELECT id, title, required_rules_json FROM quizzes WHERE id = ? AND teacher_id = ?",
                (quiz_id, teacher_id),
            ).fetchone()
            if quiz_row is None:
                raise HTTPException(status_code=404, detail="Quiz not found")

            assigned_rows = connection.execute(
                """
                SELECT u.id, u.name
                FROM quiz_assignments qa
                JOIN users u ON u.id = qa.student_id
                WHERE qa.quiz_id = ?
                ORDER BY u.name ASC
                """,
                (quiz_id,),
            ).fetchall()

            sub_rows = connection.execute(
                """
                SELECT qs.*, u.name AS student_name
                FROM quiz_submissions qs
                JOIN users u ON u.id = qs.student_id
                WHERE qs.quiz_id = ?
                ORDER BY qs.submitted_at DESC
                """,
                (quiz_id,),
            ).fetchall()

    dup_map = _find_duplicate_matches(sub_rows)
    submitted_ids = {int(r["student_id"]) for r in sub_rows}
    pending = [
        QuizPendingStudent(id=int(r["id"]), name=r["name"])
        for r in assigned_rows
        if int(r["id"]) not in submitted_ids
    ]

    report_rows: list[QuizReportStudentRow] = []
    compiled_count = 0
    compile_error_count = 0
    rules_passed_count = 0
    passing_count = 0
    duplicate_count = 0

    for row in sub_rows:
        sid = int(row["student_id"])
        compiles = bool(row["compiles"])
        rules_passed = _parse_json_list(row["rules_passed_json"])
        rules_failed = _parse_json_list(row["rules_failed_json"])
        rule_details = _parse_json_dict(row["rule_details_json"])
        is_passing = bool(row["is_passing"])
        dups = dup_map.get(sid, [])

        if compiles:
            compiled_count += 1
        else:
            compile_error_count += 1
        if len(rules_failed) == 0:
            rules_passed_count += 1
        if is_passing:
            passing_count += 1
        if dups:
            duplicate_count += 1

        report_rows.append(
            QuizReportStudentRow(
                student_id=sid,
                student_name=row["student_name"],
                file_name=row["file_name"],
                code=row["code"],
                compiles=compiles,
                compile_error=row["compile_error"],
                rules_passed=rules_passed,
                rules_failed=rules_failed,
                rule_details=rule_details,
                is_passing=is_passing,
                attempt_count=int(row["attempt_count"] or 1),
                submitted_at=row["submitted_at"],
                duplicate_matches=dups,
            )
        )

    return QuizReportResponse(
        quiz_id=int(quiz_row["id"]),
        title=quiz_row["title"],
        required_rules=_parse_json_list(quiz_row["required_rules_json"]),
        assigned_count=len(assigned_rows),
        submitted_count=len(report_rows),
        pending_count=len(pending),
        compiled_count=compiled_count,
        compile_error_count=compile_error_count,
        rules_passed_count=rules_passed_count,
        passing_count=passing_count,
        duplicate_count=duplicate_count,
        submissions=report_rows,
        pending_students=pending,
    )


def get_student_submission_history(
    teacher_id: int, quiz_id: int, student_id: int
) -> QuizSubmissionHistoryResponse:
    """Return every recorded attempt for one student on a teacher's quiz."""
    with get_db_lock():
        with get_db_connection() as connection:
            quiz_row = connection.execute(
                "SELECT id FROM quizzes WHERE id = ? AND teacher_id = ?",
                (quiz_id, teacher_id),
            ).fetchone()
            if quiz_row is None:
                raise HTTPException(status_code=404, detail="Quiz not found")

            user_row = connection.execute(
                "SELECT name FROM users WHERE id = ?", (student_id,)
            ).fetchone()
            student_name = user_row["name"] if user_row else ""

            hist_rows = connection.execute(
                """
                SELECT attempt_number, file_name, code, compiles, compile_error,
                       rules_passed_json, rules_failed_json, is_passing, submitted_at
                FROM quiz_submission_history
                WHERE quiz_id = ? AND student_id = ?
                ORDER BY attempt_number DESC, id DESC
                """,
                (quiz_id, student_id),
            ).fetchall()

            # Fallback for submissions created before history tracking was added.
            if not hist_rows:
                hist_rows = connection.execute(
                    """
                    SELECT attempt_count AS attempt_number, file_name, code, compiles, compile_error,
                           rules_passed_json, rules_failed_json, is_passing, submitted_at
                    FROM quiz_submissions
                    WHERE quiz_id = ? AND student_id = ?
                    """,
                    (quiz_id, student_id),
                ).fetchall()

    attempts = [
        QuizSubmissionAttempt(
            attempt_number=int(r["attempt_number"] or 1),
            file_name=r["file_name"],
            code=r["code"],
            compiles=bool(r["compiles"]),
            compile_error=r["compile_error"],
            rules_passed=_parse_json_list(r["rules_passed_json"]),
            rules_failed=_parse_json_list(r["rules_failed_json"]),
            is_passing=bool(r["is_passing"]),
            submitted_at=r["submitted_at"],
        )
        for r in hist_rows
    ]
    return QuizSubmissionHistoryResponse(
        quiz_id=quiz_id,
        student_id=student_id,
        student_name=student_name,
        attempts=attempts,
    )
