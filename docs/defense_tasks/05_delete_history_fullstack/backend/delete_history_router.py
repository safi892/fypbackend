"""Copy this file to: fyp_backend/app/routers/delete_history.py
Then add to app/main.py:
    from app.routers.delete_history import router as delete_history_router
    app.include_router(delete_history_router)
"""

from fastapi import APIRouter, Depends, Header, HTTPException

from app.core.database import get_db_connection, get_db_lock
from app.core.security import bearer_scheme
from app.services.auth_service import require_user

router = APIRouter()


@router.delete(
    "/analyze/history/{entry_id}",
    dependencies=[Depends(bearer_scheme)],
)
def delete_history_entry(
    entry_id: int,
    authorization: str | None = Header(default=None),
) -> dict[str, str]:
    user = require_user(authorization)
    with get_db_lock():
        with get_db_connection() as conn:
            cur = conn.execute(
                "DELETE FROM analysis_history WHERE id = ? AND user_id = ?",
                (entry_id, user.id),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="History entry not found")
    return {"message": "History entry deleted"}
