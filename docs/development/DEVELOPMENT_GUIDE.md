# Development Guide — CODEMIND AI

## 1. Prerequisites

| Tool | Required Version | Purpose |
| :--- | :--- | :--- |
| Python | 3.12+ (Container baseline: 3.12) | Backend API, Worker, Analysis Engine, AI Core |
| Node.js | 20+ (LTS) or 24+ | Frontend Next.js & shared TS packages |
| pnpm | 10+ / 12+ | Workspace package management |
| Git | 2.40+ | Version control |
| Docker & Docker Compose | Latest stable (required from Phase 1) | Local PostgreSQL (`pgvector`), Redis, isolated services |

## 2. Environment Setup

1. Copy `.env.example` to `.env` (never commit `.env`):
   ```powershell
   Copy-Item .env.example .env
   ```
2. Update local secrets (`JWT_SECRET_KEY`, `APP_ENCRYPTION_KEY`, `POSTGRES_PASSWORD`) with randomly generated values.

## 3. Running Phase 0 Verification

```powershell
python scripts/verify_env.py
python -m pytest tests/unit
```

Or run the combined script:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/dev-check.ps1
```

## 4. Monorepo Conventions

- **Python Packages:** `apps/api`, `apps/worker`, `packages/analysis-core`, `packages/language-adapters`, `packages/ai-core`. Each uses `pyproject.toml` and `src/` layout.
- **TypeScript Packages:** Managed via `pnpm-workspace.yaml` (`apps/web`, `packages/shared`, `packages/ui`).
- **Docker Services:** Defined in `docker-compose.yml` (`postgres`, `redis`, `api`, `worker`, `web`).
