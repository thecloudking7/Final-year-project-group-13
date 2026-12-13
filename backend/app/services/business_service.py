"""Business performance KPI analytics and revenue forecasting service."""

import statistics
from typing import List

from fastapi import HTTPException, status

from backend.app.schemas.business import (
    BUSINESS_DISCLAIMER,
    BusinessAnalyzeRequest,
    BusinessAnalyzeResponse,
    BusinessAnomaly,
    BusinessForecastPoint,
    BusinessInsight,
    BusinessKPIs,
    BusinessPeriodPoint,
    BusinessUploadAnalyzeResponse,
)
from backend.app.services.model_loader import model_registry
from ml.business.analytics import (
    generate_sample_financials_csv,
    run_business_analytics_pipeline,
)


def analyze_business_performance(payload: BusinessAnalyzeRequest) -> BusinessAnalyzeResponse:
    """Legacy Phase 1 endpoint preserved for API stability."""
    artifact = model_registry.get_artifact_path("business")
    model_status = "trained_artifact" if artifact else "scaffold_stub"

    revenues = [rec.revenue for rec in payload.records]
    mean_rev = statistics.mean(revenues)
    stdev_rev = statistics.stdev(revenues) if len(revenues) > 1 else 0.0

    timeline: List[BusinessForecastPoint] = []
    anomaly_periods: List[str] = []
    margins: List[float] = []

    for rec in payload.records:
        net_profit = round(rec.revenue - rec.operating_cost, 2)
        margin_pct = round((net_profit / rec.revenue) * 100.0, 2) if rec.revenue > 0 else 0.0
        margins.append(margin_pct)

        z_score = abs(rec.revenue - mean_rev) / stdev_rev if stdev_rev > 0 else 0.0
        is_anomaly = z_score >= 1.75 or net_profit < 0
        if is_anomaly:
            anomaly_periods.append(rec.period)

        timeline.append(
            BusinessForecastPoint(
                period=rec.period,
                revenue=round(rec.revenue, 2),
                operating_cost=round(rec.operating_cost, 2),
                net_profit=net_profit,
                profit_margin_pct=margin_pct,
                is_anomaly=is_anomaly,
                kind="actual",
            )
        )

    first_rev = payload.records[0].revenue
    last_rev = payload.records[-1].revenue
    last_cost = payload.records[-1].operating_cost
    rev_step = (last_rev - first_rev) / max(len(payload.records) - 1, 1)
    cost_ratio = (last_cost / last_rev) if last_rev > 0 else 0.7

    for idx in range(1, payload.forecast_periods + 1):
        proj_rev = round(max(0.0, last_rev + rev_step * idx), 2)
        proj_cost = round(proj_rev * cost_ratio, 2)
        proj_profit = round(proj_rev - proj_cost, 2)
        proj_margin = round((proj_profit / proj_rev) * 100.0, 2) if proj_rev > 0 else 0.0

        timeline.append(
            BusinessForecastPoint(
                period=f"F+{idx}",
                revenue=proj_rev,
                operating_cost=proj_cost,
                net_profit=proj_profit,
                profit_margin_pct=proj_margin,
                is_anomaly=False,
                kind="forecast",
            )
        )

    total_revenue = round(sum(revenues), 2)
    avg_margin = round(statistics.mean(margins), 2) if margins else 0.0
    growth_pct = round(((last_rev - first_rev) / first_rev) * 100.0, 2) if first_rev > 0 else 0.0

    return BusinessAnalyzeResponse(
        model_status=model_status,
        disclaimer=BUSINESS_DISCLAIMER,
        company_name=payload.company_name,
        total_revenue=total_revenue,
        average_profit_margin_pct=avg_margin,
        revenue_growth_pct=growth_pct,
        anomaly_periods=anomaly_periods,
        timeline=timeline,
    )


def analyze_uploaded_financials(
    file_bytes: bytes,
    filename: str = "financials.csv",
    company_name: str = "Uploaded Financial Dataset",
) -> BusinessUploadAnalyzeResponse:
    """Validate uploaded CSV/Excel financials and compute KPIs, forecast, anomalies, and insights."""
    try:
        result = run_business_analytics_pipeline(
            file_bytes=file_bytes,
            filename=filename,
            company_name=company_name,
            forecast_periods=6,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    timeline_pts = [BusinessPeriodPoint(**pt) for pt in result["timeline"]]
    forecast_pts = [pt for pt in timeline_pts if pt.kind == "forecast"]

    return BusinessUploadAnalyzeResponse(
        company_name=result["company_name"],
        periods_analyzed=result["periods_analyzed"],
        forecast_method=result["forecast_method"],
        financial_health_score=result["financial_health_score"],
        kpis=BusinessKPIs(**result["kpis"]),
        forecast=forecast_pts,
        timeline=timeline_pts,
        anomalies=[BusinessAnomaly(**item) for item in result["anomalies"]],
        insights=[BusinessInsight(**ins) for ins in result["insights"]],
        disclaimer=BUSINESS_DISCLAIMER,
    )


def get_sample_financials_csv() -> str:
    """Return sample financial statement CSV for interactive testing."""
    return generate_sample_financials_csv()
