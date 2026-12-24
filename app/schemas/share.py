"""Request/response shapes for sharing code between users.

Problem solved: the client needs one stable contract for sending code and for
listing what is waiting in the recipient's inbox. Sender email is deliberately
absent: the recipient only learns a display name, not an address.
"""

from pydantic import BaseModel, Field, field_validator


class CreateShareRequest(BaseModel):
    recipient_id: int = Field(..., gt=0, description="User id from GET /shares/recipients")
    title: str = Field(..., min_length=1, max_length=200, description="File name")
    language: str = Field(default="cpp", max_length=20, description="Language hint")
    code: str = Field(..., min_length=1, max_length=200_000, description="Source code")
    note: str | None = Field(default=None, max_length=500, description="Optional message")
    explanation: str | None = Field(
        default=None,
        max_length=20_000,
        description="The sender's analysis explanation, so the reader sees the same result",
    )
    commented_code: str | None = Field(
        default=None,
        max_length=400_000,
        description="The sender's annotated code, so the reader sees the same result",
    )


class ReturnShareRequest(BaseModel):
    """Send an updated copy of a shared snippet back to the original sender."""

    code: str = Field(..., min_length=1, max_length=200_000, description="Updated source code")
    note: str | None = Field(default=None, max_length=500, description="Optional message")
    explanation: str | None = Field(
        default=None, max_length=20_000, description="Analysis of the updated code"
    )
    commented_code: str | None = Field(
        default=None, max_length=400_000, description="Annotated updated code"
    )

    @field_validator("code")
    @classmethod
    def code_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("code must not be blank")
        return value


class ShareRecipient(BaseModel):
    """A selectable recipient. Deliberately no email: the directory shows names."""

    id: int
    name: str


class ShareRecipientsResponse(BaseModel):
    recipients: list[ShareRecipient]


class ShareItem(BaseModel):
    id: int
    sender_id: int
    sender_name: str
    recipient_id: int
    recipient_name: str
    title: str
    language: str
    code: str
    note: str | None = None
    explanation: str | None = Field(default=None, description="Sender's analysis, if shared")
    commented_code: str | None = Field(default=None, description="Sender's annotated code")
    created_at: str
    read_at: str | None = Field(default=None, description="Set when the recipient read it")
    parent_share_id: int | None = Field(
        default=None, description="The share this one answers (set on returned code)"
    )
    parent_title: str | None = Field(
        default=None, description="Title of the share this one answers, if it still exists"
    )
    returned_at: str | None = Field(
        default=None, description="Set when the recipient sent updated code back"
    )
    returned_by_name: str | None = Field(
        default=None, description="Latest person who returned updated code on this share"
    )


class ShareListResponse(BaseModel):
    items: list[ShareItem]
    total: int
    limit: int
    offset: int


class SharePersonCount(BaseModel):
    """One counterparty and how many shares exist with them (API-computed)."""

    user_id: int
    name: str
    share_count: int
    unread_count: int
    read_count: int


class ShareStatsResponse(BaseModel):
    """How many distinct users are on each side of the caller's sharing."""

    received_from_users: int
    received_total: int
    unread_received: int
    sent_to_users: int
    sent_total: int
    received_from: list[SharePersonCount] = Field(default_factory=list)
    sent_to: list[SharePersonCount] = Field(default_factory=list)


class ShareUpdateItem(BaseModel):
    """One recorded update to a shared snippet."""

    id: int
    share_id: int
    updated_by: int
    updated_by_name: str
    code: str
    note: str | None = None
    created_at: str


class ShareUpdateHistoryResponse(BaseModel):
    share_id: int
    updates: list[ShareUpdateItem]


class ShareActionResponse(BaseModel):
    message: str
