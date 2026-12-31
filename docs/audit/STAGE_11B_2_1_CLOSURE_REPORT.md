# Stage 11B.2.1 — Local Candidate Preservation, Toolchain Security Audit & Release Preparation

- **Date:** 2026-12-31
- **Branch:** `feat/codemind-ui-functional-parity`
- **Original `main` Baseline:** `ec774bd972d32f1da3b472964636da5828e69eaa`
- **Stage 11B.2 Initial Baseline (`HEAD` & Remote):** `53e51b607c16ebe5fa37ea2acdee053adf141e16` (tree `eb38889197af177d97d4ce7af896ab810abc6a66`)
- **Verified Implementation Baseline (Commit 8):** `fc796e6c4058af3b8945a092ee312d386ae4e0dc` (tree `7ad3ff62f020cf23381b670c3c8081d918156898`)
- **Historical Manifest:** `docs/ux/CANDIDATE_MANIFEST.md` (**preserved unmodified**)
- **Expenditure / Remote Operations:** **₦0** / **None** *(This documentation commit records evidence over Commit 8 without circular self-SHA references; the final documentation commit SHA and tree SHA are reported separately in the closure response.)*

## 1. Preserved Implementation Commits (`53e51b6..fc796e6`)

| # | SHA | Message | Notes |
| :---: | :--- | :--- | :--- |
| 1 | `d8982f6a98a62b7a29ff350e63366b3baa8aca0e` | `fix(deps): remediate validated dependency issues` | `zod` `3.25.76 -> 4.6.7`, 12 `z.record` migrations, `test_shared_zod_schemas.mjs` |
| 2 | `34538ef2d9453116c5906e031fc616ec815a88ec` | `fix(build): harden portable production packaging` | `outputFileTracingRoot`, `package_web_portable.mjs`, `verify_portable_web.mjs` |
| 3 | `ce8ef4e225f66504b02af3c12548b09a4e0efe6c` | `feat(auth): implement configurable email delivery and isolated local verification` | `EMAIL_*`/`SMTP_*`, `email_service.py`, `email_templates.py`, `/forgot-password`, `test_email_workflows.py` |
| 4 | `a3eb0f823dc60ad8fa4533fd1288208610d89686` | `fix(ui): refine database diagrams and brand rendering` | Ordered before `perf(web)` so `BrandImage` exists before `page.tsx` imports it |
| 5 | `42e84870af63093daa297dfa9cec612b20d98d3f` | `perf(web): stabilize layout and cinematic rendering` | Hero/trace height & single-row bar CLS fix, `benchmark_web_vitals.mjs` |
| 6 | `8258e30f9fc7d00dcdf9cc64c57d7b3edba2c849` | `chore(quality): resolve supported deprecations` | `alembic.ini` `path_separator = os`, Starlette `422`, zero `DEP0190` |
| 7 | `c6c50eb296ee7bc393e82a57439ce3069c7fa8f9` | `test(docs): record regression and remediation evidence` | Tree `d8002e027793571826060430ba947cc0a21e02f5` (`43` Stage 11B.2 files reconciled cleanly) |
| 8 | `fc796e6c4058af3b8945a092ee312d386ae4e0dc` | `fix(toolchain): pin patched pnpm and reconcile reproducible workspace installs` | `packageManager: pnpm@12.31.0`, `README.md`, minimal `pnpm-lock.yaml` diff (`81`/`62`) |

### Original 43-File Reconciliation (Pre-Commit 1)
- Independently recomputed `42`-file aggregate SHA-256 = `c038a06cb2a41466585f367ebdcd06c16c24ab5f561c1087c5eb2b2bd09f16a8` (**exact match**).
- Independently recomputed `STAGE_11B_2_REMEDIATION_REPORT.md` SHA-256 = `b408f79da4168f4fe17a116da09e1d035242d8f94716bde5a8c28a08eaebb3c9` (**exact match**).
- Pre-commit secret & hygiene scan across all `43` files: `0` secret findings, `.env.example` placeholder-only, `apps/web/public/brand` and `docs/ux/CANDIDATE_MANIFEST.md` untouched.

