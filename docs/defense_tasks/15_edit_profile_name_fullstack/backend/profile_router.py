"""Copy this file to: fyp_backend/app/routers/profile.py
Then add to app/main.py:
    from app.routers.profile import router as profile_router
    app.include_router(profile_router)
"""

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.services.auth_service import require_user

router = APIRouter(prefix="/auth")


class UpdateProfileRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)


class UpdateProfileResponse(BaseModel):
    id: int
    name: str
    email: str
    message: str


@router.put(
    "/profile",
    response_model=UpdateProfileResponse,
    dependencies=[Depends(bearer_scheme)],
)
def update_profile(
    payload: UpdateProfileRequest,
    authorization: str | None = Header(default=None),
) -> UpdateProfileResponse:
    user = require_user(authorization)
    new_name = payload.name.strip()
    if not new_name:
        raise HTTPException(status_code=400, detail="Name cannot be blank")

    with get_db_lock():
        with get_db_connection() as conn:
            conn.execute(
                "UPDATE users SET name = ? WHERE id = ?",
                (new_name, user.id),
            )
            conn.commit()

    return UpdateProfileResponse(
        id=user.id,
        name=new_name,
        email=user.email,
        message="Profile updated",
    )
