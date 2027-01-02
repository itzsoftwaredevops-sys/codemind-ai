# Repository Entry-Point Intelligence Report (Stage 11B.11 Phase F)

- **Date:** `2027-01-02`
- **New Module:** [`packages/analysis-core/src/analysis_core/static_analysis/entrypoint_analyzer.py`](../../packages/analysis-core/src/analysis_core/static_analysis/entrypoint_analyzer.py)
- **Wired Into:** [`packages/analysis-core/src/analysis_core/static_analysis/pipeline.py`](../../packages/analysis-core/src/analysis_core/static_analysis/pipeline.py) (`StaticAnalysisResult.entrypoints`) and [`packages/ai-core/src/ai_core/copilot_agent.py`](../../packages/ai-core/src/ai_core/copilot_agent.py) (`_select_representative_metadata_files`).
- **Trigger Defects:** In Stage 11B.10, `RW-MB-03` (`miguelgrinberg/microblog`) cited `.flaskenv`, `.gitattributes`, `.gitignore`, and `Dockerfile` instead of `app/__init__.py`/`microblog.py`; `RW-PK-02` (`lukeed/polka`) cited `examples/*` instead of `packages/polka/index.js`.

## 1. Seven Entry-Point Categories

| Category | Priority | Static Evidence Sources |
|---|---|---|
| `CONFIRMED_APP` | 1 | `create_app(...)`, `Flask(...)`, `FastAPI(...)`, `Starlette(...)`, `express()`, `fastify()`, `new Koa()`, `new Hono()`, `polka()`, `wsgi.py`, `asgi.py`, `manage.py` |
| `PROBABLE_APP` | 2 | Root/primary-dir bootstrap files (`app.py`, `main.py`, `autoapp.py`, `server.py`, `index.ts`, `index.js`, `page.tsx`, `layout.tsx`) or root module importing `app.create_app` |
| `LIBRARY_EXPORT` | 3 | `package.json` `main`, `module`, `exports`, or monorepo `packages/*/package.json` root index |
| `CLI_ENTRYPOINT` | 4 | `package.json` `bin`, `pyproject.toml` `[project.scripts]` / `[tool.poetry.scripts]`, Python `__main__.py`, `if __name__ == "__main__":` |
| `UNKNOWN` | 5 | Unclassified fallback |
| `EXAMPLE_ENTRYPOINT` | 6 | `examples/*`, `recipes/*`, `demo/*` (never promoted by `package.json` root index scanning!) |
| `TEST_ENTRYPOINT` | 7 | `tests/*`, `test/*`, `tests.py`, `conftest.py`, `*.test.*`, `*.spec.*` |

Every `EntrypointCandidate` carries explicit `file_path`, `category`, `evidence`, `package_root`, and `priority_rank`.

## 2. Explicit Metadata Query Preferences

Dotfiles (`.flaskenv`, `.gitignore`, `.github/*`, `.circleci/*`), examples, docs, and tests are strictly deprioritized on general repository-structure queries — **unless** the user explicitly asks about dotfiles, examples, documentation, or tests, in which case `_select_representative_metadata_files` honors that explicit request.

## 3. Diagnostic Fix Verification

- **`RW-MB-03` (`miguelgrinberg/microblog`):** Before: `.flaskenv`, `.gitattributes`, `.gitignore`, `Dockerfile` -> After: **`app/__init__.py` (`CONFIRMED_APP`), `microblog.py` (`PROBABLE_APP`), `config.py`**.
- **`RW-PK-02` (`lukeed/polka`):** Skipping `examples/*/package.json` inside `_scan_package_json` ensures `packages/polka/index.js` (`LIBRARY_EXPORT`) leads instead of `examples/async-json/index.js`.
- **Unit Tests:** `tests/unit/test_stage11b11_entrypoint_intelligence.py` (`3/3` passed).
