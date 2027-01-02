# PEP 735 Dependency Groups Intelligence Report (Stage 11B.11.1 Phase G)

- **Date:** `2027-01-02`
- **Specification Reference:** PEP 735 — *Dependency Groups in `pyproject.toml`* (`https://peps.python.org/pep-0735/`)
- **Modified File:** [`packages/analysis-core/src/analysis_core/static_analysis/dependency_analyzer.py`](../../packages/analysis-core/src/analysis_core/static_analysis/dependency_analyzer.py)
- **Trigger Gap:** Stage 11B.11 observed that modern Python repos (`pallets/itsdangerous`, `pallets-eco/flask-sqlalchemy`, `fastapi/asyncer`) declare `dev`, `tests`, `docs`, and `typing` tools under PEP 735 `[dependency-groups]`.

## Implemented Behavior

- Parses `[dependency-groups]` in `pyproject.toml` strictly via stdlib `tomllib` (zero installs, zero code execution).
- Applies PEP 503 normalization (`[-_.]+ -> -` lowercase) to group names while preserving original group names in `DeclaredDependency.dependency_group`.
- Recursively resolves `{include-group = "..."}` tables with:
  - Cycle detection (logs exact cycle in `parsing_limitations`, never recurses infinitely).
  - Missing-group detection (logs missing target in `parsing_limitations`).
  - Provenance notation (`outer<-inner`) when included transitively from another group.
- Supports package extras (`pkg[extra]`), environment markers (stripped from version constraint cleanly), and exact/range version specs (never infers resolved version from ranges).
- Logs conflicting constraints across groups, invalid entry types, unsupported dict keys, and malformed TOML in `parsing_limitations`.
- **Production Safety Invariant:** PEP 735 groups are classified as `DEV` (`dev`, `test`/`tests`, `lint`, `typing`, `docs`, `build`, `gha`, `pre-commit`, `ci`, `github-actions`) or `OPTIONAL` (`DEPENDENCY_GROUP`) — **never** automatically promoted to `DIRECT`/`RUNTIME` production dependencies.
- Backward-compatible with PEP 621, `Pipfile`, `Pipfile.lock`, Poetry groups, `poetry.lock`, `uv.lock`, `requirements*.txt`/`requirements/*.txt`, and `npm`/`package.json`.

