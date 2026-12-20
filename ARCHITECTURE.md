# Architecture — OpenClaw Legal Intelligence Platform

**Jurisdiction:** Malaysia (extensible to multi-jurisdiction)
**Scope:** All legal document categories (template- and schema-driven)
**Deployment target:** Cloud VPS with Docker Compose (private internal networks)

---

## 1. High-Level Architecture

```text
                         ┌────────────────────────────┐
                         │  Telegram App (Private DM) │
                         │  Paired numeric user IDs   │
                         └──────────────┬─────────────┘
                                        │ HTTPS Bot API
                                        ▼
┌──────────────────────────────────────────────────────────────────────┐
│                       Docker Private Network                         │
│                                                                      │
│  ┌─────────────────────────┐          ┌───────────────────────────┐  │
│  │  openclaw-gateway       │  HTTP /  │  legal-api (FastAPI)      │  │
│  │  (Channel, pairing,     │◄────────►│  Auth, Matters, Templates │  │
│  │   session, media send,  │  MCP /   │  AI Router, Audit, RBAC   │  │
│  │   workspace SKILL.md)   │  Bearer  └─┬──────┬───────┬───────┬──┘  │
│  └─────────────────────────┘            │      │       │       │     │
│                                         ▼      ▼       ▼       ▼     │
│                                    ┌────────┬──────┬──────┬───────┐  │
│                                    │Postgres│Redis │Qdrant│  S3   │  │
│                                    │(meta,  │(jobs,│(vec  │(MinIO │  │
│                                    │ audit, │rate  │store)│/ S3   │  │
│                                    │ versions)limit)│     │enc.)  │  │
│                                    └────────┴──┬───┴──────┴───────┘  │
│                                                ▼                     │
│                                    ┌───────────────────────────┐     │
│                                    │  legal-worker (Python)    │     │
│                                    │  Docling + PyMuPDF +      │     │
│                                    │  PaddleOCR + python-docx  │     │
│                                    │  + LibreOffice headless   │     │
│                                    └───────────────────────────┘     │
└──────────────────────────────────────────────────────────────────────┘
                                        │ Outbound HTTPS (policy-gated)
                                        ▼
     ┌──────────────────────────────────────────────────────────┐
     │ AI Provider (via Central Router)   │  MY Legal Sources   │
     │ OpenRouter (Claude/GPT/Gemini/...) │  AGC, Gazette, etc. │
     └──────────────────────────────────────────────────────────┘
```

**Design principle:** OpenClaw handles Telegram messaging, pairing, allowlists, session isolation, progress updates, and document attachment delivery. The **FastAPI backend** is the system of record for matters, access control, templates, documents, audit logs, AI routing, and background jobs. No databases, Qdrant, Redis, or MinIO admin ports are exposed to the public internet.

---

## 2. Agent Intelligence Roles (Modular, Shared Services)

Rather than autonomous multi-agent loops, roles are implemented as **typed workflow handlers / modules** sharing the same database, retrieval, and AI router services, orchestrated by a deterministic state machine inside the Legal Coordinator:

| Role | Responsibility | Default Model Tier | Primary Services |
| --- | --- | --- | --- |
| **Legal Coordinator** | Parses intent/commands (`/new`, `/analyse`, `/compare`, `/research`, `/review`), enforces matter context, tracks workflow state & human approval gates | Fast structured | FastAPI orchestrator, PostgreSQL state |
| **Document Analyst** | Structures extracted PDF/DOCX/OCR content into parties, definitions, dates, obligations, payment, termination, liability, indemnity, confidentiality, governing law, dispute resolution, signatures & schedules with page/para/clause provenance | Local/fast (extraction) + strong (nuance) | Docling, PyMuPDF, PaddleOCR, Qdrant |
| **Contract Comparator** | Aligns clauses semantically across 2+ agreements; outputs added/removed/modified clauses, obligation shifts, financial/liability/termination deltas, ambiguities, missing protections, risk matrix & amendments | Strong reasoning | Comparison engine, Qdrant embeddings |
| **Legal Drafter** | Maps user answers to versioned templates, evaluates conditional clauses, drafts/revises clauses, preserves DOCX formatting, flags unresolved placeholders | Strong reasoning | Template engine, `python-docx`, LibreOffice |
| **Risk Reviewer** | Identifies legal, commercial, and operational exposure against configurable checklists and Malaysian statutory context | Strong reasoning | Risk rules + MY research citations |
| **Compliance Reviewer** | Checks completeness, internal cross-reference consistency, unresolved placeholders, jurisdiction mismatch, and citation verification | Medium/strong structured | Validator + citation checker |
| **Legal Researcher** | Queries approved Malaysian legal sources (indexed + live fetch), enforces source-status tagging and currency checks (effective date/amendments) | Strong reasoning + retrieval | Research registry, Qdrant, HTTP fetcher |

