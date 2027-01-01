from pydantic import BaseModel, Field


class HistoryEntry(BaseModel):
    id: int
    title: str | None = Field(default=None, description="File name or user-given title")
    parent_id: int | None = Field(default=None, description="Root history entry ID for versions")
    version: int = Field(default=1, description="Version number (1, 2, 3...)")
    input_code: str = Field(..., description="Original submitted code")
    commented_code: str = Field(..., description="Model output with inline comments")
    explanation: str = Field(..., description="Model explanation summary")
    source: str | None = Field(None, description="Client identifier")
    created_at: str = Field(..., description="ISO timestamp")
    optimized_code: str | None = Field(
        default=None, description="OptimizeResponse.code, or null if never optimized"
    )
    optimization_verified: bool | None = Field(
        default=None, description="OptimizeResponse.verified, or null"
    )
    speedup: float | None = Field(
        default=None, description="OptimizeResponse.speedup multiplier, or null"
    )
    optimization_note: str | None = Field(
        default=None, description="OptimizeResponse.note, or null"
    )


class HistoryListResponse(BaseModel):
    items: list[HistoryEntry]
    total: int
    limit: int
    offset: int


class HistoryVersionsResponse(BaseModel):
    root_id: int
    title: str | None = None
    versions: list[HistoryEntry]


class HistoryDiffLine(BaseModel):
    kind: str = Field(..., description="context | added | removed")
    text: str


class HistoryDiffResponse(BaseModel):
    old_id: int
    new_id: int
    old_version: int
    new_version: int
    title: str | None = None
    added_functions: list[str] = Field(default_factory=list)
    removed_functions: list[str] = Field(default_factory=list)
    modified_functions: list[str] = Field(default_factory=list)
    complexity_delta: int = 0
    complexity_increased: bool = False
    lines: list[HistoryDiffLine] = Field(default_factory=list)
