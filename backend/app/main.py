"""FastAPI application entrypoint for FinSight AI."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import DISCLAIMER_TEXT, get_settings
from backend.app.core.database import Base, engine
from backend.app.routers import (
    auth,
    business,
    explainability,
    fraud,
    health,
    market,
    reports,
    risk,
    stocks,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure database tables exist on application startup."""
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    """Build and configure the FinSight AI FastAPI instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "AI-powered financial analysis platform for fraud detection, stock "
            "prediction, risk assessment, and business performance analytics.\n\n"
            f"**Disclaimer:** {DISCLAIMER_TEXT}"
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Public health-check and front-page market sentiment endpoints
    app.include_router(health.router)
    app.include_router(health.api_health_router, prefix="/api")
    app.include_router(market.router, prefix="/api")
    app.include_router(fraud.api_fraud_router, prefix="/api")
    app.include_router(stocks.api_stocks_router, prefix="/api")
    app.include_router(risk.api_risk_router, prefix="/api")
    app.include_router(business.api_business_router, prefix="/api")
    app.include_router(explainability.router, prefix="/api")
    app.include_router(reports.router, prefix="/api")

    # Versioned API routers
    app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
    app.include_router(fraud.router, prefix=settings.API_V1_PREFIX)
    app.include_router(stocks.router, prefix=settings.API_V1_PREFIX)
    app.include_router(risk.router, prefix=settings.API_V1_PREFIX)
    app.include_router(business.router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
