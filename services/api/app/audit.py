import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import AuditEvent


def record_audit_event(
    db: Session,
    *,
    actor_user_id: uuid.UUID | None,
    matter_id: uuid.UUID | None,
    action: str,
    resource_id: str | None,
    provider_model: str | None,
    policy_decision: str | None,
    outcome: str,
) -> AuditEvent:
    event = AuditEvent(
        timestamp=datetime.now(timezone.utc),
        actor_user_id=actor_user_id,
        matter_id=matter_id,
        action=action,
        resource_id=resource_id,
        provider_model=provider_model,
        policy_decision=policy_decision,
        outcome=outcome,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event
