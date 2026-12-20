from pathlib import Path

from scripts.validate_compose import _validate_data, validate

REQUIRED_SERVICES_STUB = {
    "legal-api": {},
    "legal-worker": {},
    "postgres": {},
    "redis": {},
    "openclaw-gateway": {},
    "qdrant": {},
    "minio": {},
}


def test_compose_defines_all_phase1_services():
    compose_path = Path(__file__).resolve().parents[2] / "deploy" / "docker-compose.yml"
    errors = validate(compose_path)
    assert errors == []


def test_forbidden_port_in_short_syntax_is_flagged():
    data = {
        "services": {
            **REQUIRED_SERVICES_STUB,
            "postgres": {"ports": ["5432:5432"]},
        }
    }
    errors = _validate_data(data)
    assert any("postgres" in e and "5432" in e for e in errors)


def test_non_forbidden_port_in_short_syntax_is_not_flagged():
    data = {
        "services": {
            **REQUIRED_SERVICES_STUB,
            "legal-api": {"ports": ["9999:9999"]},
        }
    }
    errors = _validate_data(data)
    assert errors == []
