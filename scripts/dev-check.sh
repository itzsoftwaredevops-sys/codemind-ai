#!/usr/bin/env bash
set -euo pipefail

echo "=== CODEMIND AI Verification Suite ==="
python3 scripts/verify_env.py

if command -v ruff >/dev/null 2>&1; then
  ruff check .
fi

if command -v mypy >/dev/null 2>&1; then
  mypy apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src
fi

python3 -m pytest tests -v

if command -v pnpm >/dev/null 2>&1; then
  pnpm run typecheck:web
  pnpm run lint:web
  pnpm run build:web
fi
