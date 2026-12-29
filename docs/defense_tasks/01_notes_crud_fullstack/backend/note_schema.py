"""Copy this file to: fyp_backend/app/schemas/note.py"""

from pydantic import BaseModel, Field


class CreateNoteRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=5000)
    share_id: int | None = Field(default=None)


class UpdateNoteRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=5000)


class NoteItem(BaseModel):
    id: int
    user_id: int
    title: str
    content: str
    share_id: int | None = None
    created_at: str


class NoteListResponse(BaseModel):
    items: list[NoteItem]
    total: int
