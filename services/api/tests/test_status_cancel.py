from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import get_db
from app.main import app
from app.models import Base

AUTH_HEADERS = {"Authorization": "Bearer secret-token", "X-Telegram-User-Id": "111"}


def make_client(monkeypatch):
    monkeypatch.setenv("SERVICE_TOKEN", "secret-token")
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)

    def override_get_db():
        session = TestSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_status_returns_no_active_jobs(monkeypatch):
    client = make_client(monkeypatch)

    response = client.get("/v1/status", headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert response.json() == {"active_jobs": [], "pending_approvals": []}


def test_cancel_with_no_active_job(monkeypatch):
    client = make_client(monkeypatch)

    response = client.post("/v1/cancel", headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert response.json() == {"cancelled": False, "reason": "no_active_job"}


def test_status_requires_auth(monkeypatch):
    client = make_client(monkeypatch)

    response = client.get("/v1/status")

    assert response.status_code == 401