## 2. Package Manager Security Remediation (`pnpm 12.8.1 -> 12.31.0`)

- **Advisory:** `GHSA-jg5c-8mvg-5wph` / `CVE-2026-145650` (`Critical`, CWE-22/CWE-73 — path traversal when `enable-global-virtual-store` is enabled on `pnpm >=12.0.0 <12.10.0`; fixed in `12.10.0`).
- **Selected Version:** **`pnpm@12.31.0`** (`latest-12` tag, `engines.node: ">=18"`, no subsequent published security advisories found).
- **Method:** Installed `pnpm@12.31.0` strictly into isolated `%TEMP%\codemind_pnpm_1231` (deleted after verification; global `pnpm` left untouched at `12.8.1`). Updated root `package.json` `packageManager`, `README.md`, and reconciled `pnpm-lock.yaml` (`81 insertions, 62 deletions` — strictly `packageManagerDependencies` / `@pnpm/exe.*`; zero application dependency churn). Both `.github/workflows/ci.yml` (`pnpm/action-setup@v4`) and `infrastructure/docker/web.Dockerfile` (`corepack enable`) read root `packageManager` automatically.
- **Repository Delegation Confirmed:** `pnpm --version` inside the repository natively delegates to **`12.31.0`**.
- **Frozen-Lockfile Verification:** `pnpm install --frozen-lockfile` -> `Lockfile passes supply-chain policies` (exit `0`, `651 ms`).

### JavaScript Dependency Audit Breakdown (Under `pnpm 12.31.0`)

| Audit Scope | `info` | `low` | `moderate` | `high` | `critical` | Total Packages | Exit |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Production (`pnpm audit --prod --json`) | `0` | `0` | `0` | `0` | **`0`** | `98` (`43` prod, `55` optional) | **`0`** |
| Full (`pnpm audit --json`) | `0` | `2` | `4` | `1` | `0` | `449` (`44` prod, `351` dev, `76` opt) | `1` |

| Category | Findings | Details |
| :--- | :---: | :--- |
| Runtime dependencies | **`0`** | Clean (`zod 4.6.7`, `GHSA-mrhx-c7xc-m3w5` cleared) |
| Package manager / toolchain | **`0`** | Clean (`pnpm 12.31.0`, `GHSA-jg5c-8mvg-5wph` cleared) |
| Optional dependencies | **`0`** | Clean |
| Development dependencies | **`7`** (`dev: true`) | All transitive under `apps__web>eslint-config-next` / `@eslint/eslintrc`: `minimatch@11.0.10` (`GHSA-p9q2-3w37-w9wr` moderate, `GHSA-49wm-jrhm-7jr8` low, `GHSA-2mvf-44v5-7m6v` low, `GHSA-69rp-mmxg-f33g` moderate, `GHSA-x3pc-7mcg-p4r2` moderate), `@isaacs/nonrecursive-glob-match@1.1.0` (`GHSA-69rp-mmxg-f33g` moderate), `js-yaml@4.3.2` (`GHSA-2xrw-5p2q-h55j` high, patched `>=4.3.3`) |

## 3. Isolated Python Dependency Audit (`pip-audit`)

- **Method:** Created temporary isolated venv `%TEMP%\codemind_pip_audit_venv`, installed `pip-audit` (`--no-cache-dir`), generated a sanitized `<name>==<version>` list of all non-editable PyPI packages from `.venv` (zero local paths/credentials), executed `pip-audit --format json`, and deleted the temp venv immediately afterward (disk reclaimed to `2.49 GiB` free).
- **Inventory:** `108` total non-editable (`24` direct runtime, `8` dev QA, `76` transitive) + `1` editable skipped (`codemind-ai-core==0.1.0`; other 4 workspace packages loaded via `pyproject.toml` `pythonpath`). `107` evaluated by `pip-audit`, `0` skipped by audit engine.
- **Direct Runtime Advisories:** **`0`**
- **Dev QA Advisories:** **`0`**
- **Transitive Advisories (`9` entries / `5` distinct CVEs across `2` packages, all `fix_versions: []` — tracked as `KI-013`):**

