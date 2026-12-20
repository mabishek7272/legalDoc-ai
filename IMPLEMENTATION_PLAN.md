# Implementation Plan — OpenClaw Legal Intelligence Platform

Each phase follows the workflow: **Inspect → Checklist → Implement → Real Tests → Fix → Docs → Report → Approval Gate** (before major infrastructure changes or deployments).

---

## Phase 0 — Repository Audit & Architecture *(COMPLETE)*

- [x] Inspect workspace files, scripts, templates, and `.docx` originals (SHA-256, placeholders, jurisdictions, tables, track changes)
- [x] Inspect `openclaw-main.zip` (`v2026.12.15`) docs, `Dockerfile`, `docker-compose.yml`, Telegram & security specs
- [x] Audit installed local tools & missing dependencies
- [x] Create [REPOSITORY_AUDIT.md](REPOSITORY_AUDIT.md), [TEMPLATE_INVENTORY.md](TEMPLATE_INVENTORY.md), [ARCHITECTURE.md](ARCHITECTURE.md), [SECURITY_PLAN.md](SECURITY_PLAN.md), [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md)
- [x] **Approval gate resolved (2026-12-20):**
  1. Git initialized (`git init`, expanded `.gitignore`, commit `3f9e3a6`, tag `phase-0-baseline`).
  2. `openclaw-main.zip` moved outside the repo to an external vendor directory; OpenClaw will run from its pinned Docker image/CLI, not built from the vendored zip.
  3. Sole AI provider: **OpenRouter** (proxies Claude/GPT/Gemini/etc. via one HTTP adapter). No `local_only`/Ollama carve-out — all matters, including `confidential`/`restricted`, route through OpenRouter (see [SECURITY_PLAN.md](SECURITY_PLAN.md) §1 for the accepted residual risk).
  4. VPS provided (IP/SSH access given) but currently uses password SSH auth — flagged as a Phase 6 pre-deployment blocker (rotate credentials, switch to key-only auth) rather than blocking Phase 1. CPU/RAM/GPU specs and S3 backend (self-hosted MinIO vs. managed) still to be confirmed before Phase 6 provisioning.
  5. Malaysian-drafted base templates: not yet provided — revisit at start of Phase 3; the 12 existing templates stay `reference_only` until then.

---

## Phase 1 — OpenClaw Installation & Telegram Integration

**Goal:** Secure, private Telegram bot connected to OpenClaw + minimal FastAPI + PostgreSQL + Redis + Docker Compose skeleton.

- [ ] Expand `.gitignore` and initialize Git checkpoint (`phase-0-baseline`).
- [ ] Create repo layout: `services/api/` (FastAPI), `services/worker/`, `skills/legal-intelligence/`, `deploy/` (`docker-compose.yml`, Dockerfiles, `.env.example`).
- [ ] Implement core DB schema v1 (Alembic migrations): `users`, `matters`, `matter_members`, `audit_events`, `llm_usage_logs`.
- [ ] Implement central AI provider router v1 (`BaseLLMProvider` interface + OpenRouter adapter; task-based model map, timeouts, retries, usage tracking — no provider-selection gate since OpenRouter is the sole provider).
- [ ] Configure OpenClaw hardened baseline + Telegram BotFather token (`dmPolicy: "pairing"`, numeric `allowFrom`, private chat only).
- [ ] Wire commands `/start`, `/help`, `/status`, `/cancel` via workspace skill + authenticated internal API.
- [ ] Verify end-to-end health checks, pairing flow, unauthorized-user rejection, and unit tests.

---

## Phase 2 — Document Ingestion & Intelligence

**Goal:** Upload PDF/DOCX/TXT/scanned docs via Telegram, validate/encrypt/store in S3, parse with provenance, index in Qdrant, and answer/extract legal metadata.

- [ ] Add S3-compatible storage service (MinIO locally/VPS or external S3) with validation (MIME + magic bytes + size/zip-bomb limits).
- [ ] Build Redis background worker with **PyMuPDF**, **Docling**, and **PaddleOCR** fallback.
- [ ] Build canonical `ParsedDocument` schema preserving page, paragraph, clause, table, and schedule references.
- [ ] Index chunks in **Qdrant** with mandatory `matter_id` payload isolation.
- [ ] Implement Document Analyst extraction (parties, definitions, dates, obligations, rights, payment, termination, liability/indemnity, confidentiality, governing law, dispute resolution, signatures/schedules).
- [ ] Add prompt-injection boundary tests (malicious instructions embedded in PDF/DOCX must never alter system behavior).
- [ ] Wire `/analyse` command with progress updates and temp-file cleanup.

