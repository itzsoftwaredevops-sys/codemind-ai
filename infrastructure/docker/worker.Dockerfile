FROM python:3.12-slim

ARG OSV_SCANNER_VERSION=v2.7.1

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/home/codemind \
    SEMGREP_SEND_METRICS=off

WORKDIR /app

COPY pyproject.toml ./
COPY apps/api ./apps/api
COPY apps/worker ./apps/worker
COPY packages/analysis-core ./packages/analysis-core
COPY packages/language-adapters ./packages/language-adapters
COPY packages/ai-core ./packages/ai-core

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl ca-certificates && \
    arch="$(dpkg --print-architecture)" && \
    case "${arch}" in \
      amd64|arm64) ;; \
      *) echo "Unsupported architecture: ${arch}" >&2; exit 1 ;; \
    esac && \
    curl -fsSL "https://github.com/google/osv-scanner/releases/download/${OSV_SCANNER_VERSION}/osv-scanner_linux_${arch}" -o /usr/local/bin/osv-scanner && \
    chmod 0755 /usr/local/bin/osv-scanner && \
    rm -rf /var/lib/apt/lists/* && \
    groupadd --system codemind && \
    useradd --system --gid codemind --create-home --home-dir /home/codemind codemind && \
    pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e ./packages/language-adapters -e ./packages/analysis-core -e ./packages/ai-core -e ./apps/api -e ./apps/worker semgrep && \
    semgrep --version && \
    osv-scanner --version && \
    mkdir -p /app/storage && \
    chown -R codemind:codemind /app /home/codemind

USER codemind
WORKDIR /app/apps/worker

CMD ["celery", "-A", "codemind_worker.celery_app:celery_app", "worker", "--loglevel=info"]