Every role treats uploaded document content as **untrusted data** (delimited, sanitized, tool-disabled during extraction) to prevent prompt injection.

---

## 3. Core Subsystems

### 3.1 Document Ingestion & Intelligence Pipeline (Worker)
1. Validate upload (MIME + magic bytes, extension allowlist, size limit, malware/zip-bomb guard).
2. Store encrypted original in S3-compatible bucket under `matters/<matter_id>/docs/<doc_id>/v<n>/original.<ext>`.
3. Enqueue job in Redis; return job ID immediately to Telegram (`/status`).
4. Extract layout & text:
   - Native DOCX → `python-docx` / OOXML preserving styles, tables, headers/footers, and paragraph/clause indices.
   - Native PDF → **Docling** (structure, tables, schedules) + **PyMuPDF** (page geometry, bounding boxes, fast text check).
   - Scanned PDF / images → rasterize + **PaddleOCR** fallback when text density falls below threshold.
   - TXT → UTF-8 normalized parser.
5. Normalize into canonical `ParsedDocument` JSON (`pages[] -> blocks[] -> {clause_ref, page, para, text, type: heading|paragraph|table|schedule|signature}`).
6. Chunk & embed into **Qdrant** with mandatory payload filters: `tenant_id`, `matter_id`, `doc_id`, `version`, `classification`.
7. Extract structured legal entities/clauses with provenance links; persist to PostgreSQL.
8. Securely delete all temporary files in `finally` blocks.

### 3.2 Contract Comparison Engine
- Stage 1: Parse both (or N) documents into canonical clause trees.
- Stage 2: Align clauses via hybrid matching (section/title heuristics + embedding similarity) so renumbered or moved clauses still match.
- Stage 3: For each aligned pair, added clause, or removed clause, run semantic legal comparison producing typed JSON:
  - `change_type` (`added | removed | modified | renumbered | unchanged`)
  - `legal_effect`, `obligation_delta`, `financial_impact`, `liability_indemnity_impact`, `termination_impact`
  - `risk_rating` (`low | medium | high | critical`) + rationale + ambiguity/missing-protection flags
  - `recommended_amendment` (redline-style wording + fallback position)
- Stage 4: Compile executive summary, matrix tables, and optional DOCX/PDF comparison report (with redline appendix).

### 3.3 Template-Driven Document Generation Engine
- **Template Registry:** Versioned records in PostgreSQL pointing to immutable original `.docx` files in S3 (starting with the 12 repo originals tagged `reference_only`, extensible to approved Malaysian templates across any category).
- **Placeholder & Conditional Engine:**
  - Auto-extracts `<mark>`, `[bracket]`, and `___` blank fields (including tables/headers/footers).
  - Supports structured conditional blocks (YAML/JSON metadata rules, e.g., `include_arbitration_clause: true`, `governing_law_state`).
  - Conversational Q&A collects only missing required fields; **never invents** contractual facts (names, amounts, dates, IC/SSM numbers, addresses).
- **Rendering:**
  - Fills `.docx` runs in-place via `python-docx` / OOXML preserving original styles, numbering, fonts, and tables.
  - Runs post-render unresolved-placeholder scanner across body, tables, headers, and footers.
  - Exports PDF via **LibreOffice** headless (`soffice --headless --convert-to pdf`).
  - Stores draft version + diff + audit record in PostgreSQL/S3.
- **Human Approval Gate:** Always returns draft summary + preview/attachments marked `DRAFT — FOR REVIEW` with explicit user approval step before finalizing (`approved` state). Never auto-signs, sends, or publishes.

### 3.4 Malaysian Legal Research Engine
- **Source Registry (Tiered Authority):**
  1. Attorney General's Chambers (AGC) — Federal Legislation (`lom.agc.gov.my`)
  2. Federal Gazette (`lom.agc.gov.my` / `federalgazette.agc.gov.my`)
  3. Malaysian Judiciary (`kehakiman.gov.my` / official judgment portals)
  4. Bank Negara Malaysia (`bnm.gov.my`)
  5. Securities Commission Malaysia (`sc.com.my`)
  6. Other official Malaysian regulators (e.g., JPDP/PDPA commissioner, SSM, LHDN, MDEC, MyCC)
- **Stored Source Metadata:** `title`, `authority`, `document_type` (statute/subsidiary_leg/case/guideline/circular), `citation`, `publication_date`, `effective_date`, `amendments[]`, `repealed_or_superseded`, `url`, `retrieved_at`, `content_sha256`.
- **Mandatory Output Separation:** Every research response separates:
  1. Verified legal source (quoted/linked from retrieved record)
  2. Source interpretation (analytical commentary)
  3. Contractual facts (from user/matter documents)
  4. Assumptions
  5. Unverified information / gaps
  6. Recommended legal review (Malaysian advocate & solicitor)
