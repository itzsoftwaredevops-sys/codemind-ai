# External Email Verification Report (`EXT-2`) — Stage 11B.5

- **Date:** 2026-12-31
- **Default Transport:** `disabled` (preserved)
- **Expenditure:** **₦0** · **External Emails Sent:** **`0`**

## 1. Layered Verification Classifications

| Layer | Status | Evidence / Basis |
| :--- | :---: | :--- |
| 1. Local Loopback SMTP Verification | **LOCAL VERIFIED** | `tests/integration/test_email_workflows.py` (`2/2` pass): real in-process RFC-5321 loopback SMTP + `.eml` file capture + `memory` transport covering verification, reset, password-changed, workspace invitation, HTML/text MIME, HTML escaping, URLs, token expiration, single-use rejection, session revocation, idempotency, delivery failure, and credential/token redaction. |
| 2. External SMTP Sandbox Acceptance | **BLOCKED** | Awaiting owner-created free sandbox account and transient env credentials (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `EMAIL_FROM_ADDRESS`). Opt-in harness ready: [`scripts/verify_external_smtp.py`](../../scripts/verify_external_smtp.py) (`--mode sandbox`). |
| 3. Real Controlled Inbox Delivery | **BLOCKED** | Requires owner-provided dedicated recipient email and explicit transmission authorization (`--mode controlled-inbox --confirm-recipient <email>`). No external email transmitted. |
| 4. Production Deliverability (SPF/DKIM/DMARC) | **BLOCKED / NOT VERIFIED** | Requires a verified custom sending domain and production SMTP provider (out of scope at `₦0`). |

> **Governance Rule:** Sandbox acceptance must never be classified as real controlled inbox delivery or production deliverability.

## 2. Official Zero-Cost SMTP Testing Options (No Accounts Created)

| Provider | Free Volume Limit | Real Delivery? | Credit Card? | Key Terms / Constraints |
| :--- | :---: | :---: | :---: | :--- |
| **Mailtrap Email Sandbox** | `50` test emails / month (`1` sandbox, `10` stored FIFO, `1` msg/10s, `5 MB` max) | No (isolated sandbox) | No | Cannot forward to real inboxes on free tier. |
| **Ethereal Email** | `200` messages / hour (`100 MB` storage, ephemeral retention) | No (fake SMTP/IMAP catcher) | No | Developer testing only; no real delivery. |
| **Brevo Free SMTP** | `300` emails / day (no rollover) | **Yes** | No | Includes Brevo branding/logo on free tier; strict rate caps. |

## 3. Exact Owner Actions to Unblock `EXT-2`

1. Choose **sandbox** (Mailtrap/Ethereal) or **controlled real delivery** (Brevo free tier).
2. Set credentials strictly in local environment variables (never committed, never pasted into chat).
3. Run:
   ```powershell
   $env:EMAIL_TRANSPORT="smtp"
   .\.venv\Scripts\python.exe scripts/verify_external_smtp.py --mode sandbox --confirm-recipient <your-test-address>
   ```
   *(Switch `--mode controlled-inbox` only for an owner-owned recipient explicitly approved for real delivery.)*
