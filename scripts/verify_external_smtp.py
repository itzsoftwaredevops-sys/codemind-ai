"""Opt-in external SMTP verification harness for CODEMIND AI (EXT-2).

Preserves the default `disabled` transport. Will NOT transmit any email unless:
  1. `--confirm-recipient <email>` is explicitly passed by the owner, AND
  2. `SMTP_HOST` and `EMAIL_FROM_ADDRESS` are configured in the environment.

Never prints SMTP passwords or raw authentication tokens.
Usage:
    SMTP_HOST=... SMTP_PORT=587 SMTP_USERNAME=... SMTP_PASSWORD=... \
    EMAIL_FROM_ADDRESS=... EMAIL_TRANSPORT=smtp \
    .\\.venv\\Scripts\\python.exe scripts/verify_external_smtp.py \
        --mode sandbox --confirm-recipient test@example.com
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _pkg_src in (
    ROOT / "packages" / "language-adapters" / "src",
    ROOT / "packages" / "analysis-core" / "src",
    ROOT / "packages" / "ai-core" / "src",
    ROOT / "apps" / "worker" / "src",
    ROOT / "apps" / "api" / "src",
):
    if str(_pkg_src) not in sys.path:
        sys.path.insert(0, str(_pkg_src))

from codemind_api.config import PlatformSettings  # noqa: E402
from codemind_api.services.email_service import (  # noqa: E402
    EmailPayload,
    send_transactional_email,
)
from codemind_api.services.email_templates import (  # noqa: E402
    render_password_changed_email,
    render_password_reset_email,
    render_verification_email,
    render_workspace_invitation_email,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Opt-in external SMTP verification harness.")
    parser.add_argument("--mode", choices=("sandbox", "controlled-inbox"), required=True)
    parser.add_argument("--confirm-recipient", required=True)
    parser.add_argument("--app-url", default="http://localhost:3000")
    args = parser.parse_args()

    if not os.environ.get("SMTP_HOST", "").strip():
        print(
            json.dumps(
                {
                    "status": "BLOCKED",
                    "reason": "SMTP_HOST environment variable is not configured.",
                    "emails_sent": 0,
                }
            )
        )
        return 2

    if os.environ.get("EMAIL_TRANSPORT", "disabled").strip().lower() != "smtp":
        print(
            json.dumps(
                {
                    "status": "BLOCKED",
                    "reason": "Set EMAIL_TRANSPORT=smtp explicitly to opt in.",
                    "emails_sent": 0,
                }
            )
        )
        return 2

    settings = PlatformSettings.from_env()
    run_tag = uuid.uuid4().hex[:8]
    base_url = args.app_url.rstrip("/")

    # Synthetic non-sensitive placeholder tokens only (never real user tokens)
    verify_tpl = render_verification_email(
        recipient_name="Verification Test User",
        verify_url=f"{base_url}/verify-email?token=synthetic-preview-verify-{run_tag}",
        expires_hours=24,
    )
    reset_tpl = render_password_reset_email(
        recipient_name="Verification Test User",
        reset_url=f"{base_url}/forgot-password?token=synthetic-preview-reset-{run_tag}",
        expires_hours=1,
    )
    changed_tpl = render_password_changed_email(
        recipient_name="Verification Test User",
        login_url=f"{base_url}/login",
    )
    invite_tpl = render_workspace_invitation_email(
        recipient_name="Verification Test User",
        workspace_name="Stage 11B.5 Verification WS",
        role="DEVELOPER",
        invited_by="Owner",
        workspace_url=f"{base_url}/workspaces",
    )

    templates = [
        ("email_verification", verify_tpl),
        ("password_reset", reset_tpl),
        ("security_notification", changed_tpl),
        ("workspace_invitation", invite_tpl),
    ]

    results = []
    for category, tpl in templates:
        res = send_transactional_email(
            settings=settings,
            payload=EmailPayload(
                to_email=args.confirm_recipient,
                subject=f"[CODEMIND {args.mode}] {tpl.subject}",
                html_body=tpl.html_body,
                text_body=tpl.text_body,
                idempotency_key=f"ext2-{run_tag}-{category}",
                category=category,
            ),
        )
        results.append(
            {
                "category": category,
                "status": res.status,
                "transport": res.transport,
                "attempts": res.attempts,
                "error_code": res.error_code,
                "html_present": (
                    "<html" in tpl.html_body.lower() or "<table" in tpl.html_body.lower()
                ),
                "text_present": len(tpl.text_body.strip()) > 0,
            }
        )

    all_ok = all(r["status"] == "SENT" for r in results)
    print(
        json.dumps(
            {
                "status": "SENT" if all_ok else "FAILED",
                "mode": args.mode,
                "note": (
                    "Sandbox acceptance does NOT establish real inbox delivery."
                    if args.mode == "sandbox"
                    else "Verify receipt manually inside controlled recipient inbox."
                ),
                "results": results,
            },
            indent=2,
        )
    )
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
