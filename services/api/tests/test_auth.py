import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient

from app.auth import verify_service_token, get_telegram_user_id


def build_test_app():
    app = FastAPI()

    @app.get("/protected")
    def protected(
        _: None = Depends(verify_service_token),
        telegram_user_id: int = Depends(get_telegram_user_id),
    ):
        return {"telegram_user_id": telegram_user_id}

    return app


def test_missing_bearer_token_rejected(monkeypatch):
    monkeypatch.setenv("SERVICE_TOKEN", "secret-token")
    client = TestClient(build_test_app())

    response = client.get("/protected", headers={"X-Telegram-User-Id": "123"})

    assert response.status_code == 401


def test_wrong_bearer_token_rejected(monkeypatch):
    monkeypatch.setenv("SERVICE_TOKEN", "secret-token")
    client = TestClient(build_test_app())

    response = client.get(
        "/protected",
        headers={"Authorization": "Bearer wrong", "X-Telegram-User-Id": "123"},
    )

    assert response.status_code == 403


def test_missing_telegram_user_id_header_rejected(monkeypatch):
    monkeypatch.setenv("SERVICE_TOKEN", "secret-token")
    client = TestClient(build_test_app())

    response = client.get("/protected", headers={"Authorization": "Bearer secret-token"})

    assert response.status_code == 400


def test_valid_request_passes(monkeypatch):
    monkeypatch.setenv("SERVICE_TOKEN", "secret-token")
    client = TestClient(build_test_app())

    response = client.get(
        "/protected",
        headers={"Authorization": "Bearer secret-token", "X-Telegram-User-Id": "123456789"},
    )

    assert response.status_code == 200
    assert response.json() == {"telegram_user_id": 123456789}
