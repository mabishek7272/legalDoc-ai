from pathlib import Path

from scripts.validate_openclaw_config import validate


def test_openclaw_config_passes_hardened_baseline_checks():
    config_path = Path(__file__).resolve().parents[2] / "deploy" / "openclaw" / "config.yaml"
    errors = validate(config_path)
    assert errors == []


def test_skill_file_documents_all_phase1_commands():
    skill_path = Path(__file__).resolve().parents[2] / "skills" / "legal-intelligence" / "SKILL.md"
    content = skill_path.read_text()

    for command in ("/start", "/help", "/status", "/cancel"):
        assert command in content

    assert "X-Telegram-User-Id" in content
    assert "Authorization" in content
