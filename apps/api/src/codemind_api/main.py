"""FastAPI application entrypoint for CODEMIND AI."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from codemind_api.config import PlatformSettings, get_settings
from codemind_api.core.exceptions import (
    AppError,
    app_error_handler,
    unhandled_error_handler,
    validation_error_handler,
)
from codemind_api.core.logging import configure_logging
from codemind_api.core.rate_limit import SlidingWindowRateLimiter
from codemind_api.routers import (
    ai,
    analysis,
    auth,
    health,
    intelligence,
    projects,
    recommendations,
    reporting,
    repositories,
    security,
    users,
    workspaces,
)


def create_app(settings: PlatformSettings | None = None) -> FastAPI:
    """Construct and configure the CODEMIND AI FastAPI modular monolith."""
    active_settings = settings or get_settings()
    configure_logging(active_settings.log_level, log_format=active_settings.app_log_format)

    app = FastAPI(
        title="CODEMIND AI API",
        version="0.1.0",
        description=(
            "AI-Powered Software Engineering Intelligence & Repository Modernization Platform"
        ),
        openapi_url="/api/v1/openapi.json",
        docs_url="/api/v1/docs",
        redoc_url="/api/v1/redoc",
    )
    app.state.settings = active_settings
    app.state.rate_limiter = SlidingWindowRateLimiter()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Request-ID"],
    )

    @app.middleware("http")
    async def request_id_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    app.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(
        RequestValidationError,
        validation_error_handler,  # type: ignore[arg-type]
    )
    app.add_exception_handler(Exception, unhandled_error_handler)

    api_prefix = "/api/v1"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(users.router, prefix=api_prefix)
    app.include_router(workspaces.router, prefix=api_prefix)
    app.include_router(projects.router, prefix=api_prefix)
    app.include_router(repositories.router, prefix=api_prefix)
    app.include_router(analysis.router, prefix=api_prefix)
    app.include_router(security.router, prefix=api_prefix)
    app.include_router(intelligence.router, prefix=api_prefix)
    app.include_router(ai.router, prefix=api_prefix)
    app.include_router(recommendations.router, prefix=api_prefix)
    app.include_router(reporting.router, prefix=api_prefix)

    return app


app = create_app()
