# Dependency Intelligence Expansion Report (Stage 11B.11 Phase E)

- **Date:** `2027-01-02`
- **Modified Modules:**
  - [`packages/analysis-core/src/analysis_core/ingestion/indexer.py`](../../packages/analysis-core/src/analysis_core/ingestion/indexer.py)
  - [`packages/analysis-core/src/analysis_core/static_analysis/dependency_analyzer.py`](../../packages/analysis-core/src/analysis_core/static_analysis/dependency_analyzer.py)
- **Trigger Defect:** In Stage 11B.10, `gothinkster/flask-realworld-example-app@4b95fb2227` returned **`0` declared dependencies** because its root `requirements.txt` contains only `-r requirements/prod.txt` and `Pipfile`/`Pipfile.lock`/`requirements/*.txt` were not indexed or parsed.

## 1. Supported Formats & Static Parsing Rules

All parsing uses Python standard library (`tomllib`, `json`, `re`) — **never** executing `setup.py`, build hooks, or installing packages.

| Format | Indexed | Categories Extracted | Resolved Version Rule |
|---|---|---|---|
| `package.json` | Yes | `DIRECT`/`RUNTIME`, `DEV`/`DEV` | `None` (ranges never inferred) |
| `requirements.txt`, `requirements*.txt`, `requirements/*.txt` | Yes | `DIRECT`/`RUNTIME`, `DEV`/`DEV` (filename hint) | Only exact `==X.Y.Z` without wildcards |
| `Pipfile` | Yes | `[packages]` -> `DIRECT`/`RUNTIME`; `[dev-packages]` -> `DEV`/`DEV` | Only exact `==X.Y.Z` |
| `Pipfile.lock` | Yes | `default` / `develop` (lockfile-only -> `TRANSITIVE`, `is_direct=False`) | Exact pinned `==X.Y.Z` |
| `pyproject.toml` (PEP 621) | Yes | `[project].dependencies`, `[project.optional-dependencies]` (`DEV` / `EXTRAS`) | Only exact `==X.Y.Z` |
| `pyproject.toml` (Poetry) | Yes | `[tool.poetry.dependencies]` (skips `python`), `dev-dependencies`, `group.*.dependencies`, `optional=true` | Only exact `==X.Y.Z` |
| `poetry.lock` | Yes | `[[package]]` (lockfile-only -> `TRANSITIVE`, `is_direct=False`) | Exact `version` field |
| `uv.lock` | Yes (with explicit limitation note) | `[[package]]` (skips `virtual`/`editable` workspace roots) | Exact `version` field |

## 2. Preserved Provenance & Deduplication

`DeclaredDependency` preserves its original 6 fields in exact positional order for ORM/worker compatibility (`apps/worker/src/codemind_worker/ingestion_pipeline.py`) and appends:
- `canonical_name` (PEP 503 normalized `[-_.]+ -> -` lowercase for PyPI; lowercase for npm)
- `resolved_version` (`None` unless lockfile-pinned or exact `==X.Y.Z`)
- `category` (`RUNTIME`, `DEV`, `OPTIONAL`, `EXTRAS`, `TRANSITIVE`)
- `is_direct` (`True` for manifest declarations, `False` for lockfile-only entries)
- `source_manifests` (tuple preserving every contributing manifest/lockfile path)

Within `(scope_dir, ecosystem, canonical_name)`, manifest declarations take priority over lockfile-only entries while merging the lockfile's exact `resolved_version` and preserving all `source_manifests` — eliminating double-counting without losing provenance.

## 3. Documented Limitations

- `-r` / `-c` recursive include directives in `requirements.txt` are recorded in `DependencyAnalysisResult.parsing_limitations` rather than blindly resolved (child `requirements/*.txt` files are indexed independently in the same scope).
- VCS/path/HTTP dependencies (`git+`, `http://`, `path = ...`, `file = ...`) are skipped and recorded in `parsing_limitations`.
- `uv.lock` is parsed statically for pinned versions; conditional environment markers and workspace editable sources are flagged in `parsing_limitations`.
- `setup.py` and dynamic `setup.cfg` execution are intentionally **not** performed for security (zero untrusted code execution).
- Existing `npm` and `PyPI` ecosystem taxonomy is preserved unchanged.

## 4. Diagnostic Verification (`flask-realworld-example-app`)

- **Before (Stage 11B.10 `B4`):** `0` declared dependencies.
- **After (Stage 11B.11 Phase E):** **`45` deduplicated dependencies** (`DIRECT=16`, `DEV=4`, `OPTIONAL=0`, `TRANSITIVE=25`, `2` explicit limitation notes for `-r` include / VCS entry).
- **Regression Unit Tests:** `tests/unit/test_stage11b11_dependency_intelligence.py` (`4/4` passed covering `Pipfile`, `Pipfile.lock`, Poetry groups/optional, `poetry.lock`, PEP 621/extras, `requirements/*.txt`, `uv.lock`, malformed JSON/TOML, multiple manifests, and `npm` taxonomy).
