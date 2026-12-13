"""Shared response schemas including health check and financial disclaimer."""

from typing import Literal
from pydantic import BaseModel, Field

from backend.app.core.config import DISCLAIMER_TEXT


class DisclaimerMixin(BaseModel):
    """Base schema attaching the mandatory non-financial-advice disclaimer."""

    disclaimer: str = Field(
        default=DISCLAIMER_TEXT,
        description="Mandatory informational-only disclaimer.",
    )
    model_status: Literal["scaffold_stub", "trained_artifact"] = Field(
        default="scaffold_stub",
        description="Indicates whether a trained artifact or Phase 1 scaffold was used.",
    )


class HealthResponse(BaseModel):
    """Health-check endpoint response."""

    status: str = Field(default="ok")
    app_name: str
    version: str
    environment: str
    phase: str = "Phase 1 (Scaffold)"
    database: str
    redis: str
    disclaimer: str = DISCLAIMER_TEXT