| Package | Version | Classification | Advisory / Aliases | Published Fix | Runtime Relevance & Recommended Action |
| :--- | :---: | :---: | :--- | :---: | :--- |
| `orjson` | `3.13.0` | Transitive (`langgraph-checkpoint`/`langsmith`) | `PYSEC-2026-4403` (`CVE-2026-111182`, `GHSA-8w9h-qcf8-jg86`) | None | Low/Medium — API does not use `ORJSONResponse` directly; monitor upstream `orjson`/`langsmith` |
| `orjson` | `3.13.0` | Transitive | `PYSEC-2026-4404` (`CVE-2026-111186`, `GHSA-gxwc-9pfr-x84p`) | None | Low/Medium — compact list/tuple `dumps()` buffer bug; monitor upstream |
| `orjson` | `3.13.0` | Transitive | `PYSEC-2026-4405` (`CVE-2026-111189`, `GHSA-xx49-6mph-j9xm`) | None | Low — released `memoryview` in `loads()`; not used by CODEMIND AI |
| `orjson` | `3.13.0` | Transitive | `PYSEC-2026-4406` (`CVE-2026-120506`, `GHSA-x24x-6cph-g679`) | None | Low/Medium — nested array `dumps()` buffer bug; monitor upstream |
| `pillow` | `13.0.0` | Transitive (`fpdf2`) | `CVE-2026-137940` (`GHSA-rr9w-vmjp-9cg9`) | None | Low — `ImageMath` `INT32_MIN / -1` SIGFPE on crafted mode-`I` TIFF; CODEMIND AI emits text/table PDFs only and never decodes untrusted TIFFs |

*(No automated dependency fixes were run.)*

## 4. Final 19-Point Verification Summary

| # | Check | Exit | Result & Proof Class |
| :---: | :--- | :---: | :--- |
| 1 | `scripts/verify_env.py` | `0` | `20` dirs, `29` files (`local`) |
| 2 | `ruff check .` | `0` | `All checks passed!` (`local`) |
| 3 | `mypy` (`apps/*`, `packages/*`) | `0` | `109` source files, zero errors (`local`) |
| 4 | `pytest tests -v` | `0` | `81 passed, 1 skipped, 17 warnings in 125.73s` (`local`; `1` skipped = live infra) |
| 5 | `node --test tests/unit/test_shared_zod_schemas.mjs` | `0` | `4/4 passed` (`local`) |
| 6 | `pnpm --version` | `0` | `12.31.0` via repo `packageManager` (`local`) |
| 7 | `pnpm install --frozen-lockfile` | `0` | Passed supply-chain policies in `651 ms` (`local`) |
| 8 | `pnpm audit --prod --json` | `0` | `0/0/0/0/0` (`local`) |
| 9 | `pnpm audit --json` | `1` | `7` dev-only ESLint transitive advisories (`local`) |
| 10 | Isolated `pip-audit` | `1` | `107` evaluated; `0` direct, `0` dev QA, `5` distinct unfixed transitive (`local` + PyPI OSV) |
| 11 | `pnpm run typecheck:web` | `0` | Strict `tsc --noEmit` across 3 packages (`local`) |
| 12 | `pnpm run lint:web` | `0` | `0` errors, `0` warnings (`local`) |
| 13 | `pnpm run build:web` | `0` | Next.js `15.5.29`, `37` routes (`local`) |
| 14 | Playwright E2E (`next start` prod build) | `0` | **`4 passed (1.3m)`** — `0` `8.3s`, `A` `11.3s`, `B-F` `26.5s`, `G` `15.9s` (`local`) |
| 15 | Restore default `pnpm run build:web` | `0` | Default `.next` restored cleanly (`local`) |
| 16 | `node scripts/verify_prod_smoke.mjs` | `0` | `PROD_SMOKE_OK`, zero `DEP0190` (`local`) |
| 17 | `node scripts/verify_responsive_ui.mjs` | `0` | `overflowCount: 0`, `pageErrorCount: 0`, `failedReqCount: 0`, `cls: 0.0012`, `lcpMs: 828` (`local`) |
| 18 | `node scripts/verify_portable_web.mjs` | `0` | `symlinkCount: 0`, `12/12` HTTP `200`, zero `DEP0190` (`local`) |
| 19 | `git diff --check` | `0` | Zero whitespace/conflict errors (`local`) |

