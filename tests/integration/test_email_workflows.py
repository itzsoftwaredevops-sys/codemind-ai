"""Integration tests for provider-independent email service, templates & loopback SMTP."""

from __future__ import annotations

import email
import email.policy
import logging
import re
import socketserver
import threading
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from codemind_api.config import PlatformSettings, get_settings
from codemind_api.core.security import hash_token
from codemind_api.database import get_session_factory, reset_db_cache
from codemind_api.main import create_app
from codemind_api.models import AuthToken
from codemind_api.services.email_service import (
    EmailPayload,
    clear_memory_outbox,
    get_memory_outbox,
    send_transactional_email,
)
from fastapi.testclient import TestClient


class _LoopbackSmtpState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.messages: list[str] = []

    def add(self, data: str) -> None:
        with self.lock:
            self.messages.append(data)


class _LoopbackSmtpServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int]) -> None:
        self.state = _LoopbackSmtpState()
        super().__init__(server_address, _LoopbackSmtpHandler)


class _LoopbackSmtpHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        server: _LoopbackSmtpServer = self.server  # type: ignore[assignment]
        self.wfile.write(b"220 localhost ESMTP LoopbackCapture\r\n")
        self.wfile.flush()
        while True:
            line_bytes = self.rfile.readline()
            if not line_bytes:
                break
            line = line_bytes.decode("utf-8", errors="replace").strip()
            upper = line.upper()
            if upper.startswith(("EHLO", "HELO")):
                self.wfile.write(b"250-localhost\r\n250 OK\r\n")
            elif upper.startswith(("MAIL FROM", "RCPT TO", "RSET")):
                self.wfile.write(b"250 OK\r\n")
            elif upper == "DATA":
                self.wfile.write(b"354 End data with <CR><LF>.<CR><LF>\r\n")
                self.wfile.flush()
                buf: list[str] = []
                while True:
                    dl = self.rfile.readline()
                    if not dl:
                        break
                    decoded = dl.decode("utf-8", errors="replace")
                    if decoded.strip() == ".":
                        break
                    buf.append(decoded)
                server.state.add("".join(buf))
                self.wfile.write(b"250 Queued\r\n")
            elif upper == "QUIT":
                self.wfile.write(b"221 Bye\r\n")
                self.wfile.flush()
                break
            else:
                self.wfile.write(b"250 OK\r\n")
            self.wfile.flush()


@pytest.fixture()
def loopback_smtp() -> Generator[_LoopbackSmtpServer, None, None]:
    server = _LoopbackSmtpServer(("127.0.0.1", 0))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


def _migrate_sqlite(db_file: Path) -> str:
    db_url = f"sqlite:///{db_file.as_posix()}"
    alembic_ini = Path(__file__).resolve().parents[2] / "apps" / "api" / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))
    alembic_cfg.set_main_option(
        "script_location",
        str(Path(__file__).resolve().parents[2] / "apps" / "api" / "alembic"),
    )
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")
    return db_url


def _extract_plain_body(raw_mime: str) -> str:
    msg = email.message_from_string(raw_mime, policy=email.policy.default)
    part = msg.get_body(preferencelist=("plain",))
    if part is not None:
        return str(part.get_content())
    return raw_mime


