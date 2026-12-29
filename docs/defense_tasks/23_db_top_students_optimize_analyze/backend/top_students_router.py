"""Copy this file to: fyp_backend/app/routers/top_students.py
Then add to app/main.py:
    from app.routers.top_students import router as top_students_router
    app.include_router(top_students_router)
"""

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.core.database import get_db_connection, get_db_lock

router = APIRouter(prefix="/db")


class TopStudentRow(BaseModel):
    id: int
    name: str
    analyze_count: int
    optimize_count: int
    total_count: int


class TopStudentsResponse(BaseModel):
    sort_by: str
    students: list[TopStudentRow]


@router.get("/top-students", response_model=TopStudentsResponse)
def top_students(
    sort_by: str = Query(default="total", pattern="^(total|analyze|optimize)$"),
    limit: int = Query(default=10, ge=1, le=50),
) -> TopStudentsResponse:
    order_sql = {
        "analyze": "analyze_count DESC, optimize_count DESC",
        "optimize": "optimize_count DESC, analyze_count DESC",
        "total": "(analyze_count + optimize_count) DESC, optimize_count DESC",
    }[sort_by]

    with get_db_lock():
        with get_db_connection() as conn:
            rows = conn.execute(
                f"""
                SELECT id, name, analyze_count, optimize_count,
                       (analyze_count + optimize_count) AS total_count
                FROM users
                ORDER BY {order_sql}, id ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

    return TopStudentsResponse(
        sort_by=sort_by,
        students=[TopStudentRow(**dict(r)) for r in rows],
    )
