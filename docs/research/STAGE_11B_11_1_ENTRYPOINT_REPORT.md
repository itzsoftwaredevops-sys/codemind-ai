# Stage 11B.11.1 — Python Library Entry-Point Intelligence Report (Phase F)

- **Date:** `2027-01-02`
- **Modified File:** [`packages/analysis-core/src/analysis_core/static_analysis/entrypoint_analyzer.py`](../../packages/analysis-core/src/analysis_core/static_analysis/entrypoint_analyzer.py)
- **Trigger Gap:** Stage 11B.11 observed that Python libraries using `pyproject.toml`, `setup.cfg`, literal `setup.py`, PEP 420 namespace layouts, or `scripts/` utilities lacked fine-grained static entry-point classification.

## 1. Refined Taxonomy (Backward-Compatible)

All legacy Stage 11B.11 constants remain preserved verbatim:
- `CONFIRMED_APP`
- `PROBABLE_APP`
- `LIBRARY_EXPORT`
- `CLI_ENTRYPOINT`
- `TEST_ENTRYPOINT`
- `EXAMPLE_ENTRYPOINT`
- `UNKNOWN_ENTRYPOINT`

Added refined classifications (included on `EntrypointCandidate` alongside `start_line`, `end_line`, and `rationale` provenance):
- `APPLICATION_ENTRYPOINT`
- `FRAMEWORK_INITIALIZER`
- `PACKAGE_INITIALIZER`
- `DEVELOPMENT_SCRIPT` (priority `8`, strictly below `LIBRARY_EXPORT` priority `3` and `PACKAGE_INITIALIZER` priority `5`)

## 2. Static Parsing Coverage (Zero Target Execution)

- **`pyproject.toml` (via stdlib `tomllib`):** reads `[project].name`, `[project.scripts]`, `[project.gui-scripts]`, `[project.entry-points]`, `[tool.setuptools.packages.find].where`, `[tool.hatch.build.targets.wheel].packages`, `[tool.flit.module].name`, and `[tool.poetry]` (`name`, `scripts`, `packages`).
- **`setup.cfg` (via stdlib `configparser`):** static inspection of `[metadata]`, package discovery, and console/gui entry points.
- **`setup.py` (via stdlib `ast.parse` literal extraction ONLY):** never imports or executes target code.
- **Package & Namespace Layouts:** `__init__.py` modules exporting `__all__` or re-exports are classified as `LIBRARY_EXPORT`; PEP 420 namespace package modules under `src/<pkg>/*.py` are registered only when `rel not in best` so explicit CLI targets retain `CLI_ENTRYPOINT` precedence.
- **Development Script Deprioritization:** `copilot_agent.py` `_select_representative_metadata_files` deprioritizes `DEVELOPMENT_SCRIPT` files (`scripts/`, `tools/`, `hack/`, `dev/`, `benchmarks/`) unless the prompt explicitly asks for `"script"`.

## 3. Verification Status

- Unit coverage: [`tests/unit/test_stage11b11_1_python_entrypoints.py`](../../tests/unit/test_stage11b11_1_python_entrypoints.py) (`3` tests covering `pyproject.toml`, `setup.cfg`, literal `setup.py`, PEP 420 namespace precedence, and `DEVELOPMENT_SCRIPT` priority).
- Evaluated on fresh independent repositories in Phase I (`STAGE_11B_11_1_EVALUATION_RESULTS.md`).
- Limitation: Dynamic entry-point registration generated at build/runtime (e.g., computed `setup.py` expressions, dynamic `importlib.metadata` plugins) is intentionally not executed or guessed.