def test_loopback_smtp_auth_verification_reset_invite_and_token_guards(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    loopback_smtp: _LoopbackSmtpServer,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """End-to-end verification against real in-process RFC-5321 loopback SMTP."""
    clear_memory_outbox()
    db_url = _migrate_sqlite(tmp_path / "email_smtp.db")
    _, smtp_port = loopback_smtp.server_address

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEV_EXPOSE_AUTH_TOKENS", "true")  # must still be hidden in prod!
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(tmp_path / "storage"))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("JWT_SECRET_KEY", "email-test-jwt-secret-key-32bytes!!")
    monkeypatch.setenv("APP_ENCRYPTION_KEY", "email-test-enc-secret-key-32bytes!!")
    monkeypatch.setenv("EMAIL_TRANSPORT", "smtp")
    monkeypatch.setenv("SMTP_HOST", "127.0.0.1")
    monkeypatch.setenv("SMTP_PORT", str(smtp_port))
    monkeypatch.setenv("SMTP_USE_TLS", "false")
    monkeypatch.setenv("SMTP_USE_SSL", "false")
    monkeypatch.setenv("EMAIL_PUBLIC_APP_URL", "http://localhost:3000")

    get_settings.cache_clear()
    reset_db_cache()
    caplog.set_level(logging.INFO)
    app = create_app(settings=PlatformSettings.from_env())

    with TestClient(app) as client:
        # 1. Register -> verification email delivered via loopback SMTP; API hides token in prod!
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "alice.smtp@example.com",
                "password": "StrongPassword123!",
                "full_name": "Alice <Admin>",
            },
        )
        assert reg.status_code == 201, reg.text
        reg_data = reg.json()["data"]
        assert reg_data["dev_verification_token"] is None
        owner_hdrs = {"Authorization": f"Bearer {reg_data['access_token']}"}

        assert len(loopback_smtp.state.messages) == 1
        verify_raw = loopback_smtp.state.messages[0]
        verify_plain = _extract_plain_body(verify_raw)
        assert "Verify your CODEMIND AI email address" in verify_raw
        assert "text/html" in verify_raw and "text/plain" in verify_raw
        assert "Alice &lt;Admin&gt;" in verify_raw  # HTML escaping enforced
        tok_match = re.search(r"/verify-email\?token=([A-Za-z0-9_\-]+)", verify_plain)
        assert tok_match is not None
        verify_tok = tok_match.group(1)

        # Ensure raw verification token never leaked into application logs
        assert verify_tok not in caplog.text

        # Short malformed token rejected (422) and unknown valid-length token rejected (400)
        assert (
            client.post("/api/v1/auth/verify-email", json={"token": "invalid-token"}).status_code
            == 422
        )
        assert (
            client.post("/api/v1/auth/verify-email", json={"token": "x" * 40}).status_code == 400
        )

        # Valid token succeeds
        ok_verify = client.post("/api/v1/auth/verify-email", json={"token": verify_tok})
        assert ok_verify.status_code == 200

        # Reused token rejected
        assert (
            client.post("/api/v1/auth/verify-email", json={"token": verify_tok}).status_code == 400
        )

        # 2. Password reset -> SMTP email delivered; prod hides dev_token
        req_reset = client.post(
            "/api/v1/auth/password-reset/request",
            json={"email": "alice.smtp@example.com"},
        )
        assert req_reset.status_code == 200
        assert req_reset.json()["data"]["dev_token"] is None
        assert len(loopback_smtp.state.messages) == 2
        reset_raw = loopback_smtp.state.messages[1]
        reset_plain = _extract_plain_body(reset_raw)
        reset_match = re.search(r"/forgot-password\?token=([A-Za-z0-9_\-]+)", reset_plain)
        assert reset_match is not None
        reset_tok = reset_match.group(1)
        assert reset_tok not in caplog.text

        # Confirm reset succeeds & sends security notification email
        ok_reset = client.post(
            "/api/v1/auth/password-reset/confirm",
            json={"token": reset_tok, "new_password": "NewStrongPassword!99"},
        )
        assert ok_reset.status_code == 200
        assert len(loopback_smtp.state.messages) == 3
        assert "password was changed" in loopback_smtp.state.messages[2].lower()

        # Reused reset token rejected
        assert (
            client.post(
                "/api/v1/auth/password-reset/confirm",
                json={"token": reset_tok, "new_password": "AnotherPassword!1"},
            ).status_code
            == 400
        )

        # Expired reset token rejected
        req_reset_2 = client.post(
            "/api/v1/auth/password-reset/request",
            json={"email": "alice.smtp@example.com"},
        )
        assert req_reset_2.status_code == 200
        expired_tok = re.search(
            r"/forgot-password\?token=([A-Za-z0-9_\-]+)",
            _extract_plain_body(loopback_smtp.state.messages[3]),
        )
        assert expired_tok is not None
        exp_val = expired_tok.group(1)
        sf = get_session_factory()
        with sf() as db:
            row = db.query(AuthToken).filter(AuthToken.token_hash == hash_token(exp_val)).one()
            row.expires_at = datetime.now(UTC) - timedelta(minutes=5)
            db.commit()
        assert (
            client.post(
                "/api/v1/auth/password-reset/confirm",
                json={"token": exp_val, "new_password": "TooLatePassword!1"},
            ).status_code
            == 400
        )

        # Previous session token must be revoked after password reset
        revoked_check = client.post(
            "/api/v1/workspaces",
            json={"name": "Should Fail"},
            headers=owner_hdrs,
        )
        assert revoked_check.status_code == 401

        # Re-authenticate Alice with her new password
        relogin = client.post(
            "/api/v1/auth/login",
            json={
                "email": "alice.smtp@example.com",
                "password": "NewStrongPassword!99",
            },
        )
        assert relogin.status_code == 200
        owner_hdrs = {
            "Authorization": f"Bearer {relogin.json()['data']['access_token']}"
        }

        # 3. Workspace invitation email on member addition
        bob = client.post(
            "/api/v1/auth/register",
            json={
                "email": "bob.invite@example.com",
                "password": "StrongPassword123!",
                "full_name": "Bob Member",
            },
        )
        assert bob.status_code == 201
        ws_resp = client.post(
            "/api/v1/workspaces",
            json={"name": "Invite Check WS"},
            headers=owner_hdrs,
        )
        assert ws_resp.status_code == 201
        ws_id = ws_resp.json()["data"]["id"]
        add = client.post(
            f"/api/v1/workspaces/{ws_id}/members",
            json={"email": "bob.invite@example.com", "role": "DEVELOPER"},
            headers=owner_hdrs,
        )
        assert add.status_code == 201
        assert any("Invite Check WS" in m for m in loopback_smtp.state.messages)

    reset_db_cache()
    get_settings.cache_clear()


