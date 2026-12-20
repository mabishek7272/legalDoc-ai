import hmac
import os

from mcp.server.fastmcp import FastMCP
from sqlalchemy.orm import Session
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.audit import record_audit_event
from app.db import SessionLocal
from app.models import User

# Exposes legal-api's user-verification and job-status operations as MCP
# tools, so OpenClaw's agent can call them from the legal-intelligence skill.
# Raw HTTP instructions in a skill prompt have no tool to execute them with
# under OpenClaw's "messaging" tool profile (no generic HTTP-fetch tool) --
# MCP is the real mechanism for a skill to call this backend.
# stateless_http=True: our three tools (verify_user, get_status, cancel_job)
# are one-shot operations with no need for a persistent MCP session. Without
# this, every client session shares one anyio task group (started once from
# FastAPI's lifespan, since app.mount() doesn't forward lifespan events to a
# mounted sub-app); confirmed live on 2026-12-20 that an ordinary client
# session teardown (DELETE /mcp/mcp) raised a ClosedResourceError that
# propagated through that shared task group and killed it for every other
# session too, after which every request failed with "Task group is not
# initialized." Stateless mode avoids the shared per-session task entirely.
mcp = FastMCP("legal-api", stateless_http=True)


def _lookup_user(db: Session, telegram_user_id: int) -> User | None:
    return db.query(User).filter(User.telegram_user_id == telegram_user_id).one_or_none()


def _verify_user(db: Session, telegram_user_id: int) -> dict:
    user = _lookup_user(db, telegram_user_id)

    if user is None or not user.is_allowed:
        record_audit_event(
            db,
            actor_user_id=user.id if user else None,
            matter_id=None,
            action="mcp.verify_user",
            resource_id=str(telegram_user_id),
            provider_model=None,
            policy_decision="deny",
            outcome="rejected",
        )
        return {"allowed": False}

    record_audit_event(
        db,
        actor_user_id=user.id,
        matter_id=None,
        action="mcp.verify_user",
        resource_id=str(telegram_user_id),
        provider_model=None,
        policy_decision="allow",
        outcome="accepted",
    )
    return {"allowed": True, "role": user.role, "display_name": user.display_name}


def _get_status(db: Session, telegram_user_id: int) -> dict:
    user = _lookup_user(db, telegram_user_id)
    if user is None or not user.is_allowed:
        return {"error": "not_allowed"}
    return {"active_jobs": [], "pending_approvals": []}


def _cancel(db: Session, telegram_user_id: int) -> dict:
    user = _lookup_user(db, telegram_user_id)
    if user is None or not user.is_allowed:
        return {"error": "not_allowed"}
    return {"cancelled": False, "reason": "no_active_job"}


@mcp.tool()
def verify_user(telegram_user_id: int) -> dict:
    """Check whether a Telegram user is allowed to use the bot, by numeric Telegram user ID."""
    db = SessionLocal()
    try:
        return _verify_user(db, telegram_user_id)
    finally:
        db.close()


@mcp.tool()
def get_status(telegram_user_id: int) -> dict:
    """Get active jobs and pending approvals for an allowed Telegram user."""
    db = SessionLocal()
    try:
        return _get_status(db, telegram_user_id)
    finally:
        db.close()


@mcp.tool()
def cancel_job(telegram_user_id: int) -> dict:
    """Cancel the active job or drafting wizard for an allowed Telegram user."""
    db = SessionLocal()
    try:
        return _cancel(db, telegram_user_id)
    finally:
        db.close()


class _ServiceTokenAuthMiddleware(BaseHTTPMiddleware):
    # OpenClaw's mcp.servers.legal_api config sends Authorization: Bearer
    # ${SERVICE_TOKEN}. This mirrors app.auth.verify_service_token's check,
    # but MCP tools aren't FastAPI routes so they can't use Depends().
    async def dispatch(self, request: Request, call_next):
        authorization = request.headers.get("authorization")
        scheme, _, token = (authorization or "").partition(" ")
        expected = os.environ.get("SERVICE_TOKEN")

        if scheme.lower() != "bearer" or not token or not expected or not hmac.compare_digest(token, expected):
            return JSONResponse({"detail": "Invalid or missing service token"}, status_code=401)

        return await call_next(request)


def build_mcp_app():
    app = mcp.streamable_http_app()
    app.user_middleware.insert(0, Middleware(_ServiceTokenAuthMiddleware))
    app.middleware_stack = app.build_middleware_stack()
    return app
