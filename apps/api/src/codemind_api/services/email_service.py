"""Provider-independent transactional email service with safe local capture and SMTP."""

from __future__ import annotations

import json
import logging
import smtplib
import ssl
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from email.message import EmailMessage as StdEmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path
from typing import Literal, Protocol

from codemind_api.config import PlatformSettings

logger = logging.getLogger(__name__)

DeliveryStatus = Literal["SENT", "CAPTURED", "SKIPPED", "FAILED"]


@dataclass(frozen=True, slots=True)
class EmailPayload:
    """Provider-independent email envelope."""

    to_email: str
    subject: str
    html_body: str
    text_body: str
    idempotency_key: str | None = None
    category: str = "transactional"


@dataclass(frozen=True, slots=True)
class EmailDeliveryResult:
    """Structured delivery outcome without leaking tokens or SMTP credentials."""

    status: DeliveryStatus
    transport: str
    message_id: str | None = None
    attempts: int = 0
    error_code: str | None = None
    error_message: str | None = None


class EmailTransport(Protocol):
    """Pluggable outbound email transport interface."""

    name: str

    def send(
        self,
        *,
        payload: EmailPayload,
        from_address: str,
        from_name: str,
    ) -> EmailDeliveryResult:
        """Deliver or capture a single email message."""


def _build_mime_message(
    *,
    payload: EmailPayload,
    from_address: str,
    from_name: str,
) -> tuple[StdEmailMessage, str]:
    msg = StdEmailMessage()
    msg_id = make_msgid(domain=from_address.split("@")[-1] if "@" in from_address else "local")
    msg["Message-ID"] = msg_id
    msg["From"] = formataddr((from_name, from_address))
    msg["To"] = payload.to_email
    msg["Subject"] = payload.subject
    msg["X-Codemind-Category"] = payload.category
    msg.set_content(payload.text_body)
    msg.add_alternative(payload.html_body, subtype="html")
    return msg, msg_id


_SENT_LOCK = threading.Lock()
_SENT_IDEMPOTENCY_KEYS: set[str] = set()
_MEMORY_OUTBOX: list[tuple[EmailPayload, str, str]] = []
_MEMORY_FORCE_ERROR: str | None = None


def clear_memory_outbox() -> None:
    """Clear the in-memory test transport outbox and deduplication keys."""
    global _MEMORY_FORCE_ERROR
    with _SENT_LOCK:
        _MEMORY_OUTBOX.clear()
        _SENT_IDEMPOTENCY_KEYS.clear()
        _MEMORY_FORCE_ERROR = None


def get_memory_outbox() -> list[EmailPayload]:
    """Return captured payloads from the in-memory test transport."""
    with _SENT_LOCK:
        return [item[0] for item in _MEMORY_OUTBOX]


def set_memory_transport_error(message: str | None) -> None:
    """Inject a synthetic transport failure for deterministic error-handling tests."""
    global _MEMORY_FORCE_ERROR
    with _SENT_LOCK:
        _MEMORY_FORCE_ERROR = message


def _check_and_mark_idempotency(key: str | None) -> bool:
    """Return True if this key was already delivered; otherwise mark it claimed."""
    if not key:
        return False
    with _SENT_LOCK:
        if key in _SENT_IDEMPOTENCY_KEYS:
            return True
        _SENT_IDEMPOTENCY_KEYS.add(key)
        return False


def _release_idempotency(key: str | None) -> None:
    if not key:
        return
    with _SENT_LOCK:
        _SENT_IDEMPOTENCY_KEYS.discard(key)


class DisabledEmailTransport:
    """No-op transport used when EMAIL_TRANSPORT=disabled."""

    name = "disabled"

    def send(
        self,
        *,
        payload: EmailPayload,
        from_address: str,
        from_name: str,
    ) -> EmailDeliveryResult:
        del payload, from_address, from_name
        return EmailDeliveryResult(status="SKIPPED", transport=self.name, attempts=0)


