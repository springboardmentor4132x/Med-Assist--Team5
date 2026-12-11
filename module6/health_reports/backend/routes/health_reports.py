"""
FastAPI routes for Module 6: Patient Health Summary & History / Health Reports.
"""

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from backend.database.models import User
from backend.services.security import get_current_user, get_db
from module6.health_reports.backend.schemas.health_report_schema import (
    HealthReportDetailResponse,
    HealthReportGenerateRequest,
    HealthSummaryResponse,
    PaginatedHistoryResponse,
)
from module6.health_reports.backend.services.health_report_service import (
    generate_and_store_pdf,
    generate_or_get_health_report,
    get_health_report_detail,
    get_health_summary,
    list_assessment_history,
)

router = APIRouter(
    prefix="/health-reports",
    tags=["Module 6 - Health Reports & Summary"],
)


@router.get(
    "/summary",
    response_model=HealthSummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Patient Health Summary",
    description=(
        "Retrieves the authenticated patient's profile, assessment totals, latest "
        "assessment status, and integrated module outputs."
    ),
)
def read_health_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HealthSummaryResponse:
    return get_health_summary(db=db, user=current_user)


@router.get(
    "",
    response_model=PaginatedHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="List Patient Assessment History",
    description="Returns paginated assessment history ordered latest-first.",
)
def read_assessment_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedHistoryResponse:
    return list_assessment_history(
        db=db,
        user=current_user,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/generate",
    response_model=HealthReportDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate or Retrieve Health Report for Assessment",
    description=(
        "Creates a health report linking stored assessment and module outputs, or "
        "returns the existing report without duplicating records."
    ),
)
def create_health_report(
    payload: HealthReportGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HealthReportDetailResponse:
    return generate_or_get_health_report(db=db, user=current_user, payload=payload)


@router.get(
    "/{report_id}",
    response_model=HealthReportDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Health Report Details",
    description="Retrieves full details of a historical health report owned by the patient.",
)
def read_health_report_detail(
    report_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HealthReportDetailResponse:
    return get_health_report_detail(db=db, user=current_user, report_id=report_id)


@router.get(
    "/{report_id}/download",
    status_code=status.HTTP_200_OK,
    summary="Download Health Report PDF",
    description="Generates and streams a downloadable PDF report for the owning patient.",
)
def download_health_report_pdf(
    report_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    pdf_bytes, filename = generate_and_store_pdf(
        db=db,
        user=current_user,
        report_id=report_id,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
