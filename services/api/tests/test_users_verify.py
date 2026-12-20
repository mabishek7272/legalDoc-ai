from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.main import app
from app.models import Base, User


def make_client(monkeypatch, seed_users=()):
    monkeypatch.setenv("SERVICE_TOKEN", "secret-token")
    # StaticPool + check_same_thread=False: FastAPI dispatches sync endpoint
    # functions to a worker thread, and a plain sqlite:///:memory: engine
    # defaults to SingletonThreadPool, which hands each thread an
    # independent (empty) in-memory database. StaticPool keeps everyone on
    # the single real connection created here, so seeded rows are visible
    # from the request thread too.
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


AUTH_HEADERS = {"Authorization": "Bearer secret-token"}


def test_verify_allowed_user(monkeypatch):
    client = make_client(
        monkeypatch,
        seed_users=[User(telegram_user_id=111, display_name="Allowed", role="owner", is_allowed=True)],
    )

    response = client.post("/v1/users/verify", json={"telegram_user_id": 111}, headers=AUTH_HEADERS)

    assert response.status_code == 200
    body = response.json()
    assert body["allowed"] is True
    assert body["role"] == "owner"


def test_verify_denied_user(monkeypatch):
    client = make_client(
        monkeypatch,
        seed_users=[User(telegram_user_id=222, display_name="Denied", role="readonly", is_allowed=False)],
    )

    response = client.post("/v1/users/verify", json={"telegram_user_id": 222}, headers=AUTH_HEADERS)

    assert response.status_code == 200
    body = response.json()
    assert body["allowed"] is False
    assert body.get("role") is None
    assert body.get("display_name") is None


def test_verify_unknown_user(monkeypatch):
    client = make_client(monkeypatch, seed_users=[])

    response = client.post("/v1/users/verify", json={"telegram_user_id": 999}, headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert response.json()["allowed"] is False


def test_verify_requires_service_token(monkeypatch):
    client = make_client(monkeypatch, seed_users=[])

    response = client.post("/v1/users/verify", json={"telegram_user_id": 999})

    assert response.status_code == 401
