# Security & Privacy Plan

**Domain:** Confidential Malaysian Legal Documents (privileged & personal data — PDPA 2010 considerations)
**Principle:** Defense in depth, least privilege, fail-closed policy enforcement.

---

## 1. Threat Model

| Threat | Impact | Primary Mitigation |
| --- | --- | --- |
| Unauthorized Telegram access | Exposure of client contracts / matters | `dmPolicy: "allowlist"`, explicit numeric `allowFrom`, private-chat-only restriction, group chats disabled by default. **Correction (2026-12-20):** `dmPolicy: "pairing"` was tried first but confirmed empirically to ignore `allowFrom` entirely and require a separate pairing-code handshake instead -- switched to `"allowlist"`, the mode where `allowFrom` actually gates DM access |
| Prompt injection in uploaded documents | Exfiltration of secrets/other matters, unauthorized tool execution | Strict untrusted-data delimiters; **no shell/filesystem/network/exec tools** exposed during document analysis; OpenClaw hardened baseline (`tools.deny` covering `group:runtime`/`group:fs`/etc., `tools.profile: "messaging"`, `agentToAgent.enabled: false`) |
| Cloud exposure of client data via LLM calls | Breach of client confidentiality / legal privilege | **Decision (2026-12-20):** all matters, including `confidential`/`restricted`, route through OpenRouter — no `local_only`/Ollama carve-out. Residual risk is accepted by the client; mitigated by OpenRouter's no-retention data policy (verify current terms before go-live) and the classification tag being retained for audit/reporting even though it no longer gates routing |
| Cross-matter data leakage | Attorney/client conflict & breach | Mandatory `user_id` + `matter_id` RBAC checks in FastAPI service layer AND mandatory `matter_id` payload filter in Qdrant |
| Exposed databases / admin UIs | Direct data dump or ransomware | Docker internal network only; zero public port bindings for PostgreSQL, Redis, Qdrant, MinIO, FastAPI |
| Malicious file uploads (zip bombs, macro docs, spoofed MIME) | RCE, DoS, parser exploits | Extension allowlist (`.pdf`, `.docx`, `.txt`, `.png`, `.jpg`), magic-byte verification, max file size & page/XML expansion limits, LibreOffice run unprivileged with `--norestore` and no network |
| API key / credential leak | Financial abuse, data compromise | Secrets only via VPS `.env` / Docker secrets (mode `0600`), never committed or logged; automated log redaction + pre-commit secret scanning |
| Fabricated law / accidental execution | Legal malpractice / liability | Verified-source citation requirement, `DRAFT — FOR REVIEW` watermark/label, mandatory human approval gate; no auto-sign/send/publish |

---

## 2. OpenClaw Hardened Baseline

Aligned with OpenClaw's documented hardened baseline (`docs/gateway/security/hardened-baseline.md`):

- `gateway.bind: "loopback"` (inside container/private network only) with strong random `OPENCLAW_GATEWAY_TOKEN` (`openssl rand -hex 32`).
- `session.dmScope: "per-channel-peer"`.
- `channels.telegram.dmPolicy: "allowlist"` with explicit numeric `allowFrom` user IDs (no wildcards).
- Reject group messages by default (`groupPolicy: "disabled"` or strict allowlist with `requireMention: true`).
- `tools.profile: "messaging"` with `group:automation`, `group:runtime`, `group:fs`, `sessions_spawn`, `sessions_send` denied.
- `tools.elevated.enabled: false`, `tools.agentToAgent.enabled: false`.
- Only explicitly registered legal-API MCP/HTTP tools allowed — scoped per requester numeric Telegram ID.
- `channels.telegram.direct["*"].systemPrompt` forces every DM turn to call `verify_user` before replying. **Added (2026-12-20):** a pinned model and an available `verify_user` tool were not sufficient on their own -- confirmed empirically that the agent could answer `/start` with a generic greeting and zero tool calls, because OpenClaw's skill mechanism only gates full skill instructions behind a model-judgment `skills_search` call ("simple conversation needs no search" per OpenClaw's own docs), which is not reliable enough for an authorization-critical check. The per-DM `systemPrompt` override is applied unconditionally every turn, independent of that judgment call.

---

## 3. Application, Storage & Database Security

- **Authentication & Authorization:**
  - Service-to-service Bearer token between OpenClaw and FastAPI (rotated via env/secrets).
  - User-level RBAC (`owner | counsel | reviewer | readonly`) and matter-level ACL (`matter_members`).
  - Verify matter ownership/membership on every read, compare, draft, download, and delete operation.