- **Historical Linux CI Reference (Not Re-Run on Stage 11B.2.1):** GitHub Actions Run `47128551348` (`PostgreSQL 16 + pgvector`, `Redis 7`, Celery, `Semgrep 1.188.0`, `OSV-Scanner 2.7.1`).
- **Unverified Live External Integrations:** `EXT-1` (GCP/Firebase Blaze), `EXT-2` (external SMTP), `EXT-3` (live GitHub API/OAuth), `EXT-4` (live Gemini/Claude/OpenAI).

## 5. Functional Matrix Reconciliation

- [`docs/ux/FUNCTIONAL_MATRIX.md`](../ux/FUNCTIONAL_MATRIX.md): **`46` total rows** (`40 PASS`, `6 BLOCKED`, `0 FAIL`, `0 NOT RUN`).
- Preserved all `44` prior rows verbatim and added **`EXT-3`** (live GitHub API — `F04-b` is mocked) and **`EXT-4`** (live external LLM APIs — `F14-b` is mocked) explicitly as `BLOCKED`.

## 6. Canonical Git Blob Inventory (`53e51b6..fc796e6`)

- **Scope:** All `45` files changed between `53e51b607c16ebe5fa37ea2acdee053adf141e16` and Commit 8 (`fc796e6c4058af3b8945a092ee312d386ae4e0dc`). Excludes Commit 9 documentation updates (`CODEMIND_*`, `README.md` line 244, `FUNCTIONAL_MATRIX.md` `EXT-3`/`EXT-4`, and this report) to avoid circular SHA references.
- **Canonical Algorithm:** Sorted ascending by POSIX path; `"\n".join(f"{sha256}  {blob_bytes}  {rel_path}") + "\n"` UTF-8 hashed with SHA-256 over `git cat-file blob fc796e6:<path>`.
- **Aggregate SHA-256 (`45` blobs):** `806e82e87319badda08a311b8ec4fe6a9070e60c9d9dd43c094df93672bb7fde`

