"""Shared pytest fixtures for isolated FastAPI router testing."""

from typing import Dict, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core.database import Base, get_db
from backend.app.core.security import create_access_token, hash_password
from backend.app.main import app
from backend.app.models.user import User, UserRole


@pytest.fixture(scope="module")
def test_db_session_factory():
    """Create an in-memory SQLite engine shared across the test module."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    yield TestingSessionLocal
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def client(test_db_session_factory) -> Generator[TestClient, None, None]:
    """Yield a FastAPI TestClient wired to the isolated in-memory database."""

    def _override_get_db() -> Generator[Session, None, None]:
        db = test_db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db

    # Seed one Analyst and one Admin user for RBAC tests
    db = test_db_session_factory()
    try:
        if not db.query(User).filter(User.email == "analyst@finsight.ai").first():
            db.add(
                User(
                    email="analyst@finsight.ai",
                    full_name="Test Analyst",
                    hashed_password=hash_password("AnalystPass123!"),
                    role=UserRole.ANALYST,
                )
            )
        if not db.query(User).filter(User.email == "admin@finsight.ai").first():
            db.add(
                User(
                    email="admin@finsight.ai",
                    full_name="Test Admin",
                    hashed_password=hash_password("AdminPass123!"),
                    role=UserRole.ADMIN,
                )
            )
        db.commit()
    finally:
        db.close()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def analyst_headers() -> Dict[str, str]:
    """Authorization header carrying a valid Analyst JWT."""
    token = create_access_token(subject="analyst@finsight.ai", role=UserRole.ANALYST)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def admin_headers() -> Dict[str, str]:
    """Authorization header carrying a valid Admin JWT."""
    token = create_access_token(subject="admin@finsight.ai", role=UserRole.ADMIN)
    return {"Authorization": f"Bearer {token}"}
