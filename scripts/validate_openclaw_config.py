from pathlib import Path

import yaml

# These checks encode the OpenClaw hardened-baseline settings required by
# this project's deployment plan (Task 11 / deploy/openclaw/config.yaml):
# loopback-only gateway bind, per-channel-peer session isolation, paired
# allowlisted Telegram DMs with groups disabled, and a messaging-only tool
# profile with exec/elevated/agent-to-agent access denied. Update this list
# if the upstream OpenClaw hardened-baseline recommendation changes.
REQUIRED_HARDENED_SETTINGS = {
    ("gateway", "bind"): "loopback",
    ("session", "dmScope"): "per-channel-peer",
    ("channels", "telegram", "dmPolicy"): "pairing",
    ("channels", "telegram", "groupPolicy"): "disabled",
    ("tools", "profile"): "messaging",
    ("tools", "exec", "security"): "deny",
    ("tools", "elevated", "enabled"): False,
    ("tools", "agentToAgent", "enabled"): False,
}


def _get_nested(data: dict, path: tuple[str, ...]):
    current = data
    for key in path:
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]
    return current


def validate(config_path: Path) -> list[str]:
    data = yaml.safe_load(config_path.read_text())
    errors = []

    for path, expected in REQUIRED_HARDENED_SETTINGS.items():
        actual = _get_nested(data, path)
        if actual != expected:
            errors.append(f"{'.'.join(path)} expected {expected!r}, got {actual!r}")

    allow_from = _get_nested(data, ("channels", "telegram", "allowFrom"))
    allow_from_is_valid = (isinstance(allow_from, list) and len(allow_from) > 0) or (
        isinstance(allow_from, str) and allow_from.strip() != ""
    )
    if not allow_from_is_valid:
        errors.append("channels.telegram.allowFrom must be a non-empty list or non-empty env placeholder string")

    return errors


if __name__ == "__main__":
    import sys

    config = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("deploy/openclaw/config.yaml")
    found_errors = validate(config)
    if found_errors:
        for e in found_errors:
            print(f"FAIL: {e}")
        sys.exit(1)
    print("OpenClaw config passes hardened-baseline checks")
