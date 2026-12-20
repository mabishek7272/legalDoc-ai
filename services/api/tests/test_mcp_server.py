import asyncio

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.mcp_server import _cancel, _get_status, _verify_user, build_mcp_app, mcp
from app.models import Base, User


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)
    session = TestSession()
    yield session
    session.close()


def test_verify_user_allowed(db_session):
    db_session.add(User(telegram_user_id=111, display_name="Allowed", role="owner", is_allowed=True))
    db_session.commit()

    result = _verify_user(db_session, 111)

    assert result == {"allowed": True, "role": "owner", "display_name": "Allowed"}


def test_verify_user_unknown(db_session):
    result = _verify_user(db_session, 999)

    assert result == {"allowed": False}


def test_get_status_allowed_user(db_session):
    db_session.add(User(telegram_user_id=111, display_name="Allowed", role="owner", is_allowed=True))
    db_session.commit()

    result = _get_status(db_session, 111)

    assert result == {"active_jobs": [], "pending_approvals": []}


def test_get_status_disallowed_user(db_session):
    db_session.add(User(telegram_user_id=222, display_name="Denied", role="readonly", is_allowed=False))
    db_session.commit()

    result = _get_status(db_session, 222)

    assert result == {"error": "not_allowed"}


def test_cancel_allowed_user(db_session):
    db_session.add(User(telegram_user_id=111, display_name="Allowed", role="owner", is_allowed=True))
    db_session.commit()

    result = _cancel(db_session, 111)

    assert result == {"cancelled": False, "reason": "no_active_job"}


def test_cancel_unknown_user(db_session):
    result = _cancel(db_session, 999)

    assert result == {"error": "not_allowed"}


def test_mcp_registers_all_three_tools():
    tools = asyncio.run(mcp.list_tools())
    names = {tool.name for tool in tools}

    assert names == {"verify_user", "get_status", "cancel_job"}


def test_build_mcp_app_rejects_missing_auth(monkeypatch):
    from starlette.testclient import TestClient

    monkeypatch.setenv("SERVICE_TOKEN", "secret-token")
    app = build_mcp_app()
    client = TestClient(app)

    response = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})

    assert response.status_code == 401


def test_build_mcp_app_rejects_wrong_token(monkeypatch):
    from starlette.testclient import TestClient

    monkeypatch.setenv("SERVICE_TOKEN", "secret-token")
    app = build_mcp_app()
    client = TestClient(app)

    response = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        headers={"Authorization": "Bearer wrong-token"},
    )

    assert response.status_code == 401
