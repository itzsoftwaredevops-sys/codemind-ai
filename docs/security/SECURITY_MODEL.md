# Security Model & Threat Mitigation — CODEMIND AI

## 1. Core Security Posture

CODEMIND AI treats **all ingested repositories, filenames, manifests, and LLM outputs as untrusted data**. Security controls are enforced at API, worker, storage, and AI boundaries—never solely in frontend UI checks.

## 2. Threat Matrix & Controls

| Threat Domain | Risk | Mandatory Control |
| :--- | :--- | :--- |
| **Untrusted Code Execution** | Malicious code in `setup.py`, `package.json` postinstall, or module imports executing on worker | **Static-only analysis.** Never run `pip`, `npm`, `eval`, `exec`, or dynamic imports on analyzed repos. |
| **Archive Bombs & Zip Slip** | ZIP extraction filling disk or writing outside extraction root (`../../etc/passwd`) | Validate max compressed/uncompressed size, file count limit, compression ratio threshold, reject symlinks, normalize & verify every target path stays inside job temp root. |
| **Cross-Tenant Data Leakage** | User in Workspace A reading Workspace B's repos, findings, or embeddings | Mandatory `workspace_id` ownership check in backend service/repository layer derived from authenticated session + `workspace_members` RBAC. |
| **Broken Auth / Session Hijacking** | Weak passwords, exposed cookies, CSRF | Argon2id/bcrypt password hashing, HttpOnly + SameSite + Secure session cookies, token rotation, CSRF protection on state-changing cookie requests, rate limiting on auth routes. |
| **Secret Exposure** | Committing `.env`, logging GitHub/LLM keys, exposing secrets from scanned repos | `.env` gitignored; provider keys encrypted at rest (`APP_ENCRYPTION_KEY`); log scrubbing; security findings redact secret values before persistence/UI display. |
| **Third-Party AI Data Egress** | Sending proprietary code to external LLMs without consent | Workspace-level `allow_code_egress` opt-in required; explicit user authorization before sending chunks to Gemini/Claude/OpenAI. |
| **Prompt Injection via Code** | Malicious comments in analyzed repo hijacking AI Copilot instructions | System/data separation in prompts, untrusted source fenced as data, strict output schema validation, citation verification against real `repository_files`. |
| **Subprocess Scanner Abuse** | Semgrep / OSV-Scanner hanging or consuming unbounded RAM | Controlled `subprocess.run` with `shell=False`, explicit binary path, sanitized flags, timeouts, working dir isolation, memory/CPU caps. |

## 3. Role-Based Access Control (RBAC) Matrix

| Capability | `SUPER_ADMIN` | `WORKSPACE_OWNER` | `ADMIN` | `DEVELOPER` | `VIEWER` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Manage system health & global users | Yes | No | No | No | No |
| Delete workspace / billing / AI egress policy | Yes | Yes | No | No | No |
| Invite/remove workspace members & roles | Yes | Yes | Yes | No | No |
| Create/delete projects & trigger scans | Yes | Yes | Yes | Yes | No |
| Mark security findings false-positive | Yes | Yes | Yes | Yes | No |
| Read dashboards, graphs, reports, AI Copilot | Yes | Yes | Yes | Yes | Yes |

## 4. Sensitive Data Handling Policy

- Never store plaintext GitHub OAuth tokens or AI provider keys in logs or API responses.
- Never store full unredacted secrets detected in scanned source files; mask middle characters (e.g., `sk-****1234`).
- Audit log all authentication events, role changes, repository ingestions, finding dismissals, and AI provider configuration changes.