class InMemoryEmailTransport:
    """Isolated in-memory transport for unit/integration tests."""

    name = "memory"

    def send(
        self,
        *,
        payload: EmailPayload,
        from_address: str,
        from_name: str,
    ) -> EmailDeliveryResult:
        if _check_and_mark_idempotency(payload.idempotency_key):
            return EmailDeliveryResult(
                status="SKIPPED",
                transport=self.name,
                attempts=0,
                error_code="DUPLICATE_SUPPRESSED",
            )
        with _SENT_LOCK:
            if _MEMORY_FORCE_ERROR:
                _SENT_IDEMPOTENCY_KEYS.discard(payload.idempotency_key or "")
                return EmailDeliveryResult(
                    status="FAILED",
                    transport=self.name,
                    attempts=1,
                    error_code="MEMORY_INJECTED_ERROR",
                    error_message=_MEMORY_FORCE_ERROR,
                )
            msg_id = f"<mem-{uuid.uuid4().hex}@codemind.local>"
            _MEMORY_OUTBOX.append((payload, from_address, from_name))
        return EmailDeliveryResult(
            status="CAPTURED",
            transport=self.name,
            message_id=msg_id,
            attempts=1,
        )


class FileCaptureEmailTransport:
    """Development mail capture writing .eml and sanitized metadata .json locally."""

    name = "file"

    def __init__(self, capture_dir: Path) -> None:
        self._capture_dir = capture_dir

    def send(
        self,
        *,
        payload: EmailPayload,
        from_address: str,
        from_name: str,
    ) -> EmailDeliveryResult:
        if _check_and_mark_idempotency(payload.idempotency_key):
            return EmailDeliveryResult(
                status="SKIPPED",
                transport=self.name,
                attempts=0,
                error_code="DUPLICATE_SUPPRESSED",
            )
        try:
            self._capture_dir.mkdir(parents=True, exist_ok=True)
            mime_msg, msg_id = _build_mime_message(
                payload=payload,
                from_address=from_address,
                from_name=from_name,
            )
            stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
            stem = f"{stamp}_{payload.category}_{uuid.uuid4().hex[:8]}"
            (self._capture_dir / f"{stem}.eml").write_bytes(mime_msg.as_bytes())
            meta = {
                "message_id": msg_id,
                "category": payload.category,
                "subject": payload.subject,
                "recipient_domain": payload.to_email.split("@")[-1]
                if "@" in payload.to_email
                else "unknown",
                "captured_at": datetime.now(UTC).isoformat(),
            }
            (self._capture_dir / f"{stem}.meta.json").write_text(
                json.dumps(meta, indent=2),
                encoding="utf-8",
            )
            return EmailDeliveryResult(
                status="CAPTURED",
                transport=self.name,
                message_id=msg_id,
                attempts=1,
            )
        except OSError as exc:
            _release_idempotency(payload.idempotency_key)
            return EmailDeliveryResult(
                status="FAILED",
                transport=self.name,
                attempts=1,
                error_code="CAPTURE_IO_ERROR",
                error_message=type(exc).__name__,
            )