- **Encryption:**
  - In transit: TLS 1.2+ for Telegram Bot API, cloud AI APIs, external legal sources, and any optional reverse proxy.
  - At rest: S3-compatible server-side encryption (SSE-KMS / MinIO KES) + optional application-level envelope encryption (AES-256-GCM) for `restricted` matter documents; encrypted VPS disk volume.
- **PostgreSQL & Qdrant Isolation:**
  - Dedicated non-superuser DB role for `legal-api` and `legal-worker`.
  - Parameterized SQL (SQLAlchemy ORM); row-level scoping (and optional PostgreSQL RLS for multi-tenant scale).
  - Qdrant API key enabled even on private Docker network.
  - Redis password (`requirepass`) enabled on private Docker network.
- **File Validation & Temp Cleanup:**
  - Reject macros (`.docm`, `.xlsm`), executables, archives, and oversized payloads.
  - Enforce PDF page-count and DOCX uncompressed-size limits (zip-bomb protection).
  - Process files in isolated per-job temp directories inside unprivileged worker container; wipe in `finally` blocks and run periodic orphan cleanup cron.
- **Rate Limiting:**
  - Per-user Redis sliding-window limits for uploads, LLM calls, research fetches, and heavy comparison jobs.
- **Audit Logging:**
  - Append-only `audit_events` table recording `timestamp`, `actor_user_id`, `matter_id`, `action`, `resource_id`, `provider/model` (no raw prompts/secrets), `policy_decision`, and `outcome`.
- **Retention & Deletion:**
  - Configurable retention policy per matter (e.g., 30/90/365 days or manual legal hold).
  - Cryptographic/hard deletion across PostgreSQL, Qdrant vectors, S3 versions, and cached artifacts on approved purge request (with deletion recorded in audit log).
- **Secrets Management:**
  - Never print/log `OPENROUTER_API_KEY`, `TELEGRAM_BOT_TOKEN`, DB/Redis/S3 credentials, or VPS SSH credentials.
  - Add `.env*` (except `.env.example`), `*.pem`, `*.key`, `generated/`, `uploads/`, `backups/` to `.gitignore`.
  - Run `gitleaks` or `detect-secrets` in CI/pre-commit.

---

## 4. Network & VPS Hardening (Phase 6)

- **Open finding (2026-12-20):** the target VPS was provisioned with password-based SSH auth for `ubuntu` on a non-default port. Password auth must be disabled in favor of key-only SSH (`PasswordAuthentication no`), the current password rotated, and `fail2ban` installed **before** any client data touches the box. Track as a pre-deployment blocker in Phase 6.
- **Decision (2026-12-20):** the client explicitly chose to deploy the Phase 2 live stack to this VPS *before* fixing the above finding ("skip hardening, deploy as-is for now"), pulling real deployment forward from Phase 6. The open finding above remains unresolved and is now a live-risk acceptance, not just a pre-deployment blocker — password SSH auth on a public IP is active while this VPS runs client-facing services. Revisit before any real client/matter data is processed on this box.
- UFW / cloud firewall: allow only SSH (key-only, non-root, fail2ban) and outbound HTTPS (plus HTTPS `443` *only* if Telegram Mini App or webhook is intentionally enabled). UFW is already enabled on the target host; verify its rule set matches this policy before deployment.
- **No public ports** for `5432` (Postgres), `6379` (Redis), `6333/6334` (Qdrant), `9000/9001` (MinIO), `8000` (FastAPI), or `18789` (OpenClaw Gateway).
- Run all containers as non-root users with `read_only: true` root filesystems where possible, explicit writable `/tmp` mounts, `cap_drop: ["ALL"]`, and memory/CPU limits.
- Automated encrypted off-site backups (PostgreSQL `pg_dump`, Qdrant snapshots, S3 bucket sync) with tested restore drills.

---

## 5. Legal & Privacy Governance (Malaysia)

- Evaluate **Personal Data Protection Act 2010 (PDPA)** (and amendments) obligations before processing third-party personal data through cloud AI APIs outside Malaysia (cross-border transfer, notice, consent, security principles).
- Display clear non-legal-advice notices on generated drafts and research reports; require qualified Malaysian counsel review before reliance or execution.
- Never auto-sign, auto-send to counterparties, or auto-publish any document.
