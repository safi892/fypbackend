"""Request/response schemas for deterministic C++ structure breakdown."""

from pydantic import BaseModel, Field


class StructureRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=200_000, description="C++ source code")


class ConditionCounts(BaseModel):
    if_count: int = 0
    else_if_count: int = 0
    else_count: int = 0
    switch_count: int = 0
    case_count: int = 0
    default_count: int = 0
    ternary_count: int = 0
    total: int = 0


class BooleanCounts(BaseModel):
    and_count: int = 0
    or_count: int = 0
    not_count: int = 0
    total: int = 0


class LoopCounts(BaseModel):
    for_count: int = 0
    range_for_count: int = 0
    while_count: int = 0
    do_while_count: int = 0
    total: int = 0


class ScopeItem(BaseModel):
    kind: str = Field(..., description="class | struct | function | condition | loop | namespace")
    label: str = Field(..., description="Human-readable scope header, e.g. 'if (x > 0)'")
    start_line: int
    end_line: int


class LoopDetail(BaseModel):
    id: int
    loop_type: str = Field(..., description="for | range_for | while | do_while")
    header: str
    start_line: int
    end_line: int
    nesting_depth: int = Field(..., description="1 for outer loop, 2 for loop inside a loop, etc.")
    scopes: list[ScopeItem] = Field(
        default_factory=list,
        description="Enclosing scopes from outermost (e.g. function) to innermost parent",
    )
    code: str


class FunctionBreakdown(BaseModel):
    name: str
    start_line: int
    end_line: int
    line_count: int
    conditions: ConditionCounts
    booleans: BooleanCounts
    loops: LoopCounts
    code: str


class StructureResponse(BaseModel):
    conditions: ConditionCounts
    booleans: BooleanCounts
    loops_summary: LoopCounts
    functions: list[FunctionBreakdown] = Field(default_factory=list)
    loops: list[LoopDetail] = Field(default_factory=list)
    parser: str = "tree-sitter"
