"""Report export router generating downloadable CSV and PDF reports."""

from fastapi import APIRouter, Depends, Response

from backend.app.core.security import require_analyst_or_admin
from backend.app.models.user import User
from backend.app.schemas.phase6 import ReportExportRequest
from backend.app.services.report_service import generate_csv_report, generate_pdf_report

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.post(
    "/export",
    summary="Export module analysis results and charts as CSV or PDF",
)
def export_module_report(
    payload: ReportExportRequest,
    _current_user: User = Depends(require_analyst_or_admin),
) -> Response:
    """Generate a downloadable CSV or PDF report containing summary metrics, chart image, and disclaimer."""
    safe_slug = payload.module_name.lower().replace(" ", "_") or "finsight"
    if payload.format == "csv":
        data = generate_csv_report(payload)
        return Response(
            content=data,
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="finsight_{safe_slug}_report.csv"'
            },
        )

    pdf_bytes = generate_pdf_report(payload)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="finsight_{safe_slug}_report.pdf"'
        },
    )
