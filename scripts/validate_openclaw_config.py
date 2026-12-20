import json
from pathlib import Path

# These checks encode the real OpenClaw config schema (confirmed against
# OpenClaw's own docs -- docs/gateway/configuration-reference.md,
# docs/channels/telegram/access-control.md -- not an assumed one): the
# config lives in ~/.openclaw/openclaw.json (JSON5; we author our template
# as plain JSON, which is also valid JSON5), with gateway.auth.{mode,token}
# for gateway auth (not a bare gateway.token), a "messaging" tools profile
# plus an explicit tools.deny list (there is no tools.exec.security key --
# that was never a real OpenClaw setting), and channels.telegram.allowFrom
# as a JSON array. dmPolicy has four modes (pairing/allowlist/open/disabled);
# only "allowlist" makes allowFrom itself gate DM access -- "pairing" ignores
# allowFrom and requires a separate pairing-code handshake instead, confirmed
# empirically against a live deployment on 2026-12-20 (a user listed in
# allowFrom under dmPolicy "pairing" was rejected as unauthorized).
REQUIRED_HARDENED_SETTINGS = {
    ("gateway", "mode"): "local",
    ("gateway", "bind"): "loopback",
    ("gateway", "auth", "mode"): "token",
    ("session", "dmScope"): "per-channel-peer",
    ("channels", "telegram", "enabled"): True,
    ("channels", "telegram", "dmPolicy"): "allowlist",
    ("channels", "telegram", "groupPolicy"): "disabled",
    ("tools", "profile"): "messaging",
    ("tools", "elevated", "enabled"): False,
    ("tools", "agentToAgent", "enabled"): False,
    ("mcp", "servers", "legal_api", "transport"): "streamable-http",
}

# tools.deny is defense in depth on top of the "messaging" profile (which
# already excludes these groups): confirm they're still explicitly denied
# in case the profile's defaults ever change upstream.
REQUIRED_DENIED_TOOL_GROUPS = {"group:runtime", "group:fs"}


def _get_nested(data: dict, path: tuple[str, ...]):
    current = data
    for key in path:
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]
    return current


def validate(config_path: Path) -> list[str]:
    data = json.loads(config_path.read_text())
    errors = []

    for path, expected in REQUIRED_HARDENED_SETTINGS.items():
        actual = _get_nested(data, path)
        if actual != expected:
            errors.append(f"{'.'.join(path)} expected {expected!r}, got {actual!r}")

    allow_from = _get_nested(data, ("channels", "telegram", "allowFrom"))
    if not (isinstance(allow_from, list) and len(allow_from) > 0 and all(allow_from)):
        errors.append("channels.telegram.allowFrom must be a non-empty JSON array of (placeholder) numeric IDs")

    # agents.defaults.model must be pinned, not left to "openrouter/auto":
    # confirmed empirically on 2026-12-20 that auto-routing produced a weak
    # model that answered /start with a generic greeting instead of reading
    # the legal-intelligence skill.
    primary_model = _get_nested(data, ("agents", "defaults", "model", "primary"))
    if not isinstance(primary_model, str) or primary_model == "" or "auto" in primary_model:
        errors.append("agents.defaults.model.primary must be an explicit non-auto model (not 'openrouter/auto')")

    # A pinned model alone does not make the agent call verify_user: confirmed
    # empirically on 2026-12-20 that even with a real model pinned and the MCP
    # tools available in its tool list, the model answered a bare /start with
    # a generic greeting and no tool calls at all (verified via `openclaw
    # sessions tail`, which showed zero tool.call entries for that turn).
    # OpenClaw's skill mechanism only puts a skill's name+description in the
    # system prompt by default; the model must itself decide to call
    # skills_search/skills_read to see the full SKILL.md body, and per
    # OpenClaw's own docs "simple conversation needs no search" -- so a
    # one-line skill description cannot reliably force tool use. The fix that
    # actually works is channels.telegram.direct["*"].systemPrompt, a
    # per-DM system-prompt override applied unconditionally for every
    # session, independent of any skill-search judgment call.
    direct_wildcard_prompt = _get_nested(data, ("channels", "telegram", "direct", "*", "systemPrompt"))
    if not isinstance(direct_wildcard_prompt, str) or "verify_user" not in direct_wildcard_prompt:
        errors.append(
            'channels.telegram.direct["*"].systemPrompt must be set and must mention verify_user '
            "(forces the agent to check authorization on every DM turn, since skill-search is not reliable for this)"
        )

    denied = set(_get_nested(data, ("tools", "deny")) or [])
    missing_denied = REQUIRED_DENIED_TOOL_GROUPS - denied
    if missing_denied:
        errors.append(f"tools.deny is missing required entries: {sorted(missing_denied)}")

    return errors


if __name__ == "__main__":
    import sys

    config = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("deploy/openclaw/openclaw.json")
    found_errors = validate(config)
    if found_errors:
        for e in found_errors:
            print(f"FAIL: {e}")
        sys.exit(1)
    print("OpenClaw config passes real-schema hardened-baseline checks")
