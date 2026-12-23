# AGENTS.md — OpenClaw Legal Intelligence Platform

Read this before making changes. It orients an AI coding agent (Antigravity,
Claude Code, or any AGENTS.md-aware tool) to this repo's structure, state,
and the non-obvious pitfalls already hit once during development — don't
rediscover them.

## What this project is

An AI legal document platform for the Malaysia jurisdiction, built around
OpenClaw (the Telegram-bot/agent gateway), a FastAPI backend, Postgres,
Redis, Qdrant, and an OpenRouter-based multi-model AI router. Full scope,
architecture, and phased plan: see `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`,
`SECURITY_PLAN.md`, `REPOSITORY_AUDIT.md`, `TEMPLATE_INVENTORY.md`.

Execution follows 7 phases (`IMPLEMENTATION_PLAN.md`) with approval gates.
Phase 0 (audit/architecture) and Phase 1 (FastAPI backend, OpenClaw config,
docker-compose) are complete. Phase 2a (live VPS deployment + working
Telegram bot) is in progress — see "Current deployment state" below.

## Repo layout

- `services/api/` — FastAPI backend (Python). `app/mcp_server.py` exposes
  `verify_user`, `get_status`, `cancel_job` as MCP tools for OpenClaw to call.
  Tests: `services/api/tests/` (run with `services/api/.venv/bin/python -m
  pytest services/api/tests/ -v`).
- `services/worker/` — background worker skeleton. Tests similarly under
  `services/worker/tests/`, run with `services/worker/.venv/bin/python -m
  pytest services/worker/tests/ -v`.
- `scripts/` — config validators (`validate_openclaw_config.py`,
  `validate_compose.py`) with their own tests in `scripts/tests/`, run via
  `services/api/.venv/bin/python -m pytest scripts/tests/ -v` (reuses the
  api venv; these scripts have no heavy deps of their own).
- `deploy/` — `docker-compose.yml`, `deploy/openclaw/openclaw.json` (the
  git-tracked OpenClaw config **template**, `${VAR}`-substituted at
  container start), `deploy/.env.example`. The real `deploy/.env` with
  actual secrets lives only on the VPS, is gitignored, and is never
  committed.
- `skills/legal-intelligence/SKILL.md` — the OpenClaw skill wiring Telegram
  commands to the `legal_api` MCP server.
- `templates/`, `docx-originals/` — the 12 reference legal document
  templates (currently all US/EU-drafted; see `TEMPLATE_INVENTORY.md` for
  the Malaysia-jurisdiction gap, not yet closed).
- `docs/superpowers/` — brainstorming/spec/plan artifacts from the
  `superpowers` skill workflow used to build this project.

## Before you touch OpenClaw config: read this

Three real bugs were found and fixed empirically against a live deployment
(all dated 2026-12-20 in commit messages/comments — search `git log` for
details). Don't repeat them:

1. **Never blindly copy `deploy/openclaw/openclaw.json` over the live
   `deploy/openclaw-data/config/openclaw.json` on a running deployment.**
   OpenClaw's onboarding process writes structure directly into that live
   file (`gateway.mode`, `gateway.port`, a SecretRef-wrapped
   `gateway.auth.token`, etc.) that a raw `cp` silently wipes out, causing a
   crash-loop. **Use `openclaw config set <path> <value>` on the running
   gateway instead** — it writes to the same file but preserves that
   structure, and most keys apply live without a restart.
2. **`dmPolicy` must be `"allowlist"`, not `"pairing"`,** for
   `channels.telegram.allowFrom` to actually gate DM access. `"pairing"`
   ignores `allowFrom` entirely and expects a separate pairing-code
   handshake instead.
3. **A pinned model and an available MCP tool are not enough to make the
   agent actually call it.** OpenClaw only puts a skill's one-line
   `description` in the system prompt by default; the model must itself
   decide to call `skills_search`/`skills_read` to see the full `SKILL.md`
   body, and OpenClaw's own docs say "simple conversation needs no search" —
   not reliable for an authorization-critical check. Confirmed via
   `openclaw sessions tail` that the agent answered `/start` with a generic
   greeting and **zero tool calls**. Fix: set
   `channels.telegram.direct["*"].systemPrompt` (a per-DM system-prompt
   override applied unconditionally every turn, independent of any
   skill-search judgment call) to force a `verify_user` call before every
   reply. This is already in `deploy/openclaw/openclaw.json`; keep it there,
   and keep `scripts/validate_openclaw_config.py`'s check for it passing.
4. The MCP server previously had a shared-task-group bug where **any**
   client's normal session teardown could crash the shared tool-calling
   backend for every other session. Fixed via `FastMCP(..., stateless_http=
   True)` in `services/api/app/mcp_server.py` — don't remove that flag.

Run both validators after any config change (use the api venv — it has
PyYAML; plain `python3` does not):
```bash
services/api/.venv/bin/python scripts/validate_openclaw_config.py deploy/openclaw/openclaw.json
services/api/.venv/bin/python scripts/validate_compose.py deploy/docker-compose.yml
```

## Current deployment state

Live on a VPS (103.118.158.161), Docker Compose stack: `postgres`, `redis`,
`legal-api`, `legal-worker`, `openclaw-gateway`, `openclaw-cli` (profile-
gated, for one-off onboarding/pairing commands). `qdrant` and `minio` are
planned but not yet added to `deploy/docker-compose.yml` (minio image pull
was blocked during Phase 2a setup — unresolved, revisit before Phase 2b
needs real document storage). Telegram bot: `@AfzanaAI_Bot`. Model pinned
to `openrouter/~deepseek/deepseek-flash-latest` (user preference: cheap
non-Claude model), fallback `openrouter/z-ai/glm-4.6`.

Secrets (`SERVICE_TOKEN`, `OPENCLAW_GATEWAY_TOKEN`, `TELEGRAM_BOT_TOKEN`,
`OPENROUTER_API_KEY`, DB/MinIO creds) live only in the VPS's untracked
`deploy/.env`. Never write them to any tracked file, this file included.

## Testing conventions

Each Python service has its own `.venv`; don't assume a shared one. TDD is
the house style here (see `superpowers:test-driven-development` if using
Claude Code's superpowers plugin) — write the failing test first for any
behavior change, not just for new features.
