from pathlib import Path

from scripts.validate_compose import validate


def test_compose_defines_all_phase1_services():
    compose_path = Path(__file__).resolve().parents[2] / "deploy" / "docker-compose.yml"
    errors = validate(compose_path)
    assert errors == []
