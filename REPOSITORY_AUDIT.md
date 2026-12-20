# Repository Audit — OpenClaw Legal Intelligence Platform

**Date:** 2026-12-20
**Workspace:** `/Users/reainmaker/Downloads/legal-templates-main`
**Phase:** Phase 0 — Repository audit and architecture (read-only audit; no destructive changes or deployments made)

---

## 1. Existing Files & Project Structure

```text
legal-templates-main/
├── .gitignore                  (4,675 bytes — standard Python/editor ignores)
├── LICENSE                     (7,048 bytes — CC0 1.0 Universal legal code)
├── README.md                   (4,719 bytes — project overview, template index, attribution)
├── openclaw-main.zip           (232,656,772 bytes / 222 MB — OpenClaw 2026.12.15 source archive; 72,620 entries)
├── docx-originals/             (12 source .docx templates from General Legal)
├── scripts/
│   ├── requirements.txt        (python-docx>=1.0)
│   ├── fetch_templates.py      (stdlib scraper for general.legal/resources/library)
│   ├── convert_docx.py         (.docx -> LLM-optimized Markdown converter; fixed in prior session)
│   └── check_conversion.py     (regression check: verifies all .docx words & external URLs appear in template.md)
└── templates/                  (12 template directories; each contains README.md + template.md)
    ├── advisor-agreement/
    ├── business-associate-agreement/
    ├── cookie-notice/
    ├── dpa-global/
    ├── dpa-us/
    ├── employee-offer-letter/
    ├── master-services-agreement/
    ├── mutual-nda/
    ├── one-way-nda/
    ├── privacy-policy-gdpr/
    ├── privacy-policy-us/
    └── terms-of-use/
```

**Git status:** Not initialized (`fatal: not a git repository`). No commit history or checkpoint branches exist yet.

---

## 2. Existing Legal Templates & DOCX Originals

- **12 paired `.docx` originals and Markdown templates** (`templates/<slug>/template.md` + `README.md`), totaling ~588 KB of `.docx` and ~347 KB of converted Markdown (~52,734 words across templates).
- **Conversion verification:** All 12/12 templates previously passed `scripts/check_conversion.py` (0 dropped words, 0 dropped links) with a temporary scratch venv using `python-docx>=1.0`. No permanent `.venv` exists in the repo.
- **Critical jurisdiction gap:** **0 of 12 templates reference Malaysia, PDPA 2010 (Malaysia), or the Companies Act 2016.** All existing templates are U.S./EU-drafted (`Delaware`, `California`, `New York`, `CCPA/CPRA`, `HIPAA`, `GDPR`, `UK GDPR`, `Switzerland`). See [TEMPLATE_INVENTORY.md](TEMPLATE_INVENTORY.md) for the full breakdown.
- **Track changes notice:** `data-processing-addendum-dpa-u-s-and-european-personal-data.docx` has `trackRevisions=True` in `word/settings.xml` (no `word/comments.xml` detected in any original `.docx`).
- **Prior upstream variance:** `employee-offer-letter/template.md` originally contained a DecisionLayer arbitration `OPTION B` block not present in `docx-originals/employee-offer-letter.docx`; the current `template.md` strictly mirrors the canonical `.docx` (JAMS arbitration clause with restored URL).

---

## 3. Existing OpenClaw Installation & Configuration

- **Installed CLI / Gateway:** None. `openclaw` is not on `PATH` and `~/.openclaw` does not exist.
- **Source archive present:** `openclaw-main.zip` (OpenClaw `v2026.12.15`, MIT license, 222 MB, 72,620 entries) sits directly inside the workspace root.
- **Key OpenClaw capabilities verified inside the archive:**
  - `Dockerfile` (multi-stage build pinning `node:24.24.0-trixie-slim@sha256:...` and `oven/bun:1.4.4@sha256:...`) and `docker-compose.yml` (`openclaw-gateway` on container port `18789`).
  - Telegram channel support (`docs/channels/telegram/setup.md`, `access-control.md`, `messaging.md`, `rich-messages-and-media.md`, `mini-app.md`). Supports BotFather tokens, `dmPolicy: "pairing"`, numeric `allowFrom`, group mention gating, rich media/document attachments, voice transcription, and optional `/controlui` Mini App.
  - Skills system (`docs/tools/skills.md`): workspace-scoped `<workspace>/skills/<name>/SKILL.md` with highest precedence.
  - Hardened security baseline (`docs/gateway/security/hardened-baseline.md`): loopback binding, `dmScope: "per-channel-peer"`, `tools.profile: "messaging"`, `exec.security: "deny"`, explicit deny lists.
  - MCP support (`docs/cli/mcp/`, `docs/nodes/mcp-and-skills.md`, `docs/plugins/mcp-relay.md`) suitable for connecting OpenClaw to a FastAPI-backed MCP tool server.
  - Multi-provider env vars documented in `.env.example`: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `TELEGRAM_BOT_TOKEN`, `OPENCLAW_GATEWAY_TOKEN`.

---

## 4. Installed Development Tools (Local Machine — macOS)

