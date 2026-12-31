# Local Transactional Email & SMTP Testing Guide

- **Date:** 2026-12-30
- **Workstream:** `11B.2-C` (`KI-003`)

## Status Classification (Strictly Separated)

| Dimension | Status | Evidence |
| :--- | :---: | :--- |
| Email service & template implementation | **IMPLEMENTED** | `email_service.py`, `email_templates.py`, `config.py`, `auth_service.py`, `workspace_service.py`, `forgot-password/page.tsx` |
| Local SMTP transport & workflow verification | **VERIFIED** | `tests/integration/test_email_workflows.py` (`2/2` passed, exit `0`, in-process RFC-5321 loopback SMTP + `.eml` file capture + unreachable SMTP failure handling) |
| External SMTP delivery (real inbox) | **NOT VERIFIED** | Not configured or executed (`₦0` authorized budget; no external credentials permitted in Stage 11B.2) |

## Environment Variables

All defaults preserve zero-egress behavior (`EMAIL_TRANSPORT=disabled`). Documented in `.env.example`:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `EMAIL_TRANSPORT` | `disabled` | `disabled`, `memory`, `file`, or `smtp` |
| `EMAIL_FROM_ADDRESS` | `no-reply@codemind.local` | Sender email address |
| `EMAIL_FROM_NAME` | `CODEMIND AI` | Sender display name |
| `EMAIL_PUBLIC_APP_URL` | `http://localhost:3000` | Base URL for verification, reset, and workspace links |
| `EMAIL_CAPTURE_DIR` | *(empty)* | Directory where `EMAIL_TRANSPORT=file` writes `.eml` + `.meta.json` pairs |
| `SMTP_HOST` | *(empty)* | SMTP server hostname (required when `EMAIL_TRANSPORT=smtp`) |
| `SMTP_PORT` | `587` | SMTP server port |
| `SMTP_USERNAME` | *(empty)* | Optional SMTP auth username (store in Secret Manager for production) |
| `SMTP_PASSWORD` | *(empty)* | Optional SMTP auth password (never logged or committed) |
| `SMTP_USE_TLS` | `true` | Issue `STARTTLS` with verified `ssl.create_default_context()` |
| `SMTP_USE_SSL` | `false` | Use implicit SMTPS (`smtplib.SMTP_SSL`) |
| `SMTP_TIMEOUT_SECONDS` | `10` | Per-attempt socket timeout |
| `SMTP_MAX_RETRIES` | `2` | Bounded retry count on transient SMTP/network errors |

## Transports

1. `DisabledEmailTransport` (`disabled`): Safe default; returns `SKIPPED` without network I/O.
2. `InMemoryEmailTransport` (`memory`): Isolated test outbox with deterministic failure injection (`set_memory_transport_error`) and idempotency key deduplication.
3. `FileCaptureEmailTransport` (`file`): Writes RFC-5322 `.eml` (`text/plain` + `text/html` MIME multipart) and `.meta.json` (status/category/message-id, never secrets) to `EMAIL_CAPTURE_DIR`.
4. `SmtpEmailTransport` (`smtp`): Standard-library `smtplib` with `STARTTLS` or `SMTP_SSL`, connection timeout, bounded retry loop, structured `EmailDeliveryResult` errors, and thread-safe idempotency key deduplication.

## Branded Templates (`apps/api/src/codemind_api/services/email_templates.py`)

All four templates emit synchronized `text/html` and `text/plain` MIME bodies with strict `html.escape(...)` escaping, `#070708`/`#EFC575` CODEMIND AI header, `#FFFFFF`/`#141518` readable body for email-client compatibility, single-use expiration notices, and plain fallback URLs:

1. **Account verification** (`render_verification_email`) — triggered on registration (`/verify-email?token=...`, `24h` expiry).
2. **Password reset** (`render_password_reset_email`) — triggered on `/api/v1/auth/password-reset/request` (`/forgot-password?token=...`, `1h` expiry; page prefills token from `?token=`).
3. **Password changed security notice** (`render_password_changed_email`) — triggered after successful password reset confirmation and session revocation.
4. **Workspace invitation / member addition** (`render_workspace_invitation_email`) — triggered when a member is added via `POST /api/v1/workspaces/{id}/members`.

## Security Safeguards

- Raw verification and reset tokens are **never** written to application logs (verified via `caplog` assertions in `test_email_workflows.py`).
- In `APP_ENV=production`, `DEV_EXPOSE_AUTH_TOKENS` cannot expose tokens in API responses (`can_expose_dev_tokens` returns `False`).
- SMTP credentials are never returned in API responses or logged on failure.
- Single-use tokens are SHA-256 hashed in `auth_tokens`; invalid, reused, and expired tokens are rejected (`422` for short malformed token, `400` for valid-length unknown/reused/expired token).
- Password reset revokes previous active session tokens (verified: old `Authorization: Bearer` token returns `401` after reset).

## Reproducing Local Verification

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_email_workflows.py -v
```

### Observed Stage 11B.2 Result
- `tests/integration/test_email_workflows.py`: **`2 passed`** (within full `pytest tests -v`: `81 passed, 1 skipped, 17 warnings in 40.58s`, exit `0`).
- Verified against an in-process RFC-5321 loopback SMTP server (`127.0.0.1`, ephemeral port) using `email.message_from_string(..., policy=email.policy.default)` to decode quoted-printable MIME parts cleanly.
- Verified `file` capture `.eml` + `.meta.json` generation, duplicate `idempotency_key` suppression, and unreachable SMTP port failure returning structured `status="FAILED"` without leaking credentials or crashing the caller.
- Zero external emails were transmitted.
