"""
FastAPI routes for Module 5 – Component 2: Preventive Care Suggestions.
"""

from typing import Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.database.models import User
from backend.services.security import get_current_user, get_db
from module5.preventive_care_suggestions.backend.schemas.preventive_care_schema import (
    KnowledgeBaseEntryResponse,
    KnowledgeBaseListResponse,
    PreventiveCareGenerateRequest,
    PreventiveCareResponse,
)
from module5.preventive_care_suggestions.backend.services.preventive_care_rules import (
    PREVENTIVE_CARE_TYPE,
)
from module5.preventive_care_suggestions.backend.services.preventive_care_service import (
    generate_preventive_care,
    get_active_knowledge_base_entries,
    get_preventive_care_for_assessment,
)

router = APIRouter(
    prefix="/api/preventive-care",
    tags=["Module 5 - Preventive Care Suggestions"],
)


@router.post(
    "/generate",
    response_model=PreventiveCareResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate Preventive Care Suggestions",
    description=(
        "Generates evidence-referenced preventive care suggestions from the knowledge "
        "base using available patient assessment, Module 3 prediction, and Module 4 "
        "emergency screening context."
    ),
)
def generate_preventive_care_suggestions(
    payload: PreventiveCareGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PreventiveCareResponse:
    return generate_preventive_care(db=db, user=current_user, payload=payload)


@router.get(
    "/knowledge-base",
    response_model=KnowledgeBaseListResponse,
    status_code=status.HTTP_200_OK,
    summary="List Active Preventive Care Knowledge Base Entries",
    description="Returns active preventive_care entries and verified medical sources.",
)
def list_preventive_care_knowledge_base(
    condition_name: Optional[str] = None,
    db: Session = Depends(get_db),
) -> KnowledgeBaseListResponse:
    entries = get_active_knowledge_base_entries(db=db, condition_name=condition_name)
    return KnowledgeBaseListResponse(
        total_active_rules=len(entries),
        recommendation_type=PREVENTIVE_CARE_TYPE,
        entries=[KnowledgeBaseEntryResponse.model_validate(entry) for entry in entries],
    )


@router.get(
    "/{assessment_id}",
    response_model=PreventiveCareResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Preventive Care Suggestions by Assessment ID",
    description="Retrieves persisted preventive care suggestions for an authenticated user's assessment.",
)
def get_preventive_care_by_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PreventiveCareResponse:
    return get_preventive_care_for_assessment(
        db=db,
        user=current_user,
        assessment_id=assessment_id,
    )