| Tool | Status | Details |
| --- | --- | --- |
| `python3` | Found | `/usr/bin/python3` — **Python 3.9.6** (below recommended 3.11/3.12 for FastAPI/Docling/PaddleOCR) |
| `pip3` | Found | `/usr/bin/pip3` |
| `git` | Found | `/usr/bin/git` |
| `node` / `npm` / `pnpm` | Not on `PATH` | Installed via `~/.nvm`: `v20.20.2` (symlinked at `/usr/local/bin/node`, not in default `PATH`) and **`v24.22.2`** (includes `npm`, `npx`, `pnpm`). OpenClaw recommends **Node `24.24.0+` / `26.15.1+`** for security. |
| `docker` / `docker-compose` | Missing | Required for local container builds and parity with VPS deployment |
| `uv` / `brew` | Missing | Package/tool managers not installed |
| `libreoffice` / `soffice` | Missing | Required for DOCX → PDF rendering (will be containerized) |
| `tesseract` / `pdftoppm` | Missing | OCR / PDF rasterization utilities (will be containerized) |
| `psql` / `redis-cli` / `qdrant` | Missing | Runtime services (will run in Docker Compose) |
| `openclaw` | Missing | Not installed globally or locally |

---

## 5. Missing Dependencies

For the target platform stack:
- **Runtime / Infrastructure:** Docker Engine + Compose v2 (on VPS and optional local dev), Node `24.24.0+` (for host OpenClaw CLI if run outside Docker), Python `3.11` or `3.12` (Docker image).
- **Backend Python packages:** `fastapi`, `uvicorn`, `pydantic` v2, `sqlalchemy` / `alembic`, `psycopg` (PostgreSQL), `redis` / task queue (`celery` or `arq`), `qdrant-client`, `boto3` (S3-compatible storage), `httpx`.
- **AI provider SDKs:** `anthropic`, `openai`, `google-genai`, Ollama HTTP client (`httpx`).
- **Document ingestion & generation:** `docling`, `pymupdf` (`fitz`), `paddleocr` / `paddlepaddle`, `python-docx>=1.0`, `libreoffice` (system binary for headless PDF export), `python-magic` / file signature validation.
- **Security & observability:** `cryptography` (envelope/field encryption if needed), `slowapi` / Redis rate limiter, `structlog` / OpenTelemetry, `pytest`, `ruff`, `mypy`.

---

## 6. Security Issues & Findings (Baseline)

| Severity | Finding | Remediation |
| --- | --- | --- |
| High | No Git repository initialized — no audit trail, checkpoints, or rollback safety | Initialize Git (`git init`) with clean `.gitignore` before Phase 1 (after user approval) |
| High | `openclaw-main.zip` (222 MB) is inside the project root — bloats repo & risks accidental commit of unrelated code | Move outside workspace or ignore (`openclaw-main.zip`) and track OpenClaw via pinned image/digest |
| Medium | `.gitignore` includes `.env` and `.envrc`, but lacks `generated/`, `uploads/`, `tmp/`, `*.key`, `*.pem`, `*.sqlite*`, `backups/`, `*.zip` | Expand `.gitignore` before handling any client data or credentials |
| Medium | Local `node v24.22.2` is below OpenClaw's security-recommended `v24.24.0+` | Pin `node:24.24.0-trixie-slim` (matching OpenClaw Dockerfile) or upgrade `nvm` node |
| Medium | All 12 templates lack jurisdiction disclaimers tailored to Malaysia (U.S./EU governing law present) | Enforce explicit `jurisdiction` metadata and warning banners in generation pipeline |
| Low | `dpa-global` original `.docx` has `trackRevisions=True` | Ensure template ingestion accepts changes cleanly and strips revision metadata from generated client docs |
| Info | No secrets, API keys, or Telegram tokens were found anywhere in the repo | Keep all secrets in environment / secrets manager outside Git |

---

## 7. Reusable Components

1. **`scripts/convert_docx.py`** — Solid OOXML-aware `.docx` → Markdown converter (handles hyperlinks, `HYPERLINK` fields, nested `sdt`/`ins`, `numId` style inheritance, `numId="0"` suppression, signature blocks, CommonMark emphasis, zero-width char stripping, General Legal attribution).
2. **`scripts/check_conversion.py`** — Reusable regression gate for template conversion integrity.
3. **`scripts/fetch_templates.py`** — Useful only if refreshing upstream General Legal `.docx` sources.
4. **`docx-originals/*.docx` & `templates/*/template.md` + `README.md`** — Immediate test corpus for ingestion, placeholder extraction, comparison, and DOCX/PDF round-trip testing.
5. **OpenClaw `docker-compose.yml`, `Dockerfile`, Telegram channel, and `SKILL.md` framework** — Ready-made gateway & channel layer; no need to reimplement Telegram polling, pairing, or attachment chunking from scratch.

---

## 8. Recommended Implementation Order

1. **Phase 0 (Current):** Complete audit & design docs; obtain approval on jurisdiction policy, model privacy policy, Git init, and OpenClaw source handling.
2. **Phase 1:** Minimal secure Compose scaffold (PostgreSQL + Redis + FastAPI health check + OpenClaw gateway + Telegram bot in private pairing mode + basic `/start`, `/help`, `/status`).
3. **Phase 2:** Document ingestion pipeline (S3 storage, validation, Docling + PyMuPDF + PaddleOCR worker, clause/page provenance, Qdrant indexing, prompt-injection isolation).
4. **Phase 3:** Template registry + placeholder/conditional engine + DOCX/PDF generator (`python-docx` + LibreOffice) + approval gate before delivery.
5. **Phase 4:** Semantic contract comparison & risk review engine + structured reports.
6. **Phase 5:** Malaysian legal research engine (authoritative source registry, freshness/amendment tracking, citation verification, RAG with strict anti-fabrication rules).
7. **Phase 6:** Security hardening, full test suite, backups/restore, monitoring, VPS deployment runbook, and rollback drills.
