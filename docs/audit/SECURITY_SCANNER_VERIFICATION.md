# CODEMIND AI — Security Scanner Verification Report (Workstream 10.4)

**Audit Date:** 2026-12-03  
**Evaluated Components:**
- `packages/analysis-core/src/analysis_core/security/custom_rules.py` (`CUSTOM_RULE`)
- `packages/analysis-core/src/analysis_core/security/semgrep_adapter.py` (`SemgrepScannerAdapter`)
- `packages/analysis-core/src/analysis_core/security/osv_adapter.py` (`OsvScannerAdapter`)
- `packages/analysis-core/src/analysis_core/security/redaction.py` (`redact_sensitive_snippet`)
- `infrastructure/docker/worker.Dockerfile` & `scripts/verify_live_scanners.py`

---

## 1. Local Verified Scanner Invariants (Executed on Windows Host)

| Verification Dimension | Result | Observed Evidence |
| :--- | :---: | :--- |
| **Subprocess Isolation (`shell=False`, `timeout`)** | `VERIFIED` | Inspected `SemgrepScannerAdapter.scan` (`semgrep_adapter.py#L148`) and `OsvScannerAdapter.scan` (`osv_adapter.py#L151`): strictly invoke `subprocess.run(..., shell=False, timeout=...)` without shell expansion |
| **Missing Binary Degradation (`TOOL_UNAVAILABLE`)** | `VERIFIED` | When `binary_path` is unset (`shutil.which` returns `None`), both adapters emit `ScannerCoverageStatus(available=False, status="TOOL_UNAVAILABLE")` — failures and missing tools never present as clean zero-finding scans (`test_phase4_security_debt.py`) |
| **JSON Normalization & Severity Mapping** | `VERIFIED` | `parse_semgrep_json` and `parse_osv_json` normalize file paths, line ranges, severities (`CRITICAL`/`HIGH`/`MEDIUM`/`LOW`/`INFORMATIONAL`), fingerprints, and malformed JSON resilience (`test_phase4_security_debt.py`) |
| **Secret Redaction Before DB Persistence** | `VERIFIED` | `redact_sensitive_snippet` masks embedded tokens (`OPENAI_API_KEY`, JWT/secret literals); verified in `test_phase4_security_api.py` and real browser Playwright Test `B-F` |
| **`CUSTOM_RULE` AST & Pattern Detection** | `VERIFIED` | Positive detection of hardcoded secrets, Python `shell=True`, JS `eval()` with zero false positives on negative controls (`shell=False`, clean TS) in `run_benchmarks.py` (`F1 = 1.0000` across `3` seeded targets) |

---

## 2. Linux Container & Binary Verification Harness (Configured for CI)

Because native `semgrep` and `osv-scanner` binaries and Docker Desktop are absent on the local Windows evaluation host (`KI-005`), container binary installation and live Linux verification are implemented and wired for execution on GitHub Actions `ubuntu-latest`:

- **Worker Container Installation (`infrastructure/docker/worker.Dockerfile`):**
  - Installs `semgrep` via pip (`SEMGREP_SEND_METRICS=off`).
  - Installs pinned `google/osv-scanner` `v2.7.1` (`osv-scanner_linux_amd64` / `arm64`).
  - Verifies `semgrep --version` and `osv-scanner --version` during container image build and runs under non-root user `codemind`.
- **Automated Live Control Runner (`scripts/verify_live_scanners.py` & `.github/workflows/ci-infra-and-scanners.yml`):**
  - Creates a temporary vulnerable fixture (`subprocess.run(..., shell=True)`, hardcoded token, vulnerable `requests==2.19.0`) and a clean negative-control fixture (`subprocess.run([...], shell=False)`).
  - Executes real `SemgrepScannerAdapter` (using local deterministic rule YAML), real `OsvScannerAdapter`, `scan_custom_security_rules`, and explicit missing-binary `TOOL_UNAVAILABLE` assertions inside the built `codemind-worker:ci` Docker container.

> **Disclosure:** Live Linux Docker container output will be recorded in `CODEMIND_TEST_REPORT.md` only after the `.github/workflows/ci-infra-and-scanners.yml` run finishes on GitHub Actions.
