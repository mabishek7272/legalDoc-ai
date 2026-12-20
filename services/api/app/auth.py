import os

from fastapi import Header, HTTPException


def verify_service_token(authorization: str | None = Header(default=None)) -> None:
    if authorization is None:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Malformed Authorization header")

    expected = os.environ.get("SERVICE_TOKEN")
    if not expected or token != expected:
        raise HTTPException(status_code=403, detail="Invalid service token")


def get_telegram_user_id(x_telegram_user_id: str | None = Header(default=None)) -> int:
    if x_telegram_user_id is None:
        raise HTTPException(status_code=400, detail="Missing X-Telegram-User-Id header")

    try:
        return int(x_telegram_user_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="X-Telegram-User-Id must be numeric") from exc
