import uuid
from datetime import datetime, timezone

from app.models import User, Matter, MatterMember, AuditEvent, LLMUsageLog


def test_create_user_and_matter(db_session):
    user = User(telegram_user_id=123456789, display_name="Jane Counsel", role="owner", is_allowed=True)
    db_session.add(user)
    db_session.commit()

    matter = Matter(name="Acme NDA Review", classification="confidential", status="open", created_by=user.id)
    db_session.add(matter)
    db_session.commit()

    member = MatterMember(matter_id=matter.id, user_id=user.id, role="owner")
    db_session.add(member)
    db_session.commit()

    assert isinstance(user.id, uuid.UUID)
    assert isinstance(matter.id, uuid.UUID)
    assert member.matter_id == matter.id
    assert member.user_id == user.id


def test_matter_member_unique_constraint(db_session):
    user = User(telegram_user_id=1, display_name="A", role="owner", is_allowed=True)
    db_session.add(user)
    db_session.commit()

    matter = Matter(name="M", classification="internal", status="open", created_by=user.id)
    db_session.add(matter)
    db_session.commit()

    db_session.add(MatterMember(matter_id=matter.id, user_id=user.id, role="owner"))
    db_session.commit()

    db_session.add(MatterMember(matter_id=matter.id, user_id=user.id, role="reviewer"))
    import pytest
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_audit_event_and_llm_usage_log(db_session):
    user = User(telegram_user_id=42, display_name="B", role="readonly", is_allowed=True)
    db_session.add(user)
    db_session.commit()

    event = AuditEvent(
        timestamp=datetime.now(timezone.utc),
        actor_user_id=user.id,
        matter_id=None,
        action="users.verify.denied",
        resource_id=None,
        provider_model=None,
        policy_decision="deny",
        outcome="rejected",
    )
    db_session.add(event)

    usage = LLMUsageLog(
        timestamp=datetime.now(timezone.utc),
        user_id=user.id,
        matter_id=None,
        task_type="classify",
        model="anthropic/claude-sonnet-5",
        provider="openrouter",
        prompt_tokens=10,
        completion_tokens=5,
        total_tokens=15,
        latency_ms=120,
        status="success",
    )
    db_session.add(usage)
    db_session.commit()

    assert event.id is not None
    assert usage.id is not None
