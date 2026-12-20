import hmac
import os

from fastapi import Header, HTTPException


def verify_service_token(authorization: str | None = Header(default=None)) -> None:
    if authorization is None:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Malformed Authorization header")

    # Read the env var directly rather than via app.config.Settings so this
    # dependency can be unit-tested in isolation without requiring the full
    # settings set (DATABASE_URL, OPENROUTER_API_KEY, REDIS_URL, etc.).
    expected = os.environ.get("SERVICE_TOKEN")
    if not expected or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=403, detail="Invalid service token")


def get_telegram_user_id(x_telegram_user_id: str | None = Header(default=None)) -> int:
    if x_telegram_user_id is None:
        raise HTTPException(status_code=400, detail="Missing X-Telegram-User-Id header")

    try:
        return int(x_telegram_user_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="X-Telegram-User-Id must be numeric") from exc
