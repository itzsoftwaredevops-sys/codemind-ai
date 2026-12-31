# KI-013 — Transitive Python Dependency Security Risk Disposition

- **Date Assessed:** 2026-12-31
- **Workstream:** Stage 11B.3.1 — Workstream C
- **Status:** **OPEN — TEMPORARILY ACCEPTED (OPTION 1 — MONITORED, NOT RESOLVED)** *(no patched PyPI wheels published as of 2026-12-31; temporary risk acceptance expires **2027-01-30** unless explicitly renewed or resolved sooner)*

> **Governance Rule:** Transitive advisories are **not** marked resolved merely because they are indirect or temporarily accepted. All findings remain actively monitored and unsuppressed.

## 1. Live Upstream Release Check (2026-12-31)

| Package | Installed | Latest on PyPI | Official Upstream Fix Published? | Dependency Path |
| :--- | :---: | :---: | :---: | :--- |
| `orjson` | `3.13.0` | `3.13.0` | **NO** (`2.0.10..3.13.0` affected; `PYSEC-2026-4406` references upstream git commit `506b3fa44aee9c6e2eb09255270a7d40a5fd5e45`, no PyPI release `> 3.13.0` published) | Transitive via `langgraph-checkpoint` (`4.3.2`, latest `4.4.2`) / `langsmith` (`0.16.6`, latest `0.18.4`) |
| `pillow` | `13.0.0` | `13.0.0` | **NO** (advisory references `>=13.1.0`; `13.1.0` not yet on PyPI) | Transitive via `fpdf2` (`2.9.0`, latest `2.9.0`) |

## 2. Individual Advisory Dispositions

### A. `orjson==3.13.0` (4 Distinct CVEs)

| Advisory | Aliases | Defect Summary | Application Exposure | Compensating Controls | Residual Risk |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `PYSEC-2026-4403` | `CVE-2026-111182`, `GHSA-8w9h-qcf8-jg86` | `orjson.loads()` 64-bit hash key-cache collision reuse without string comparison | **Low** — Not imported directly anywhere in `apps/` or `packages/` | FastAPI uses stdlib `JSONResponse`; LangGraph receives bounded internal state objects only | **Medium-Low** |
| `PYSEC-2026-4404` | `CVE-2026-111186`, `GHSA-gxwc-9pfr-x84p` | `orjson.dumps()` compact list/tuple heap buffer overflow | **Low** — API responses serialize via stdlib JSON | No direct `orjson.dumps()` calls; inputs strictly validated by Pydantic v2 | **Medium-Low** |
| `PYSEC-2026-4405` | `CVE-2026-111189`, `GHSA-xx49-6mph-j9xm` | `orjson.loads()` released `memoryview` read | **Very Low** — Codebase never passes `memoryview` to `orjson` | Zero direct `orjson` imports verified by AST test | **Low** |
| `PYSEC-2026-4406` | `CVE-2026-120506`, `GHSA-x24x-6cph-g679` | `orjson.dumps()` nested-array compact serialization buffer overrun | **Low** — Not invoked for HTTP/API responses | Standard `JSONResponse` enforced; Pydantic schemas bound payloads | **Medium-Low** |

- **Why not removed blindly:** `orjson` is pulled transitively by `langgraph-checkpoint` / `langsmith` required for the Phase 6 LangGraph Copilot workflow (`run_copilot_agent`). Removing it would break LangGraph runtime imports without first replacing LangGraph or pinning a future upstream patch.
- **Replacement options:** Wait for upstream `orjson > 3.13.0` (or `langgraph-checkpoint` dropping `orjson`), evaluate a maintained vendor backport only if security policy mandates, or keep strictly isolated from untrusted raw JSON parsing (current state).

### B. `pillow==13.0.0` (1 Distinct CVE)

