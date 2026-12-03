"""In-memory sliding-window rate limiter for API abuse & brute-force protection."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import Request, status

from codemind_api.core.exceptions import AppError


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter scoped per app instance."""

    def __init__(self, *, time_fn: Callable[[], float] = time.monotonic) -> None:
        self._time_fn = time_fn
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def check_and_record(
        self,
        *,
        bucket: str,
        key: str,
        max_requests: int,
        window_seconds: int,
    ) -> tuple[bool, int]:
        """Record an event if under limit; return (allowed, retry_after_seconds)."""
        if max_requests <= 0 or window_seconds <= 0:
            return True, 0

        now = self._time_fn()
        cutoff = now - float(window_seconds)
        composite_key = f"{bucket}:{key}"
        with self._lock:
            dq = self._events[composite_key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= max_requests:
                retry_after = max(1, int((dq[0] + float(window_seconds)) - now) + 1)
                return False, retry_after
            dq.append(now)
            return True, 0


def client_ip_from_request(request: Request) -> str:
    """Resolve client IP safely without trusting spoofable forwarding headers directly."""
    return request.client.host if request.client and request.client.host else "unknown"


def rate_limit_dependency(
    *,
    bucket: str,
    limit_getter: Callable[[object], tuple[bool, int, int]],
) -> Callable[[Request], None]:
    """Build a FastAPI dependency enforcing sliding-window rate limits per client IP."""

    def _dependency(request: Request) -> None:
        settings = getattr(request.app.state, "settings", None)
        limiter = getattr(request.app.state, "rate_limiter", None)
        if settings is None or limiter is None:
            return
        enabled, max_requests, window_seconds = limit_getter(settings)
        if not enabled:
            return
        client_ip = client_ip_from_request(request)
        allowed, retry_after = limiter.check_and_record(
            bucket=bucket,
            key=client_ip,
            max_requests=max_requests,
            window_seconds=window_seconds,
        )
        if not allowed:
            raise AppError(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                code="RATE_LIMIT_EXCEEDED",
                message="Too many requests. Please slow down and try again later.",
                details={"retry_after_seconds": retry_after, "bucket": bucket},
                headers={"Retry-After": str(retry_after)},
            )

    return _dependency
