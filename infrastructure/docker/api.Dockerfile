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
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)"]

CMD ["sh", "-c", "alembic upgrade head && uvicorn codemind_api.main:app --host 0.0.0.0 --port 8000"]
