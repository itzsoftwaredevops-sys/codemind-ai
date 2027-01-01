# Stage 11B.9 — Security, Privacy & Research Governance Review

- **Date:** `2027-01-01` · **Branch:** `feat/stage-11b9-reliability-consolidation`
- **Budget:** `₦0` · **External LLM / SMTP / Cloud Calls:** `0`

---

## 1. Dependency Audits

- **JavaScript (`pnpm v12.31.0`, `pnpm install --frozen-lockfile` passed):**
  - `pnpm audit --prod --json`: exit **`0`**, **`0/0/0/0/0`**.
  - `pnpm audit --json` (full incl. dev): exit **`0`**, **`0/0/0/0/0`**.
- **Python (`KI-013` Live Read-Only Reassessment — `2027-01-01`):**
  - `orjson==3.13.0`: `pypi_latest = 3.13.0` (`8` OSV entries: `GHSA-8w9h-qcf8-jg86`, `GHSA-gxwc-9pfr-x84p`, `GHSA-x24x-6cph-g679`, `GHSA-xx49-6mph-j9xm`, `PYSEC-2026-4403`–`4406`). Still no PyPI patch `> 3.13.0`.
  - `pillow==13.0.0`: `pypi_latest = 13.0.0` (`1` OSV entry: `GHSA-rr9w-vmjp-9cg9`). Still no PyPI patch `> 13.0.0`.
  - **Disposition Governance:** Original owner **Option 1 — Temporary Monitored Risk Acceptance** (`docs/security/KI_013_RISK_DISPOSITION.md`, recorded `2026-12-31`) expires **`2027-01-30`**. **NOT auto-renewed.** Both packages remain **OPEN / NOT RESOLVED** with `tests/unit/test_dependency_safety_controls.py` active (`3/3` passed).

## 2. Publication Range Hygiene & Licensing Audit

- **Secret/Credential Regex Scan** (`AKIA`, `AIza`, `sk-`, `ghp_`, PEM private keys across `packages/ai-core/src/ai_core`, `scripts`, `docs/research`, `tests/unit/test_stage11b9_copilot_b4.py`, `tests/benchmarks/stage_11b9_untouched`): **`[]` (`0` hits)**.
- **Excluded / Absent:** `.env` files, local SQLite databases, uploads, tokens, unredacted logs, external API keys, temporary `scratch/` files.
- **Third-Party Licensing & Provenance:** All `8/8` `UNTOUCHED_HELD_OUT_S9` repos are **first-party synthetic fixtures** (`0` redistributed unlicensed third-party code). Historical MIT subsets (`lukeed/clsx` @ `925494cf`, `vercel/ms` @ `4ff48cec`) retain their original license files; `real-public-backend-1` (`license: null`) remains unannotated and unredistributed.
- **Deployment Isolation:** `.github/workflows/deploy-gcp-staging.yml` uses **`on: workflow_dispatch`** exclusively — zero push/PR triggers.
