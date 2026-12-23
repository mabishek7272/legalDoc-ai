# Legal Intelligence Platform — Product Guide

## What this is

An AI-assisted legal document platform for the Malaysia jurisdiction,
under active development. The long-term goal (see `ARCHITECTURE.md` and
`IMPLEMENTATION_PLAN.md` for the full plan) is a system that can draft,
analyse, compare, and research legal documents with human oversight,
built on:

- **FastAPI backend** (`services/api/`) — auth, user/matter data,
  audit logging, and a central AI router over OpenRouter.
- **PostgreSQL** — persistent data (users, matters, audit events, LLM usage).
- **Redis** — background job queue (worker side).
- **A background worker** (`services/worker/`) — currently a skeleton,
  not yet doing document processing.
- **12 reference legal document templates** (`templates/`, `docx-originals/`)
  — currently all US/EU-drafted; adapting them for Malaysian law is a
  planned, not-yet-done, step (`TEMPLATE_INVENTORY.md`).

**Current status: Phase 1 only.** What exists today is the backend
plumbing — authentication, a user allowlist, an audit trail, and the
AI-provider router — not yet document ingestion, drafting, or comparison
features. Those are Phase 2+ and haven't been built.

**The Telegram bot is on hold.** This project originally wired the
backend to a Telegram bot via OpenClaw. That integration still exists in
the repo (`deploy/openclaw/`, `skills/`) but is not currently used — the
project runs backend-only, locally, for now. See `AGENTS.md` for the
details of that OpenClaw work if it's revisited later.

## Prerequisites

- Docker Desktop (or another Docker Engine + Compose v2) running locally.
- A free host port: the stack uses `8001` on `localhost` by default
  (see "Known gaps" if that's taken too).
- An OpenRouter API key (https://openrouter.ai) if you want the AI router
  to actually make model calls — https://openrouter.ai for a key.

## Setup

```bash
git clone https://github.com/mabishek7272/legalDoc-ai.git
cd legalDoc-ai/deploy
cp .env.example .env
```

Edit `deploy/.env`:
- Replace `OPENROUTER_API_KEY` with your real key.
- Generate real values for `SERVICE_TOKEN`, `POSTGRES_PASSWORD`, and
  `MINIO_ROOT_PASSWORD` (`openssl rand -hex 32` for the first, `-hex 16`
  is plenty for the latter two).
- Leave `TELEGRAM_*` and `OPENCLAW_GATEWAY_TOKEN` as any placeholder value
  — they're unused while the bot is on hold, but `docker-compose.yml`
  still references them so they must exist.

`deploy/.env` is gitignored. **Never commit it** — it holds real secrets.

Bring up the backend services (skip the OpenClaw ones):

```bash
docker compose up -d postgres redis legal-api legal-worker
```

This builds the `legal-api` and `legal-worker` images, runs Alembic
migrations automatically on `legal-api` startup, and starts everything.
First run takes a minute or two to build; after that it's seconds.

## Verifying it's running

```bash
curl http://localhost:8001/health       # {"status":"ok"}
curl http://localhost:8001/health/db    # {"status":"ok","database":"reachable"}
```

If `8001` is already taken on your machine, change the host-side port in
`deploy/docker-compose.yml` under the `legal-api` service's `ports:` entry
(`"127.0.0.1:8001:8000"` → pick a different first number) and re-run
`docker compose up -d legal-api`.

## Using the API

All `/v1/*` endpoints require a `Authorization: Bearer <SERVICE_TOKEN>`
header, using the value you put in `deploy/.env`.

**Verify (and look up) a user** — the allowlist check:
```bash
curl -X POST http://localhost:8001/v1/users/verify \
  -H "Authorization: Bearer $SERVICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"telegram_user_id": 123456789}'
# {"allowed": false}  -- no users exist yet; see "Known gaps" below
```

**Status / cancel** (also require an `X-Telegram-User-Id` header
identifying an *already-allowed* user — see "Known gaps"):
```bash
curl http://localhost:8001/v1/status \
  -H "Authorization: Bearer $SERVICE_TOKEN" \
  -H "X-Telegram-User-Id: 123456789"
```

**MCP server** — the same three operations (`verify_user`, `get_status`,
`cancel_job`) are also exposed as MCP tools at `/mcp/mcp`, for use by any
MCP-speaking agent (this is how the OpenClaw bot used to call them).

There is currently **no endpoint that calls the AI router directly** —
`services/api/app/ai_router/` is a library module used internally and
covered by unit tests, but nothing in `routers/` wires it to an HTTP
route yet. That's part of the not-yet-built Phase 2 feature work.

## Known gaps (accurate as of this writing — not a roadmap promise)

- **No way to create a user yet.** The `users` table has no seed data and
  there's no admin endpoint or CLI to add one. Until that's built, insert
  one directly for local testing:
  ```bash
  docker compose exec postgres psql -U legal -d legal -c \
    "INSERT INTO users (id, telegram_user_id, display_name, role, is_allowed) \
     VALUES (gen_random_uuid(), 123456789, 'Test User', 'admin', true);"
  ```
- `qdrant` and `minio` are defined in `deploy/docker-compose.yml` but not
  started by the command above — nothing uses them yet (no document
  ingestion/storage feature exists). Add them to the `docker compose up -d`
  command once that work starts.
- The Telegram/OpenClaw integration is unused but still present; it's not
  being actively maintained while the project runs backend-only.

## Running tests

```bash
services/api/.venv/bin/python -m pytest services/api/tests/ -v
services/worker/.venv/bin/python -m pytest services/worker/tests/ -v
services/api/.venv/bin/python -m pytest scripts/tests/ -v
```

## Stopping / restarting

```bash
cd deploy
docker compose stop     # stop containers, keep data
docker compose up -d postgres redis legal-api legal-worker   # resume
docker compose down     # stop AND remove containers (data volumes persist)
```

## For AI coding agents

See `AGENTS.md` — it covers the project's internal structure and several
non-obvious pitfalls already discovered once (particularly around the
OpenClaw config, if that work resumes). Read it before making changes.
