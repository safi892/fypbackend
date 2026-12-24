"""``/shares`` endpoints — send code to another account and read your inbox.

Problem solved: sharing lives behind the same bearer auth as history, and every
handler resolves the caller before touching a row, so one user can never read or
delete another user's shares.
"""

from fastapi import APIRouter, Depends, Header, Query

from app.core.security import bearer_scheme
from app.schemas.share import (
    CreateShareRequest,
    ReturnShareRequest,
    ShareActionResponse,
    ShareItem,
    ShareListResponse,
    ShareRecipientsResponse,
    ShareStatsResponse,
    ShareUpdateHistoryResponse,
)
from app.services.auth_service import require_user
from app.services.share_service import (
    create_share,
    delete_share,
    list_inbox,
    list_recipients,
    list_sent,
    list_share_updates,
    mark_read,
    return_share,
    share_stats,
)

router = APIRouter(prefix="/shares")


@router.post(
    "",
    response_model=ShareItem,
    dependencies=[Depends(bearer_scheme)],
)
def share_code(
    payload: CreateShareRequest,
    authorization: str | None = Header(default=None),
) -> ShareItem:
    """Send a copy of ``payload.code`` to the account behind ``recipient_id``."""
    user = require_user(authorization)
    return create_share(user, payload)


@router.get(
    "/recipients",
    response_model=ShareRecipientsResponse,
    dependencies=[Depends(bearer_scheme)],
)
def share_recipients(
    authorization: str | None = Header(default=None),
    q: str | None = Query(default=None, max_length=100),
) -> ShareRecipientsResponse:
    """Everyone else you can send code to, newest first. ``q`` matches names."""
    user = require_user(authorization)
    return ShareRecipientsResponse(recipients=list_recipients(user.id, query=q))


@router.get(
    "/stats",
    response_model=ShareStatsResponse,
    dependencies=[Depends(bearer_scheme)],
)
def shared_stats(
    authorization: str | None = Header(default=None),
) -> ShareStatsResponse:
    """Distinct users who sent to the caller, and distinct users the caller sent to."""
    user = require_user(authorization)
    return share_stats(user.id)


@router.get(
    "/inbox",
    response_model=ShareListResponse,
    dependencies=[Depends(bearer_scheme)],
)
def shared_with_me(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ShareListResponse:
    """Shares other users sent to the caller, newest first."""
    user = require_user(authorization)
    items, total = list_inbox(user.id, limit=limit, offset=offset)
    return ShareListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/sent",
    response_model=ShareListResponse,
    dependencies=[Depends(bearer_scheme)],
)
def shared_by_me(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ShareListResponse:
    """Shares the caller sent, newest first."""
    user = require_user(authorization)
    items, total = list_sent(user.id, limit=limit, offset=offset)
    return ShareListResponse(items=items, total=total, limit=limit, offset=offset)


@router.post(
    "/{share_id}/read",
    response_model=ShareItem,
    dependencies=[Depends(bearer_scheme)],
)
def mark_share_read(
    share_id: int,
    authorization: str | None = Header(default=None),
) -> ShareItem:
    """Mark a received share as read. Only the recipient can do this."""
    user = require_user(authorization)
    return mark_read(user.id, share_id)


@router.post(
    "/{share_id}/return",
    response_model=ShareItem,
    dependencies=[Depends(bearer_scheme)],
)
def return_updated_code(
    share_id: int,
    payload: ReturnShareRequest,
    authorization: str | None = Header(default=None),
) -> ShareItem:
    """Update a shared snippet in place and record the change in history.
    Both the sender and recipient can call this while their copy exists."""
    user = require_user(authorization)
    return return_share(user, share_id, payload)


@router.get(
    "/{share_id}/history",
    response_model=ShareUpdateHistoryResponse,
    dependencies=[Depends(bearer_scheme)],
)
def share_update_history(
    share_id: int,
    authorization: str | None = Header(default=None),
) -> ShareUpdateHistoryResponse:
    """Return update history for a share (sender or recipient only)."""
    user = require_user(authorization)
    updates = list_share_updates(user.id, share_id)
    return ShareUpdateHistoryResponse(share_id=share_id, updates=updates)


@router.delete(
    "/{share_id}",
    response_model=ShareActionResponse,
    dependencies=[Depends(bearer_scheme)],
)
def remove_share(
    share_id: int,
    authorization: str | None = Header(default=None),
) -> ShareActionResponse:
    """Remove the share from your side. It disappears for the other side only
    when they remove it too, then the row is deleted."""
    user = require_user(authorization)
    delete_share(user.id, share_id)
    return ShareActionResponse(message="Share removed")
