import json
from pathlib import Path

from scripts.validate_openclaw_config import validate


def test_openclaw_config_passes_real_schema_checks():
    config_path = Path(__file__).resolve().parents[2] / "deploy" / "openclaw" / "openclaw.json"
    errors = validate(config_path)
    assert errors == []


def test_missing_direct_wildcard_system_prompt_is_flagged(tmp_path):
    config_path = Path(__file__).resolve().parents[2] / "deploy" / "openclaw" / "openclaw.json"
    data = json.loads(config_path.read_text())
    del data["channels"]["telegram"]["direct"]["*"]["systemPrompt"]

    broken_path = tmp_path / "openclaw.json"
    broken_path.write_text(json.dumps(data))

    errors = validate(broken_path)
    assert any("direct" in e and "systemPrompt" in e for e in errors)


def test_skill_file_has_valid_frontmatter_and_documents_all_phase1_commands():
    skill_path = Path(__file__).resolve().parents[2] / "skills" / "legal-intelligence" / "SKILL.md"
    content = skill_path.read_text()

    assert content.startswith("---\n")
    frontmatter, _, body = content[4:].partition("\n---\n")
    assert "name: legal-intelligence" in frontmatter
    assert "description:" in frontmatter

    for command in ("/start", "/help", "/status", "/cancel"):
        assert command in body

    assert "verify_user" in body
    assert "get_status" in body
    assert "cancel_job" in body