---

## Phase 3 — Legal Template Engine & Document Generation

**Goal:** Extensible, versioned template engine producing formatted DOCX and PDF drafts with conversational field collection and mandatory user approval.

- [ ] Seed the 12 existing `.docx` originals as `status: reference_only` (non-MY jurisdiction warning enforced) with automated SHA-256 versioning.
- [ ] Build unified placeholder extractor (`<mark>`, `[bracket]`, `___` blanks across body, tables, headers, footers) + conditional clause schema.
- [ ] Implement conversational slot-filling workflow via `/new` (never invents missing facts; validates types/required fields).
- [ ] Build in-place OOXML/`python-docx` renderer + headless **LibreOffice** PDF export.
- [ ] Implement unresolved-placeholder detector + Compliance Reviewer consistency check.
- [ ] Add version history + `DRAFT — FOR REVIEW` label + explicit Telegram approval workflow before marking `approved` and sending final DOCX/PDF attachments.
- [ ] Verify round-trip formatting tests on both simple (`mutual-nda`) and complex (`dpa-global`, `master-services-agreement`) templates.

---

## Phase 4 — Contract Comparison & Risk Analysis

**Goal:** Semantic clause-by-clause comparison of 2+ uploaded contracts + structured risk & amendment reports.

- [ ] Build hybrid clause aligner (numbering/heading + embedding similarity).
- [ ] Implement semantic diff analyzer (added/removed/modified, obligation shifts, financial, liability/indemnity, termination, missing protections, ambiguities).
- [ ] Implement Risk Reviewer scoring & recommended amendment generation (redline wording + fallback positions).
- [ ] Render executive summary in Telegram + downloadable DOCX/PDF comparison report.
- [ ] Wire `/compare` and `/review` commands.
- [ ] Test with real modified contract pairs (including renumbered clauses and subtle indemnity shifts).

---

## Phase 5 — Malaysian Legal Research & Knowledge Base

**Goal:** Source-aware, citation-verified Malaysian legal research engine with currency tracking.

- [ ] Define official source registry schema (title, authority, URL, publication date, effective date, amendments, repealed status, retrieval date, SHA-256).
- [ ] Build respectful source connectors / ingestion pipelines for AGC Federal Legislation, Federal Gazette, Malaysian Judiciary, Bank Negara Malaysia, Securities Commission Malaysia, and optional regulators (e.g., JPDP/SSM).
- [ ] Index verified sources in separate Qdrant collection (`malaysian_legal_sources`).
- [ ] Enforce structured output separating: Verified Source | Interpretation | Contractual Facts | Assumptions | Unverified Info | Recommended Legal Review.
- [ ] Implement anti-fabrication & superseded-law checks (test against fake section citations and repealed provisions).
- [ ] Wire `/research` command.

---

## Phase 6 — Security Hardening, Testing & Cloud VPS Deployment

**Goal:** Production-ready, audited, backed-up Docker Compose deployment on Cloud VPS.

- [ ] Full test suite: unit, integration, RBAC isolation, cross-matter leak tests, prompt-injection tests, upload fuzzing, load/rate-limit tests.
- [ ] Container hardening (non-root, `cap_drop: ALL`, resource limits, pinned image digests, no public DB/Redis/Qdrant/MinIO/API ports).
- [ ] Automated encrypted backups (`pg_dump`, Qdrant snapshot, S3 sync) + verified restore drill script.
- [ ] Monitoring, structured JSON logging with secret redaction, health-check alerts, error tracking.
- [ ] Deployment, update, and rollback runbook (`deploy/DEPLOYMENT.md`).
- [ ] Secret scan (`gitleaks`) and dependency vulnerability scan (`pip-audit` / `trivy`).
- [ ] **Approval gate:** Explicit sign-off before provisioning or deploying to Cloud VPS.