def test_file_capture_and_delivery_failure_handling(tmp_path: Path) -> None:
    """File capture writes valid .eml + .meta.json; unreachable SMTP fails cleanly."""
    capture_dir = tmp_path / "mail_out"
    file_settings = PlatformSettings.model_validate(
        {
            "EMAIL_TRANSPORT": "file",
            "EMAIL_CAPTURE_DIR": str(capture_dir),
            "EMAIL_FROM_ADDRESS": "no-reply@codemind.local",
        }
    )
    res = send_transactional_email(
        settings=file_settings,
        payload=EmailPayload(
            to_email="dev@example.com",
            subject="Verify",
            html_body="<p>Hello</p>",
            text_body="Hello",
            idempotency_key="file-cap-1",
            category="email_verification",
        ),
    )
    assert res.status == "CAPTURED"
    eml_files = list(capture_dir.glob("*.eml"))
    meta_files = list(capture_dir.glob("*.meta.json"))
    assert len(eml_files) == 1 and len(meta_files) == 1
    raw_eml = eml_files[0].read_text(encoding="utf-8")
    assert "text/plain" in raw_eml and "text/html" in raw_eml

    # Duplicate idempotency key is suppressed
    dup = send_transactional_email(
        settings=file_settings,
        payload=EmailPayload(
            to_email="dev@example.com",
            subject="Verify",
            html_body="<p>Hello</p>",
            text_body="Hello",
            idempotency_key="file-cap-1",
            category="email_verification",
        ),
    )
    assert dup.status == "SKIPPED"
    assert dup.error_code == "DUPLICATE_SUPPRESSED"

    # Unreachable SMTP fails gracefully without raising or leaking secrets
    bad_smtp = PlatformSettings.model_validate(
        {
            "EMAIL_TRANSPORT": "smtp",
            "SMTP_HOST": "127.0.0.1",
            "SMTP_PORT": 1,
            "SMTP_USE_TLS": False,
            "SMTP_USE_SSL": False,
            "SMTP_TIMEOUT_SECONDS": 1.0,
            "SMTP_MAX_RETRIES": 0,
        }
    )
    fail_res = send_transactional_email(
        settings=bad_smtp,
        payload=EmailPayload(
            to_email="dev@example.com",
            subject="Failure Check",
            html_body="<p>secret-token-should-not-appear</p>",
            text_body="secret-token-should-not-appear",
            idempotency_key="bad-smtp-1",
            category="password_reset",
        ),
    )
    assert fail_res.status == "FAILED"
    assert fail_res.error_code == "SMTP_DELIVERY_FAILED"
    assert "secret-token-should-not-appear" not in (fail_res.error_message or "")

    # Memory transport smoke check
    clear_memory_outbox()
    mem_settings = PlatformSettings.model_validate({"EMAIL_TRANSPORT": "memory"})
    mem_res = send_transactional_email(
        settings=mem_settings,
        payload=EmailPayload(
            to_email="mem@example.com",
            subject="Memory",
            html_body="<p>Hi</p>",
            text_body="Hi",
            idempotency_key="mem-1",
        ),
    )
    assert mem_res.status == "CAPTURED"
    assert len(get_memory_outbox()) == 1
