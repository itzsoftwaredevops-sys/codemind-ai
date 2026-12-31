# Stage 11B.3.1 — Definitive Dependency Security & Audit Completeness Review

- **Date:** 2026-12-31
- **Workstreams:** `B` (JS dev-only remediation), `C` (Python reassessment), `D` (Complete `108/108` audit reconciliation)
- **Expenditure / Global Mutations:** **₦0** / None (global `pnpm` & Python untouched)

## 1. JavaScript Dependency Remediation (All 7 Dev-Only Advisories Cleared)

Applied narrowly scoped, version-bounded overrides in [`pnpm-workspace.yaml`](../../pnpm-workspace.yaml) (preserving `minimatch@3.1.5` and avoiding any major-version bump on `js-yaml` or Next.js):

```yaml
overrides:
  postcss: ">=8.5.23"
  "minimatch@^11.0.0": ">=11.0.25"
  "@isaacs/nonrecursive-glob-match@^1.1.0": ">=1.1.11"
  "js-yaml@^4.0.0": ">=4.3.3 <5.0.0"
```

| Package | Previous Version | New Version | Resolved Advisories | Scope |
| :--- | :---: | :---: | :--- | :--- |
| `minimatch` (`11.x` only) | `11.0.10` | **`11.0.31`** | `GHSA-p9q2-3w37-w9wr` (mod), `GHSA-49wm-jrhm-7jr8` (low), `GHSA-2mvf-44v5-7m6v` (low), `GHSA-69rp-mmxg-f33g` (mod), `GHSA-x3pc-7mcg-p4r2` (mod) | `dev: true` (`apps__web>eslint-config-next`) |
| `@isaacs/nonrecursive-glob-match` | `1.1.0` | **`1.1.14`** | `GHSA-69rp-mmxg-f33g` (mod) | `dev: true` (`apps__web>eslint-config-next`) |
| `js-yaml` (`4.x` only) | `4.3.2` | **`4.3.3`** | `GHSA-2xrw-5p2q-h55j` (high) | `dev: true` (`apps__web>@eslint/eslintrc`) |
| `minimatch` (`3.x` untouched) | `3.1.5` | `3.1.5` | None | Unchanged |

### JS Audit Results (Under Repo-Pinned `pnpm 12.31.0`)

| Scope | `info` | `low` | `moderate` | `high` | `critical` | Packages | Exit |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Production (`pnpm audit --prod --json`) | `0` | `0` | `0` | `0` | **`0`** | `98` | **`0`** |
| Full incl. dev (`pnpm audit --json`) | `0` | `0` | `0` | `0` | **`0`** | `449` | **`0`** |

- `pnpm install --frozen-lockfile`: exit **`0`** (`271 ms`, `Lockfile passes supply-chain policies`).
- Deprecation note emitted by `pnpm 12.31.0`: `eslint@9.39.5` is deprecated (informational only; ESLint major migration belongs to a future Next.js 16 upgrade).

## 2. Python Complete Audit Reconciliation (`108/108` Non-Editable Packages Accounted)

Executed inside isolated temporary venv `%TEMP%\codemind_audit_11b31` (`pip-audit 2.10.1`, deleted immediately afterward; disk free reclaimed to `2,356,158,464` bytes / `2.19 GiB`).

| Accounting Category | Count | Details |
| :--- | :---: | :--- |
| Total installed distributions in `.venv` (`pip list`) | `109` | Includes `1` editable workspace distribution |
| Explicit exclusions (editable internal packages) | `1` | `codemind-ai-core==0.1.0` *(4 other workspace packages loaded via `pyproject.toml` `pythonpath`, not installed as distributions)* |
| Non-editable PyPI packages submitted | **`108`** | `24` direct runtime + `8` dev QA + `76` transitive |
| Evaluated by `pip-audit 2.10.1` (`--no-deps` AND default) | `107` | `0` direct runtime vulns, `0` dev QA vulns, `9` transitive entries (`5` distinct CVEs) |
| Independently evaluated via OSV PyPI API | **`1`** | `packaging==26.4` -> **`{}` (`0` advisories)** |
| **Total Non-Editable Evaluated** | **`108 / 108`** | **`0` unresolved packages** |
| Audit-only venv dependencies | Isolated | Removed when `%TEMP%\codemind_audit_11b31` was deleted |

