from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.main import app
from app.models import Base, User

AUTH_HEADERS = {"Authorization": "Bearer secret-token", "X-Telegram-User-Id": "111"}


def make_client(monkeypatch, seed_users=()):
    monkeypatch.setenv("SERVICE_TOKEN", "secret-token")
    # StaticPool + check_same_thread=False: see test_users_verify.py for why
    # this is required whenever a test seeds rows that a request-thread query
    # must see.
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)

    db = TestSession()
    for user in seed_users:
        db.add(user)
    db.commit()
    db.close()

    def override_get_db():
        session = TestSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def allowed_user() -> User:
    return User(telegram_user_id=111, display_name="Allowed", role="owner", is_allowed=True)


def test_status_returns_no_active_jobs(monkeypatch):
    client = make_client(monkeypatch, seed_users=[allowed_user()])

    response = client.get("/v1/status", headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert response.json() == {"active_jobs": [], "pending_approvals": []}


def test_cancel_with_no_active_job(monkeypatch):
    client = make_client(monkeypatch, seed_users=[allowed_user()])

    response = client.post("/v1/cancel", headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert response.json() == {"cancelled": False, "reason": "no_active_job"}


def test_status_requires_auth(monkeypatch):
    client = make_client(monkeypatch, seed_users=[allowed_user()])

    response = client.get("/v1/status")

    assert response.status_code == 401


def test_status_rejects_unknown_user(monkeypatch):
    client = make_client(monkeypatch, seed_users=[])

    response = client.get("/v1/status", headers=AUTH_HEADERS)

    assert response.status_code == 403


def test_status_rejects_disallowed_user(monkeypatch):
    denied = User(telegram_user_id=111, display_name="Denied", role="readonly", is_allowed=False)
    client = make_client(monkeypatch, seed_users=[denied])

    response = client.get("/v1/status", headers=AUTH_HEADERS)

    assert response.status_code == 403


def test_cancel_rejects_unknown_user(monkeypatch):
    client = make_client(monkeypatch, seed_users=[])

    response = client.post("/v1/cancel", headers=AUTH_HEADERS)

    assert response.status_code == 403
