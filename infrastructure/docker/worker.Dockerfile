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

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e ./packages/language-adapters -e ./packages/analysis-core -e ./packages/ai-core -e ./apps/api -e ./apps/worker

WORKDIR /app/apps/worker

CMD ["celery", "-A", "codemind_worker.celery_app:celery_app", "worker", "--loglevel=info"]
