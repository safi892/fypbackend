"""Copy this file to: fyp_backend/app/routers/admin_users.py
Then add to app/main.py:
    from app.routers.admin_users import router as admin_users_router
    app.include_router(admin_users_router)
"""

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.services.auth_service import require_user

router = APIRouter(prefix="/admin")


class AdminUserItem(BaseModel):
    id: int
    name: str
    email: str
    analyze_count: int
    optimize_count: int
    created_at: str


class AdminUsersResponse(BaseModel):
    users: list[AdminUserItem]
    total: int


@router.get(
    "/users",
    response_model=AdminUsersResponse,
    dependencies=[Depends(bearer_scheme)],
)
def list_all_users(
    authorization: str | None = Header(default=None),
) -> AdminUsersResponse:
    require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, name, email, analyze_count, optimize_count, created_at
                FROM users
                ORDER BY id DESC
                """
            ).fetchall()

    users = [
        AdminUserItem(
            id=int(r["id"]),
            name=r["name"],
            email=r["email"],
            analyze_count=int(r["analyze_count"]),
            optimize_count=int(r["optimize_count"]),
            created_at=r["created_at"],
        )
        for r in rows
    ]
    return AdminUsersResponse(users=users, total=len(users))