| Path | Status | Blob Bytes | Blob SHA-256 |
| :--- | :---: | :---: | :--- |
| `.env.example` | `M` | `2451` | `56b9598bf37041e5f2a0401072b34582fd82eadce3b054916b95068bbdf1c627` |
| `CODEMIND_ARCHITECTURE.md` | `M` | `7347` | `bb3d65be0e4644055ee7f4941a849acd57028c9d1dd795a88949073182d333df` |
| `CODEMIND_CHANGELOG.md` | `M` | `26151` | `d8ec336d379b6acb03ea2d68304ce27b31c856498d49576fbbd284254f36fdd1` |
| `CODEMIND_KNOWN_ISSUES.md` | `M` | `8671` | `68b2995795b92ebd258fd4a286d64827ce3c23ae669567bad098a88b38b0c085` |
| `CODEMIND_RESEARCH_LOG.md` | `M` | `7333` | `011bc156246234d5df8221fafd2eede54bb3261042483171a8e453ff95d568bc` |
| `CODEMIND_ROADMAP.md` | `M` | `12996` | `8ee8656f235801f9bcd22110f7a18388ef56b7a83ee3e74219a9c4f8ee05e539` |
| `CODEMIND_TEST_REPORT.md` | `M` | `17144` | `96c25d69b599b5e6454a836906e42ca39cce0cb3685f40a4146098b7bc9944d8` |
| `README.md` | `M` | `20880` | `6cadf1fdca8982be7a80b82f3af30713cef2ccdcfcb4463345a12e2dcb9f69d2` |
| `apps/api/alembic.ini` | `M` | `585` | `b22216ddc8b8659beed854f4e966dfde0bddf18a26094c8407ed0d2cb50cd4aa` |
| `apps/api/src/codemind_api/config.py` | `M` | `9941` | `6cd0c48cc0e5c729b093c13f08ee044665a49b5e118bd00df4740a47b02389c5` |
| `apps/api/src/codemind_api/core/exceptions.py` | `M` | `3217` | `f159f364dc31569adb9dda21744f52e5949ec4b631dca90fad33c0f81b11599d` |
| `apps/api/src/codemind_api/routers/auth.py` | `M` | `6126` | `5c76b3bd510f3e41249912b473e08217eb4d4a16658e82d890e019ead72b8990` |
| `apps/api/src/codemind_api/routers/workspaces.py` | `M` | `5164` | `227acec59bf7494e644097b39f1eebd2d0fc289a25dc0ef850e88827e366ee82` |
| `apps/api/src/codemind_api/services/ai_service.py` | `M` | `20450` | `862db19e82698a3d221fdea057ea688402f42906cf8798d8e2c6626e223c71ef` |
| `apps/api/src/codemind_api/services/auth_service.py` | `M` | `17372` | `f8a861adab2cc30a12eb34672663e0bde57ed2deb57a1bea8c7bdc7d3e0dc1d1` |
| `apps/api/src/codemind_api/services/email_service.py` | `A` | `12971` | `c7901a95c7ee41ce89f930a75086cbea416caa2fb39a049c37f1e5052d85911f` |
| `apps/api/src/codemind_api/services/email_templates.py` | `A` | `8355` | `7321c69be8423ad4a568518c1fa3a5cf81036020d225caa2dd926c0aac7b5dcd` |
| `apps/api/src/codemind_api/services/workspace_service.py` | `M` | `20278` | `c6c89b10f92b7b9012bccc3ddbd4e3288b825b6aa52ca82cc62e41fc829cdf28` |
| `apps/web/next.config.ts` | `M` | `464` | `8c611d0b0adfbf9d826867c6ffffac80923b96e243218327c099f71a2943bd37` |
| `apps/web/package.json` | `M` | `1015` | `09508739984339a97711c1ec854fa342d4442f6b6bc0cfe3e788b6f65fbc50c6` |
| `apps/web/src/app/forgot-password/page.tsx` | `M` | `4260` | `d2605ac779375c8de1040c72a679fcea6b5f2a8b8a7d400bf56a012a35558c9b` |
| `apps/web/src/app/page.tsx` | `M` | `18783` | `77b2570a2cfbe0639ba74c45289592da5bb89dea05a27c1ba83c023247337872` |
| `apps/web/src/components/app-shell.tsx` | `M` | `15208` | `e92d86648a204187fb60b9483036492d873b414a229ed05d66697b8d17c8b3f7` |
| `apps/web/src/components/auth-layout.tsx` | `M` | `3007` | `4beb136706b20e9f0be0edd07cc40ffd8652a5a273fcc6c34bd862de98e1175e` |
| `apps/web/src/components/brand-image.tsx` | `A` | `686` | `c622ac5a0a5037591a78f2f51e8e82c78d4521805889c33513aad4aba086fbd5` |
| `apps/web/src/components/er-diagram-flow.tsx` | `M` | `13339` | `5d66d7a63897df49b0084ecb93b9e7cc4ad67ed8b2f36b09ceedb7cbba97f614` |
| `apps/web/src/components/public-hero-trace.tsx` | `M` | `23201` | `390c12bc264ae78cd936bd10407fad491fecd2f0fa7176fc29be9d8f3447f312` |
| `docs/audit/STAGE_11B_2_DEPENDENCY_REVIEW.md` | `A` | `3872` | `d49e036025752f8705e1fb952dae8877141f1fc10eada8d834fa6bd5351868f2` |
| `docs/audit/STAGE_11B_2_REMEDIATION_REPORT.md` | `A` | `13358` | `b408f79da4168f4fe17a116da09e1d035242d8f94716bde5a8c28a08eaebb3c9` |
| `docs/deployment/WINDOWS_PORTABLE_BUILD.md` | `A` | `4458` | `b9f5be6f2f2f13a1ac237a246739a715d8ce1f468489db0fc3685a3ad54fd7db` |
| `docs/development/LOCAL_EMAIL_TESTING.md` | `A` | `5252` | `69bb7cfc7c16caa34e210b43f88a9795fe068925bbac1bfceec6fe68fa9dc5f3` |
| `docs/research/evidence/STAGE_11B_2_PERFORMANCE.md` | `A` | `6880` | `0378296842c2212b4623e3e211efdabcb8def0a60c6de4d2ef6c919c0e198798` |
| `docs/ux/FUNCTIONAL_MATRIX.md` | `M` | `19076` | `b4abbf2b8cfde7704fb47cf4bd5a83278efaca22d5c164e9f74cbd7544208d82` |
| `docs/ux/STAGE_11B_2_VISUAL_REVIEW.md` | `A` | `5267` | `e21b8ca82ea5556c21050267a20ef0c4c010bb07aa450d74f94ce0b4fd5fb406` |
| `package.json` | `M` | `870` | `ca50c572aabb41e1184547ed8c32ade67722d0f647d026b1dbfa4210bdc1af5a` |
| `packages/shared/package.json` | `M` | `360` | `a1990d079ec8caec873806aad930c514069993a02f05d99f2919d1c43db4eb92` |
| `packages/shared/src/index.ts` | `M` | `24480` | `afe90b7caf17f36d5424fec1b603b9484ae3c49547d77b1888101a8398cfddc4` |
| `pnpm-lock.yaml` | `M` | `144008` | `f8ebe8164810ece5b9d85fb3d50be22ab48659a73d6f5086ba5bad196deca102` |
| `scripts/benchmark_web_vitals.mjs` | `A` | `11717` | `c6e34e266ff1ad938d2c0d91ca5f696e8919320aff900c3d4149504bae48bb9c` |
| `scripts/package_web_portable.mjs` | `A` | `7293` | `98c8a2c56e305d77a796533414e756388565f067ee09cd8782b6fee5b60343e3` |
| `scripts/verify_portable_web.mjs` | `A` | `6038` | `9249612a153c9ff23bd67c3751f43f45bf38de291c103b04ca506827b31f464a` |
| `scripts/verify_prod_smoke.mjs` | `M` | `5265` | `cb81aa9a6b48635a13c3e51f7e80c9d48af2074bba373ad695ad89a4528d7d91` |
| `scripts/verify_responsive_ui.mjs` | `M` | `15827` | `23bba5fe8ead3cbf627c1007002fea4d91e020cc13760bb5fce6be3664e8a8be` |
| `tests/integration/test_email_workflows.py` | `A` | `14446` | `685f81378adab947591006c1c45f040841783ceb68d24d5506a70088ef38a70d` |
| `tests/unit/test_shared_zod_schemas.mjs` | `A` | `4813` | `07e9c7306e5c9db3a8993b03eaed9cde87ee5d98a5797e0ad9037be830e8d28f` |