| Advisory | Aliases | Defect Summary | Application Exposure | Compensating Controls | Residual Risk |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `CVE-2026-137940` | `GHSA-rr9w-vmjp-9cg9` | `PIL.ImageMath` `DIV_I` / `MOD_I` `INT32_MIN / -1` hardware divide crash (SIGFPE) on crafted mode-`I` TIFF | **Very Low** — `apps/` and `packages/` never import `PIL`/`ImageMath` and never decode user-uploaded TIFF files | `render_assessment_pdf_bytes` emits text/table PDFs purely from structured analysis data; `PIL.ImageMath` is never loaded (`test_dependency_safety_controls.py`) | **Low** |

- **Why not removed blindly:** `pillow` is an explicit dependency of `fpdf2==2.9.0`, used to generate 13-section engineering assessment PDFs.
- **Planned upgrade path:** Immediately upgrade `pillow>=13.1.0` once `13.1.0` is published on PyPI (and verify `fpdf2` compatibility + PDF unit tests).

## 3. Defensive Regression Evidence

Added [`tests/unit/test_dependency_safety_controls.py`](../../tests/unit/test_dependency_safety_controls.py):
1. `test_no_direct_orjson_or_pil_imports_in_first_party_code`: AST scan over all `.py` files in `apps/` and `packages/` asserts `0` direct imports of `orjson`, `PIL`, or `ImageMath`.
2. `test_fastapi_default_response_class_is_stdlib_json`: Asserts FastAPI's `default_response_class` is stdlib `JSONResponse`, not `ORJSONResponse`.
3. `test_pdf_generator_emits_valid_pdf_without_loading_imagemath`: Asserts `render_assessment_pdf_bytes` generates valid `%PDF-` bytes while `"PIL.ImageMath" not in sys.modules`.

## 4. Official Owner Risk Disposition

- **Decision:** **OPTION 1 — TEMPORARY MONITORED RISK ACCEPTANCE**
- **Owner:** Abdulganiyyu Mustapha Muhammad
- **Project:** CODEMIND AI
- **Decision Date:** `2026-12-31`
- **Expiry Date (30 Days):** `2027-01-30` *(expires automatically after 30 days unless explicitly renewed or the affected issues are resolved sooner)*
- **Authorized Scope:** Academic submission, local development, and controlled private-beta preparation.
- **Explicit Exclusions:** This acceptance **does not** authorize public production deployment, unrestricted public onboarding, or removal of any security controls.

### Mandatory Conditions

1. Keep `tests/unit/test_dependency_safety_controls.py` active.
2. Continue monitoring upstream security advisories (`orjson`, `pillow`, `langgraph-checkpoint`, `langsmith`, `fpdf2`).
3. Reassess the affected transitive dependency paths.
4. Verify whether patched PyPI versions are now available on each reassessment.
5. Re-audit within 30 days (by `2027-01-30`) or sooner upon upstream fixes.
6. Require reassessment if affected functionality changes (e.g., direct `orjson` usage, `ORJSONResponse`, `PIL`/`ImageMath`, or untrusted image decoding).
7. Require a fresh dependency audit before public launch.
8. Do **not** classify accepted vulnerabilities as resolved.
9. Do **not** suppress vulnerability findings in audits or CI.
10. Preserve `KI-013` as an actively monitored issue.

### Owner Risk-Decision Checklist

- [x] **Option 1 (SELECTED 2026-12-31 — Expires 2027-01-30):** Accept temporary monitored residual risk for `KI-013` strictly for academic submission, local development, and controlled private-beta preparation until `pillow>=13.1.0` and patched `orjson` publish on PyPI, subject to all 10 mandatory conditions above.
- [ ] **Option 2 (Strict Zero-CVE Gate):** Hold public production launch until `pillow>=13.1.0` is published AND `orjson` is patched upstream or replaced in the LangGraph dependency tree.
- **Retest Procedure:** Re-run isolated `pip-audit --no-deps` against a fresh sanitized package inventory (see `docs/audit/STAGE_11B_3_1_DEPENDENCY_REVIEW.md`) after `pillow>=13.1.0` or patched `orjson` releases on PyPI, and no later than `2027-01-30`.
