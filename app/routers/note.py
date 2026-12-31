"""Copy this file to: fyp_backend/app/routers/note.py"""

from fastapi import APIRouter, Depends, Header, Query

from app.core.security import bearer_scheme
from app.schemas.note import CreateNoteRequest, NoteItem, NoteListResponse, UpdateNoteRequest
from app.services.auth_service import require_user
from app.services.note_service import create_note, delete_note, list_notes, update_note

router = APIRouter(prefix="/notes")


@router.post("", response_model=NoteItem, dependencies=[Depends(bearer_scheme)])
def add_note(
    payload: CreateNoteRequest,
    authorization: str | None = Header(default=None),
) -> NoteItem:
    user = require_user(authorization)
    return create_note(user, payload)


@router.get("", response_model=NoteListResponse, dependencies=[Depends(bearer_scheme)])
def get_notes(
    authorization: str | None = Header(default=None),
    share_id: int | None = Query(default=None),
) -> NoteListResponse:
    user = require_user(authorization)
    items = list_notes(user.id, share_id=share_id)
    return NoteListResponse(items=items, total=len(items))


@router.put("/{note_id}", response_model=NoteItem, dependencies=[Depends(bearer_scheme)])
def edit_note(
    note_id: int,
    payload: UpdateNoteRequest,
    authorization: str | None = Header(default=None),
) -> NoteItem:
    user = require_user(authorization)
    return update_note(user.id, note_id, payload)


@router.delete("/{note_id}", dependencies=[Depends(bearer_scheme)])
def remove_note(
    note_id: int,
    authorization: str | None = Header(default=None),
) -> dict[str, str]:
    user = require_user(authorization)
    delete_note(user.id, note_id)
    return {"message": "Note deleted"}