## 7. Stage 11B.3 Workflow Audit & Proposed Pull Request Plan (NOT EXECUTED)

### Workflow Trigger & Safety Audit

| Workflow File | Triggers | Cloud Deployment Risk on PR | Expected Jobs & Linux Services |
| :--- | :--- | :---: | :--- |
| `.github/workflows/ci.yml` | `push` / `pull_request` on `main` | **NONE** | `backend-checks` (Python `3.12`, `verify_env.py`, `ruff`, `mypy`, `pytest tests -v`, `docker compose config --quiet`, no `.env`); `frontend-checks` (Node `22`, `pnpm/action-setup@v4` auto-reading `pnpm@12.31.0`, `pnpm install --frozen-lockfile`, `typecheck:web`, `lint:web`, `build:web`) |
| `.github/workflows/ci-infra-and-scanners.yml` | `push` / `pull_request` on `main`, `workflow_dispatch` | **NONE** | `postgres-pgvector-celery` (`pgvector/pgvector:pg16`, `redis:7-alpine`, Alembic `upgrade head`, Celery worker ping, `test_live_infra_postgres_celery.py`); `docker-worker-scanners` (builds `infrastructure/docker/worker.Dockerfile` with `Semgrep` + `OSV-Scanner`, runs `scripts/verify_live_scanners.py`) |
| `.github/workflows/deploy-gcp-staging.yml` | **`workflow_dispatch` ONLY** | **ZERO (cannot auto-run on push or PR)** | Manual Cloud Run API/Worker/Migration Job deploy requiring explicit GitHub secrets/vars (`GCP_WORKLOAD_IDENTITY_PROVIDER`, `GCP_DEPLOY_SERVICE_ACCOUNT`, `GCP_PROJECT_ID`, etc.) |