class SmtpEmailTransport:
    """Configurable SMTP transport with TLS/SSL, timeout, and bounded retries."""

    name = "smtp"

    def __init__(
        self,
        *,
        host: str,
        port: int,
        username: str = "",
        password: str = "",
        use_tls: bool = True,
        use_ssl: bool = False,
        timeout_seconds: float = 10.0,
        max_retries: int = 2,
    ) -> None:
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._use_tls = use_tls
        self._use_ssl = use_ssl
        self._timeout = max(1.0, timeout_seconds)
        self._max_retries = max(0, min(max_retries, 5))

    def send(
        self,
        *,
        payload: EmailPayload,
        from_address: str,
        from_name: str,
    ) -> EmailDeliveryResult:
        if not self._host:
            return EmailDeliveryResult(
                status="FAILED",
                transport=self.name,
                attempts=0,
                error_code="SMTP_NOT_CONFIGURED",
                error_message="SMTP_HOST is not configured.",
            )
        if _check_and_mark_idempotency(payload.idempotency_key):
            return EmailDeliveryResult(
                status="SKIPPED",
                transport=self.name,
                attempts=0,
                error_code="DUPLICATE_SUPPRESSED",
            )

        mime_msg, msg_id = _build_mime_message(
            payload=payload,
            from_address=from_address,
            from_name=from_name,
        )
        attempts = 0
        last_error_code = "SMTP_DELIVERY_FAILED"
        last_error_name = "UnknownError"
        tls_ctx = ssl.create_default_context()

        for attempt in range(self._max_retries + 1):
            attempts = attempt + 1
            try:
                if self._use_ssl:
                    with smtplib.SMTP_SSL(
                        self._host,
                        self._port,
                        timeout=self._timeout,
                        context=tls_ctx,
                    ) as client:
                        if self._username:
                            client.login(self._username, self._password)
                        client.send_message(mime_msg)
                else:
                    with smtplib.SMTP(
                        self._host,
                        self._port,
                        timeout=self._timeout,
                    ) as client:
                        client.ehlo()
                        if self._use_tls:
                            client.starttls(context=tls_ctx)
                            client.ehlo()
                        if self._username:
                            client.login(self._username, self._password)
                        client.send_message(mime_msg)
                return EmailDeliveryResult(
                    status="SENT",
                    transport=self.name,
                    message_id=msg_id,
                    attempts=attempts,
                )
            except (smtplib.SMTPException, OSError) as exc:
                last_error_name = type(exc).__name__
                last_error_code = (
                    "SMTP_AUTH_FAILED"
                    if isinstance(exc, smtplib.SMTPAuthenticationError)
                    else "SMTP_DELIVERY_FAILED"
                )
                if attempt < self._max_retries:
                    time.sleep(0.05 * (2**attempt))

        _release_idempotency(payload.idempotency_key)
        return EmailDeliveryResult(
            status="FAILED",
            transport=self.name,
            attempts=attempts,
            error_code=last_error_code,
            error_message=last_error_name,
        )


def build_email_transport(settings: PlatformSettings) -> EmailTransport:
    """Build the configured email transport from environment settings."""
    mode = settings.email_transport.strip().lower()
    if mode == "memory":
        return InMemoryEmailTransport()
    if mode == "file":
        capture_dir = (
            Path(settings.email_capture_dir)
            if settings.email_capture_dir.strip()
            else Path(settings.storage_root) / "mail_capture"
        )
        return FileCaptureEmailTransport(capture_dir=capture_dir)
    if mode == "smtp":
        return SmtpEmailTransport(
            host=settings.smtp_host.strip(),
            port=settings.smtp_port,
            username=settings.smtp_username,
            password=settings.smtp_password,
            use_tls=settings.smtp_use_tls,
            use_ssl=settings.smtp_use_ssl,
            timeout_seconds=settings.smtp_timeout_seconds,
            max_retries=settings.smtp_max_retries,
        )
    return DisabledEmailTransport()


def send_transactional_email(
    *,
    settings: PlatformSettings,
    payload: EmailPayload,
) -> EmailDeliveryResult:
    """Dispatch a transactional email safely without exposing tokens or crashing callers."""
    transport = build_email_transport(settings)
    result = transport.send(
        payload=payload,
        from_address=settings.email_from_address,
        from_name=settings.email_from_name,
    )
    if result.status == "FAILED":
        logger.warning(
            "Email delivery failed (category=%s, transport=%s, code=%s, attempts=%d)",
            payload.category,
            result.transport,
            result.error_code,
            result.attempts,
        )
    else:
        logger.info(
            "Email delivery status=%s (category=%s, transport=%s)",
            result.status,
            payload.category,
            result.transport,
        )
    return result
