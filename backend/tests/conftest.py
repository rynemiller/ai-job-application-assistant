import os

os.environ.setdefault("GEMINI_API_KEY", "test-key")
os.environ.setdefault("APP_API_KEY", "test-api-key")

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app import models  # noqa: F401
from app.database import get_session
from app.limiter import limiter
from app.main import app
from app.schemas import FitAnalysis

FAKE_ANALYSIS = FitAnalysis(
    fit_score=82,
    summary="Strong backend fit.",
    matched_skills=["Python", "FastAPI"],
    missing_skills=["Kubernetes"],
    strengths=["Built production APIs"],
    suggestions=["Mention Docker experience"],
    evidence=["Built REST APIs with FastAPI"],
)


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture
def client(engine, monkeypatch):
    limiter.enabled = False

    def get_test_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session
    monkeypatch.setattr("app.services.jobs.engine", engine)
    monkeypatch.setattr("app.services.jobs.analyze_fit", lambda *args: FAKE_ANALYSIS)
    monkeypatch.setattr("app.services.jobs.find_relevant_chunks", lambda *args, **kwargs: [])
    monkeypatch.setattr("app.routes.resumes.index_resume", lambda *args: 0)

    yield TestClient(app, headers={"X-API-Key": "test-api-key"})
    app.dependency_overrides.clear()