### Proposed Pull Request Plan (Awaiting Owner Authorization)
- **Base Branch:** `main` (`ec774bd972d32f1da3b472964636da5828e69eaa`)
- **Head Branch:** `feat/codemind-ui-functional-parity` *(do NOT push until authorized)*
- **Verified Implementation Baseline SHA:** `fc796e6c4058af3b8945a092ee312d386ae4e0dc` *(plus Commit 9 docs commit)*
- **Proposed PR Title:** `feat: cinematic editorial UI, functional parity, email workflows, CLS/ER fixes, and pnpm 12.31.0 pin`
- **Proposed PR Summary:**
  - Delivers the Stage 11B.1 cinematic black-and-gold UI, byte-exact WebP brand assets, verified public sample trace, functional parity repairs (`<inline>` handler extraction, unassessed scanner snapshot diffing, workspace settings/role controls, editorial PDF, query-cache clearing), Stage 11B.2 remediations (`zod` `4.6.7`, portable Windows packager, transactional email service & loopback SMTP verification, CLS `0.099 -> 0.0012`, `ErSkipArcEdge`, `<BrandImage />`, deprecation cleanup), and Stage 11B.2.1 toolchain pin (`pnpm@12.31.0`, `pnpm audit --prod` = `0/0/0/0/0`).
  - **Testing Evidence:** Local `81 passed, 1 skipped` pytest, `4/4` Zod v4 tests, `0` ESLint warnings/errors, `4/4` Playwright E2E (`1.3m` on production build), `symlinkCount: 0` isolated portable package, `0` responsive overflows, isolated `pip-audit` (`0` direct runtime advisories, `5` unfixed transitive CVEs disclosed under `KI-013`).
  - **Expected CI Checks on PR:** `Backend Lint, Types & Tests`, `Frontend Typecheck, Lint & Build`, `PostgreSQL (pgvector), Redis & Celery Verification`, `Docker Worker & Real Semgrep/OSV Verification`.
- **Rollback Procedure:** PR targets `feat/codemind-ui-functional-parity` without altering `main` until merged; after merge, revert via standard `git revert -m 1 <merge_sha>` (all database migrations remain backward-compatible; zero schema changes were introduced in Stages 11B.1–11B.2.1).
- **Remaining Security & Deployment Blockers:** `KI-013` (`5` unfixed transitive Python CVEs), `7` dev-only ESLint advisories, `EXT-1` (cloud paused at `₦0`), `EXT-2` (external SMTP unverified), `EXT-3` (live GitHub API unverified), `EXT-4` (live external LLM APIs unverified), and workstation global `pnpm` still at `12.8.1` (owner may run `npm i -g pnpm@12.31.0`).
