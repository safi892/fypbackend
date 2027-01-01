"""``/analyze/structure`` endpoint — deterministic C++ structure breakdown."""

from fastapi import APIRouter

from app.schemas.structure import StructureRequest, StructureResponse
from app.services.structure_service import analyze_structure

router = APIRouter()


@router.post("/analyze/structure", response_model=StructureResponse)
def structure_breakdown(payload: StructureRequest) -> StructureResponse:
    """Split functions & loops with scope chains and count conditions/booleans/loops."""
    return analyze_structure(payload.code)
