from datetime import datetime

from app.audit import record_audit_event


def test_record_audit_event_persists_and_returns_populated_event(db_session):
    event = record_audit_event(
        db_session,
        actor_user_id=None,
        matter_id=None,
        action="users.verify",
        resource_id="telegram:123456789",
        provider_model=None,
        policy_decision="allow",
        outcome="success",
    )

    assert event.id is not None
    assert isinstance(event.timestamp, datetime)
    assert event.timestamp is not None
    assert event.action == "users.verify"
    assert event.resource_id == "telegram:123456789"
    assert event.policy_decision == "allow"
    assert event.outcome == "success"
    assert event.actor_user_id is None
    assert event.matter_id is None