### Demonstrated Cause of `packaging==26.4` Omission in `pip-audit 2.10.1`
- Both `pip-audit -r <reqs> --no-deps` and default `pip-audit -r <reqs>` returned exactly `107` items with `MISSING=['packaging']` and zero `skip_reason`.
- Empirical check confirmed the isolated audit venv itself contained `packaging==26.4` (`audit_venv_packaging==26.4`). Thus the omission occurred inside `pip-audit 2.10.1`'s internal requirement/self-dependency handling rather than input filtering.
- Direct authoritative query `POST https://api.osv.dev/v1/query` with `{"package": {"name": "packaging", "ecosystem": "PyPI"}, "version": "26.4"}` returned **`{}` (`0` known advisories)**.

## 3. Definitive Residual Dependency Finding Register

| Identifier | Severity | Affected Package | Classification | Remediation Status | Verified Mitigation | Remaining Exposure | Proposed Owner Action | Retest Procedure |
| :--- | :---: | :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| `PYSEC-2026-4403` (`CVE-2026-111182`) | Medium-Low | `orjson==3.13.0` | Transitive (`langgraph-checkpoint`/`langsmith`) | **NO PYPI FIX — OPTION 1 ACCEPTED (EXPIRES 2027-01-30)** | Zero direct imports (`test_dependency_safety_controls.py`); FastAPI uses `JSONResponse` | Indirect LangGraph JSON state only | Monitor `orjson > 3.13.0`; see `KI_013_RISK_DISPOSITION.md` (NOT resolved) | Isolated `pip-audit --no-deps` by `2027-01-30` |
| `PYSEC-2026-4404` (`CVE-2026-111186`) | Medium-Low | `orjson==3.13.0` | Transitive | **NO PYPI FIX — OPTION 1 ACCEPTED (EXPIRES 2027-01-30)** | Same as above | Same as above | Same as above | Same as above |
| `PYSEC-2026-4405` (`CVE-2026-111189`) | Low | `orjson==3.13.0` | Transitive | **NO PYPI FIX — OPTION 1 ACCEPTED (EXPIRES 2027-01-30)** | Never passes `memoryview` to `orjson` | Minimal | Same as above | Same as above |
| `PYSEC-2026-4406` (`CVE-2026-120506`) | Medium-Low | `orjson==3.13.0` | Transitive | **NO PYPI FIX (git `506b3fa4` only) — OPTION 1 ACCEPTED (EXPIRES 2027-01-30)** | Zero direct imports; Pydantic v2 validation | Indirect LangGraph serialization only | Same as above | Same as above |
| `CVE-2026-137940` (`GHSA-rr9w-vmjp-9cg9`) | Low | `pillow==13.0.0` | Transitive (`fpdf2`) | **FIX `13.1.0` NOT YET ON PYPI — OPTION 1 ACCEPTED (EXPIRES 2027-01-30)** | Never loads `PIL.ImageMath` or decodes untrusted TIFFs (`test_dependency_safety_controls.py`) | Minimal (text/table PDFs only) | Upgrade `pillow>=13.1.0` once published on PyPI; see `KI_013_RISK_DISPOSITION.md` | `pip-audit --no-deps` + PDF tests |
| `eslint@9.39.5` (deprecation notice) | Info | `eslint` | Direct devDependency | Monitored | Non-security deprecation logged by `pnpm 12.31.0` | Dev tooling only | Plan upgrade with future Next.js 16 migration | `pnpm audit deprecations` |
