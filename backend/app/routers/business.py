"""Business performance analysis router."""

import re
from typing import Tuple

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from backend.app.core.security import require_analyst_or_admin
from backend.app.models.user import User
from backend.app.schemas.business import (
    BusinessAnalyzeRequest,
    BusinessAnalyzeResponse,
    BusinessUploadAnalyzeResponse,
)
from backend.app.services.business_service import (
    analyze_business_performance,
    analyze_uploaded_financials,
    get_sample_financials_csv,
)

# Existing v1 router preserved for backward compatibility
router = APIRouter(prefix="/business", tags=["Business Performance"])

# Phase 5 router mounted at /api/business
api_business_router = APIRouter(prefix="/business", tags=["Business Performance"])


def _parse_multipart_without_extra_deps(
    body: bytes,
    content_type: str,
) -> Tuple[bytes, str, str]:
    """Extract uploaded file bytes, filename, and optional company_name from multipart body."""
    match = re.search(r'boundary=([^;\s]+)', content_type)
    if not match:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing multipart boundary header.",
        )

    boundary = match.group(1).strip('"').encode("utf-8")
    parts = body.split(b"--" + boundary)

    file_bytes = b""
    filename = "upload.csv"
    company_name = "FinSight Uploaded Corp"

    for part in parts:
        if b"\r\n\r\n" not in part:
            continue
        header_raw, payload = part.split(b"\r\n\r\n", 1)
        payload = payload.rstrip(b"\r\n")
        if payload.endswith(b"--"):
            payload = payload[:-2].rstrip(b"\r\n")
        headers_text = header_raw.decode("utf-8", errors="ignore")

        fn_match = re.search(r'filename="([^"]+)"', headers_text)
        if fn_match:
            filename = fn_match.group(1)
            file_bytes = payload
        elif 'name="company_name"' in headers_text:
            company_name = payload.decode("utf-8", errors="ignore").strip() or company_name

    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file field found in multipart upload.",
        )
    return file_bytes, filename, company_name


async def _extract_uploaded_payload(request: Request) -> Tuple[bytes, str, str]:
    """Read CSV/Excel bytes from multipart/form-data or raw request body."""
    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" in content_type.lower():
        try:
            form = await request.form()
            upload = form.get("file")
            if upload is None or not hasattr(upload, "read"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Multipart form must include a 'file' upload.",
                )
            raw = await upload.read()
            company = str(form.get("company_name") or "FinSight Uploaded Corp")
            return raw, str(getattr(upload, "filename", "upload.csv")), company
        except (RuntimeError, AssertionError):
            # Fallback when python-multipart is not installed in the environment
            raw_body = await request.body()
            return _parse_multipart_without_extra_deps(raw_body, content_type)

    raw_body = await request.body()
    if not raw_body:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty upload body. Provide a CSV or Excel file.",
        )
    filename = request.headers.get("x-filename", "upload.csv")
    return raw_body, filename, "FinSight Uploaded Corp"


@router.post(
    "/analyze",
    response_model=BusinessAnalyzeResponse,
    summary="Analyze business financial KPIs and project revenue trends (v1)",
)
def analyze_business(
    payload: BusinessAnalyzeRequest,
    _current_user: User = Depends(require_analyst_or_admin),
) -> BusinessAnalyzeResponse:
    """Evaluate margins, growth, anomalies, and forward KPI projections."""
    return analyze_business_performance(payload)


@api_business_router.post(
    "/analyze",
    response_model=BusinessUploadAnalyzeResponse,
    summary="Upload CSV/Excel financials for KPI, forecast, anomaly & insight analysis",
)
async def analyze_uploaded_business_file(
    request: Request,
    _current_user: User = Depends(require_analyst_or_admin),
) -> BusinessUploadAnalyzeResponse:
    """Parse uploaded CSV/Excel financial data and return KPIs, forecast, anomalies, and health score."""
    file_bytes, filename, company_name = await _extract_uploaded_payload(request)
    return analyze_uploaded_financials(
        file_bytes=file_bytes,
        filename=filename,
        company_name=company_name,
    )


@api_business_router.get(
    "/sample",
    summary="Download sample CSV financials template",
)
def download_sample_business_csv(
    _current_user: User = Depends(require_analyst_or_admin),
) -> Response:
    """Return a ready-to-upload sample CSV file with all expected financial columns."""
    csv_text = get_sample_financials_csv()
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="finsight_sample_financials.csv"'
        },
    )