- **Anti-fabrication policy:** If a statute section, case citation, or current amendment status cannot be retrieved from a verified source record, the engine MUST label it **unverified** and refuse to fabricate a citation.

### 3.5 Multi-Model AI Provider Router

**Decision (2026-12-20):** single cloud gateway — **OpenRouter** — is the sole AI provider. No `local_only`/Ollama carve-out: all matters, including `confidential`/`restricted`, route through OpenRouter. This keeps the router to one HTTP adapter and removes the need to operate a local Ollama deployment, at the cost of client data always leaving the VPS for LLM calls (see [SECURITY_PLAN.md](SECURITY_PLAN.md) §1).

- Unified Python interface (`BaseLLMProvider`) with a single concrete adapter:
  - **OpenRouter** (`openrouter` adapter) — one HTTP client (`https://openrouter.ai/api/v1`) that itself proxies Claude, GPT, Gemini, and other models via a `model` string per call (e.g. `anthropic/claude-sonnet-5`, `openai/gpt-5`).
  - The `BaseLLMProvider` interface is still defined generically (not OpenRouter-specific) so a future provider — e.g. a local Ollama adapter, if the client's policy changes — can be added without reworking callers.
- **Routing:**
  - Data classification (`public | internal | confidential | restricted`) is still recorded per matter and logged with every LLM call for audit purposes, but it no longer gates *which provider* is used — it is metadata, not a routing decision.
  - Task-based model map (e.g., `extract`, `classify`, `compare`, `draft`, `research_synthesize`, `compliance_check`) selects which **model string** to pass to OpenRouter, with benchmark-driven selection (e.g., a cheaper/faster model for `extract`/`classify`, a stronger reasoning model for `draft`/`compare`/`research_synthesize`).
  - Per-call timeout, exponential backoff retry, circuit breaker, structured JSON schema validation (Pydantic v2), and full token/cost/latency/model usage logging (without logging raw secrets, prompts, or restricted payloads).

---

## 4. Data Stores & Isolation

- **PostgreSQL:** `users`, `matters`, `matter_members` (RBAC), `documents`, `document_versions`, `parsed_clauses`, `templates`, `template_versions`, `draft_jobs`, `comparisons`, `legal_sources`, `llm_usage_logs`, `audit_events` (append-only). All queries scoped by `user_id` + `matter_id`.
- **Qdrant:** Collections separated by purpose (`matter_documents`, `malaysian_legal_sources`); strict payload filtering on `matter_id` for every search.
- **Redis:** Job queue, progress state, Telegram/API rate-limiting buckets, short-lived conversational locks.
- **S3-compatible Object Storage:** Server-side encryption (SSE-S3/KMS or MinIO KES), private buckets only, short-lived presigned URLs only for internal worker transfers, versioned keys.

---

## 5. OpenClaw ↔ Backend Integration Contract

- OpenClaw loads a workspace skill (`skills/legal-templates/SKILL.md` or `skills/legal-intelligence/SKILL.md`) plus an **MCP server or authenticated internal REST client** pointing to `http://legal-api:8000` over the private Docker network using a service bearer token (bound to the requesting Telegram numeric user ID).
- Telegram commands mapped to deterministic FastAPI endpoints:
  - `/start`, `/help` — onboarding & usage guide (also notes non-legal-advice disclaimer)
  - `/new` — create matter or start template-driven draft flow
  - `/analyse` — trigger document ingestion & structured legal analysis
  - `/compare` — compare 2+ uploaded contracts
  - `/research` — Malaysian legal source research
  - `/review` — risk & compliance review of a draft/contract
  - `/status` — check running job progress / pending approvals
  - `/cancel` — cancel an active job or drafting wizard

---

## 6. Architectural Decisions Log (Initial)

1. **Docker Compose over Kubernetes** initially — simpler, lower operational overhead on a single VPS, easier backup/restore and auditing.
2. **Modular roles over autonomous multi-agent swarms** — predictable latency, lower token cost, enforceable policy gates, testable JSON outputs.
3. **OpenClaw handles Telegram edge; FastAPI owns state & security** — avoids duplicating Bot API logic while keeping legal records/RBAC/encryption firmly in PostgreSQL + S3.
4. **Single-provider AI routing via OpenRouter** — client decision (2026-12-20): no `local_only` carve-out; all matters route through OpenRouter. `BaseLLMProvider` stays generic so a local adapter can be added later if policy changes.
5. **Original templates are immutable** — all edits create new versions; `docx-originals/` is never overwritten by generation runs.
6. **OpenClaw run from its pinned Docker image, not vendored** — the `openclaw-main.zip` source archive is kept outside this repo; the deployment pulls a pinned OpenClaw image/CLI release instead of building from the extracted source, keeping this repo's git history small and avoiding divergence from upstream.
