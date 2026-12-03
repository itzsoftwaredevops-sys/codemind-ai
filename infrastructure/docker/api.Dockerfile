FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml ./
COPY apps/api ./apps/api
COPY apps/worker ./apps/worker
COPY packages/analysis-core ./packages/analysis-core
COPY packages/language-adapters ./packages/language-adapters
COPY packages/ai-core ./packages/ai-core

RUN groupadd --system codemind && \
    useradd --system --gid codemind --create-home --home-dir /home/codemind codemind && \
    pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e ./packages/language-adapters -e ./packages/analysis-core -e ./packages/ai-core -e ./apps/worker -e ./apps/api && \
    mkdir -p /app/storage && \
    chown -R codemind:codemind /app /home/codemind

USER codemind
WORKDIR /app/apps/api

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
    CMD ["sh", "-c", "python -c \"import os, urllib.request; port = os.getenv('PORT', '8000'); urllib.request.urlopen(f'http://127.0.0.1:{port}/api/v1/health', timeout=3)\""]

CMD ["sh", "-c", "if [ \"${SKIP_MIGRATIONS_ON_BOOT:-false}\" != \"true\" ]; then alembic upgrade head; fi && exec uvicorn codemind_api.main:app --host 0.0.0.0 --port \"${PORT:-8000}\" --timeout-graceful-shutdown 30"]
