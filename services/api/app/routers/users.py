from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.audit import record_audit_event
from app.auth import verify_service_token
from app.db import get_db
from app.models import User

router = APIRouter(prefix="/v1/users", tags=["users"], dependencies=[Depends(verify_service_token)])


class VerifyRequest(BaseModel):
    telegram_user_id: int


class VerifyResponse(BaseModel):
    allowed: bool
    role: str | None = None
    display_name: str | None = None


@router.post("/verify", response_model=VerifyResponse)
def verify_user(payload: VerifyRequest, db: Session = Depends(get_db)) -> VerifyResponse:
    user = db.query(User).filter(User.telegram_user_id == payload.telegram_user_id).one_or_none()

    if user is None or not user.is_allowed:
        record_audit_event(
            db,
            actor_user_id=user.id if user else None,
            matter_id=None,
            action="users.verify",
            resource_id=str(payload.telegram_user_id),
            provider_model=None,
            policy_decision="deny",
            outcome="rejected",
        )
        return VerifyResponse(allowed=False)

    record_audit_event(
        db,
        actor_user_id=user.id,
        matter_id=None,
        action="users.verify",
        resource_id=str(payload.telegram_user_id),
        provider_model=None,
        policy_decision="allow",
        outcome="accepted",
    )
    return VerifyResponse(allowed=True, role=user.role, display_name=user.display_name)
