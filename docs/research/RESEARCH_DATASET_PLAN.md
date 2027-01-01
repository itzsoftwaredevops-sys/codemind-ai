# Research Dataset & Ground-Truth Plan — CODEMIND AI

**Status:** Dataset Specification Ready · **Zero Fabricated Data**

## 1. Existing Labeled Fixtures (In-Repo)

| Fixture | Manifest | Languages / Frameworks | Labeled Ground Truth |
| :--- | :--- | :--- | :--- |
| `py_fastapi_service` | `tests/benchmarks/manifests/py_fastapi_service.json` | Python / FastAPI / SQLAlchemy | Architecture edges, API endpoints, DB relationships, security rules, Copilot queries |
| `ts_express_prisma` | `tests/benchmarks/manifests/ts_express_prisma.json` | TypeScript / Express / Prisma | Architecture edges, API endpoints, DB relationships, Copilot queries |
| `js_mixed_controls` | `tests/benchmarks/manifests/js_mixed_controls.json` | JavaScript (clean + seeded defects) | Security positive/negative controls |
| `public_sample_repo` | `tests/fixtures/public_sample_repo/` | TypeScript / Express | Verified provenance public landing & AI test fixture |

## 2. Multi-Tier Synthetic Evaluation Generator (`scripts/run_research_evaluation.py`)

Generated on demand in a disposable OS temporary directory and deleted immediately after scoring (zero repository bloat on low-disk hosts):

| Tier | Generated Service Modules | API Endpoints | Purpose |
| :--- | :---: | :---: | :--- |
| `small` | `8` (`src/services/svc_*.py` → `src/core.py`) | `10` (`GET /items/0..9`) | Fast regression & metric verification |
| `medium` | `45` | `10` | Mid-scale extraction & timing check |
| `large` | `200` | `10` | Large synthetic dependency-graph scaling |

*(For 100 / 1,000 / 5,000-file wall-clock/memory scale benchmarks, see existing `scripts/run_scale_benchmarks.py` and `docs/research/evidence/PHASE10_PERFORMANCE_RESULTS.md`.)*

## 3. Ground-Truth Manifest Schema (Separated from Analyzer Output)

Every held-out or synthetic manifest stores:
- `name`: Fixture identifier
- `repo_dir`: Relative path to source files (or generator seed)
- `expected_architecture_edges`: `[{"source_file": "...", "target_file": "..."}]`
- `expected_api_endpoints`: `[{"http_method": "GET", "route_path": "..."}]`
- `expected_db_relationships`: `[{"source_table": "...", "target_table": "...", "is_declared": true|false}]`
- `expected_security_findings`: `[{"file_path": "...", "rule_id": "..."}]`
- `copilot_queries`: Controlled prompt list for RQ3 grounding evaluation

## 4. Planned Held-Out Open-Source Evaluation (Stage 11B.6)

- Select 3–5 small/medium permissive-licensed (`MIT`/`Apache-2.0`) public GitHub repositories in Python, TypeScript, and JavaScript (pinned to immutable commit SHAs).
- Independently annotate a bounded subset of routes, internal import edges, declared foreign keys, and 5 structured Q&A prompts per repository *before* running CODEMIND AI.
- Never include private repositories, credentials, or personal data.
